"""Daily orchestrator for GitHub Actions (and local runs).
1. Uses the next project in queue/ if present (supports both Hyperframes 3D macro and Canvas2D).
2. Otherwise generates a fresh Short using Hyperframes + 3D Macro + Edge TTS + Whisper + FFmpeg,
   with automatic fallback to Inside Out Canvas2D if image-generation APIs are unavailable.
3. Uploads to PopZap Science, updates history.json, and saves artifacts.
"""

import csv
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from upload_to_youtube import resolve_publish_at

QUEUE_DIR = ROOT / "queue"
HISTORY_FILE = ROOT / "history.json"
UPLOAD_CSV = ROOT / "upload_history.csv"
IST = timezone(timedelta(hours=5, minutes=30))


def run(cmd: list[str], cwd: Path, env: dict | None = None):
    print(f"+ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(cwd), env=env, check=True)


def already_scheduled_for_run(publish_at_spec: str, today_ist: str) -> str | None:
    """Return matching date label if a Short is already uploaded for the target publishAt date (or today_ist)."""
    if publish_at_spec:
        try:
            target_date = resolve_publish_at(publish_at_spec)[:10]
            if UPLOAD_CSV.exists():
                with UPLOAD_CSV.open("r", encoding="utf-8", newline="") as f:
                    for row in csv.DictReader(f):
                        if row.get("status") == "uploaded" and (row.get("privacy") or "").startswith(
                            f"scheduled:{target_date}"
                        ):
                            return f"scheduled:{target_date}"
            return None
        except Exception:
            pass
    if HISTORY_FILE.exists():
        try:
            hist = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if any((u.get("date_ist") or "").startswith(today_ist) for u in hist.get("uploads", [])):
                return today_ist
        except Exception:
            pass
    return None


def _render_queued_hyperframes(proj_dir: Path, slug: str) -> None:
    from hf_pipeline import HYPERFRAMES_PKG, build_audio, mux_final_video, write_and_render_hyperframes

    sc_file = proj_dir / "script.json"
    sc = json.loads(sc_file.read_text(encoding="utf-8")) if sc_file.exists() else {}
    existing_mp4s = list((proj_dir / "renders").glob("*.mp4"))
    if existing_mp4s:
        return

    words_file = proj_dir / "words.json"
    if words_file.exists():
        words_payload = json.loads(words_file.read_text(encoding="utf-8"))
    else:
        script_txt = sc.get("script") or ""
        if not script_txt:
            raise RuntimeError(f"Queued Hyperframes project {slug} missing both words.json and script.json['script']")
        words_payload = build_audio(proj_dir, script_txt, voice=sc.get("voice", "en-US-AndrewNeural"))

    raw_mp4 = proj_dir / "hf_raw.mp4"
    if not raw_mp4.exists():
        hf_index = proj_dir / "hf-project" / "index.html"
        if hf_index.exists():
            hf_dir = proj_dir / "hf-project"
            run(["npx", "--yes", HYPERFRAMES_PKG, "lint", "--strict"], hf_dir)
            run(["npx", "--yes", HYPERFRAMES_PKG, "render", "--output", str(raw_mp4)], hf_dir)
        elif sc.get("scenes"):
            write_and_render_hyperframes(proj_dir, sc["scenes"], words_payload)
        else:
            raise RuntimeError(f"Queued Hyperframes project {slug} missing hf-project/index.html and scenes")

    mux_final_video(proj_dir, slug)


def _render_queued_canvas(proj_dir: Path, slug: str) -> None:
    (proj_dir / "renders").mkdir(parents=True, exist_ok=True)
    (proj_dir / "review").mkdir(parents=True, exist_ok=True)
    if not (proj_dir / "data/words.json").exists():
        run([sys.executable, str(ROOT / "scripts/voice.py"), str(proj_dir)], ROOT)
        run([sys.executable, str(ROOT / "scripts/words.py"), str(proj_dir)], ROOT)
    render_env = os.environ.copy()
    run(["node", "tools/capture.mjs", "check"], proj_dir, env=render_env)
    run(["node", "tools/capture.mjs", "cues"], proj_dir, env=render_env)
    run([sys.executable, "tools/mix.py", "."], proj_dir, env=render_env)
    run(["node", "tools/capture.mjs", "sheet", "review/all.jpg", "1", "10"], proj_dir, env=render_env)
    if not list((proj_dir / "renders").glob("*.mp4")):
        out_mp4 = f"renders/{slug.replace('-', '_')}.mp4"
        run(["node", "tools/capture.mjs", "video", out_mp4], proj_dir, env=render_env)


def main():
    today_ist = datetime.now(IST).strftime("%Y-%m-%d")
    publish_at_spec = os.environ.get("YT_PUBLISH_AT_UTC", "").strip()
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule":
        dup = already_scheduled_for_run(publish_at_spec, today_ist)
        if dup:
            print(f"Already uploaded/scheduled a Short for {dup}; skipping duplicate scheduled run.", flush=True)
            return

    privacy = os.environ.get("YT_PRIVACY", "public").strip() or "public"
    category = os.environ.get("YT_CATEGORY", "27").strip() or "27"
    requested_topic = os.environ.get("SHORT_TOPIC", "").strip()
    engine = os.environ.get("SHORT_ENGINE", "hyperframes").strip().lower()

    queued = sorted([d for d in QUEUE_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")]) if QUEUE_DIR.exists() else []
    from_queue = False

    if queued:
        proj_dir = queued[0]
        from_queue = True
        slug = proj_dir.name
        print(f"Using queued project: {slug}", flush=True)
        sc = json.loads((proj_dir / "script.json").read_text(encoding="utf-8")) if (proj_dir / "script.json").exists() else {}
        is_hf = (proj_dir / "hf-project").exists() or sc.get("render_mode") == "hyperframes"
        if is_hf:
            _render_queued_hyperframes(proj_dir, slug)
        else:
            _render_queued_canvas(proj_dir, slug)
    elif engine == "canvas":
        from generate_daily_short import generate_project as generate_canvas_project

        proj_dir = generate_canvas_project(requested_topic)
        slug = proj_dir.name
        _render_queued_canvas(proj_dir, slug)
    else:
        try:
            from generate_hyperframes_short import generate_project as generate_hf_project

            proj_dir = generate_hf_project(requested_topic)
            slug = proj_dir.name
        except Exception as exc:
            print(f"Hyperframes 3D macro generator fell back ({exc}); using Canvas2D pipeline...", flush=True)
            from generate_daily_short import generate_project as generate_canvas_project

            proj_dir = generate_canvas_project(requested_topic)
            slug = proj_dir.name
            _render_queued_canvas(proj_dir, slug)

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
            "privacy": f"scheduled:{resolve_publish_at(publish_at_spec)}" if publish_at_spec else privacy,
        }
    )
    HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")

    art_dir = ROOT / "work" / "artifacts"
    art_dir.mkdir(parents=True, exist_ok=True)
    for f in list((proj_dir / "renders").glob("*.mp4")) + list((proj_dir / "review").glob("*.jpg")):
        shutil.copy2(f, art_dir / f.name)

    if from_queue:
        shutil.rmtree(proj_dir)
        print(f"Removed completed queue item: {slug}", flush=True)


if __name__ == "__main__":
    main()
