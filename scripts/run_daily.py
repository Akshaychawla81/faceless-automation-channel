"""Daily orchestrator for GitHub Actions (and local runs).
1. Uses the next project in queue/ if present; otherwise generates a fresh Deep Dive 3D Short via GEMINI_API_KEY.
2. Mixes audio, renders review contact sheet + 9:16 MP4, and uploads to YouTube.
3. Updates history.json (and cleans up consumed queue/ items).
"""

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE_DIR = ROOT / "queue"
HISTORY_FILE = ROOT / "history.json"
IST = timezone(timedelta(hours=5, minutes=30))


def run(cmd: list[str], cwd: Path, env: dict | None = None):
    print(f"+ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(cwd), env=env, check=True)


def already_uploaded_today(today_ist: str) -> bool:
    """Return True if a Short was already uploaded/logged for today_ist (YYYY-MM-DD)."""
    if HISTORY_FILE.exists():
        try:
            hist = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if any((u.get("date_ist") or "").startswith(today_ist) for u in hist.get("uploads", [])):
                return True
        except Exception:
            pass
    return False


def main():
    today_ist = datetime.now(IST).strftime("%Y-%m-%d")
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and already_uploaded_today(today_ist):
        print(f"Already uploaded/scheduled a Short for {today_ist}; skipping duplicate scheduled run.", flush=True)
        return

    privacy = os.environ.get("YT_PRIVACY", "public").strip() or "public"
    category = os.environ.get("YT_CATEGORY", "27").strip() or "27"
    requested_topic = os.environ.get("SHORT_TOPIC", "").strip()

    queued = sorted([d for d in QUEUE_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")]) if QUEUE_DIR.exists() else []
    from_queue = False

    if queued:
        proj_dir = queued[0]
        from_queue = True
        print(f"Using queued project: {proj_dir.name}", flush=True)
        if not (proj_dir / "data/words.json").exists():
            run([sys.executable, str(ROOT / "scripts/voice.py"), str(proj_dir)], ROOT)
            run([sys.executable, str(ROOT / "scripts/words.py"), str(proj_dir)], ROOT)
    else:
        from generate_daily_short import generate_project
        proj_dir = generate_project(requested_topic)

    slug = proj_dir.name
    (proj_dir / "renders").mkdir(parents=True, exist_ok=True)
    (proj_dir / "review").mkdir(parents=True, exist_ok=True)

    render_env = os.environ.copy()

    run(["node", "tools/capture.mjs", "check"], proj_dir, env=render_env)
    run(["node", "tools/capture.mjs", "cues"], proj_dir, env=render_env)
    run([sys.executable, "tools/mix.py", "."], proj_dir, env=render_env)
    run(["node", "tools/capture.mjs", "sheet", "review/all.jpg", "1", "10"], proj_dir, env=render_env)

    existing_mp4s = list((proj_dir / "renders").glob("*.mp4"))
    if not existing_mp4s:
        out_mp4 = f"renders/{slug.replace('-', '_')}.mp4"
        run(["node", "tools/capture.mjs", "video", out_mp4], proj_dir, env=render_env)

    run(
        [
            sys.executable,
            str(ROOT / "upload_to_youtube.py"),
            str(proj_dir),
            "--privacy",
            privacy,
            "--category",
            category,
        ],
        ROOT,
    )

    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    if slug not in history["topics"]:
        history["topics"].append(slug)
    sc = json.loads((proj_dir / "script.json").read_text(encoding="utf-8"))
    history["uploads"].append(
        {
            "date_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"),
            "slug": slug,
            "title": sc.get("yt_title") or sc.get("title", slug),
            "privacy": privacy,
        }
    )
    HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")

    # Copy artifacts to work/latest_artifacts for GitHub Actions artifact upload
    art_dir = ROOT / "work" / "artifacts"
    art_dir.mkdir(parents=True, exist_ok=True)
    for f in list((proj_dir / "renders").glob("*.mp4")) + list((proj_dir / "review").glob("*.jpg")):
        shutil.copy2(f, art_dir / f.name)

    if from_queue:
        shutil.rmtree(proj_dir)
        print(f"Removed completed queue item: {slug}", flush=True)


if __name__ == "__main__":
    main()
