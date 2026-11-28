"""Generate a fresh Deep Dive 3D script.json and src/shots.js using the Gemini API (free tier).
Requires GEMINI_API_KEY in the environment.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "template"
HISTORY_FILE = ROOT / "history.json"
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")


def call_gemini(prompt: str, api_key: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.9,
            "responseMimeType": "application/json",
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Gemini HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}") from e

    text = data["candidates"][0]["content"]["parts"][0]["text"]
    return text


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:48] or "daily-short"


def build_prompt(past_topics: list[str], requested_topic: str = "", error_feedback: str = "") -> str:
    ref_script = (TEMPLATE / "script.json").read_text(encoding="utf-8")
    ref_shots = (TEMPLATE / "src/shots.js").read_text(encoding="utf-8")

    topic_instruction = (
        f"Use this exact topic: {requested_topic}."
        if requested_topic
        else "Pick a fresh, high-curiosity science or human-body 'What happens if...?' topic that is completely different from the already-used topics."
    )
    fix_instruction = (
        f"\nPREVIOUS ATTEMPT FAILED `node tools/capture.mjs check` WITH:\n{error_feedback}\nFix that exact bug."
        if error_feedback
        else ""
    )

    return f"""You create Deep Dive 3D YouTube Shorts (9:16 vertical, 30-40s).
{topic_instruction}

Already-used topics (DO NOT REPEAT):
{json.dumps(past_topics, indent=2)}

Return a JSON object with exactly 4 keys:
- "slug": kebab-case folder name (e.g. "what-happens-if-you-drink-saltwater")
- "script_json": valid JSON object matching the schema below
- "shots_js": valid ES module string for src/shots.js
- "summary": 1-sentence summary of the science fact

RULES FOR script_json:
- Include keys: title, yt_title (<= 80 chars ending with #Shorts), yt_description (2-3 sentences + sources + #Shorts), yt_tags (5-8 strings without #), voice ("am_michael"), speed (1.0), lead (0.4), outro (0.9), gap (0.28), music ("tension" or "bed"), sources (2+ real scientific sources), lines (9-11 items).
- Write natural spoken English (~90-105 words total). Spell numbers out ("seven").
- Each line has "text" and "caps" (2-3 chunks separated by " | ", each chunk 1-3 uppercase words, exactly ONE word per chunk prefixed with *).
- Every sentence ends with . ? or !; multi-line sentences split cleanly at commas/clauses.

RULES FOR shots_js:
- Must follow the EXACT imports and API of the reference src/shots.js below!
- Do NOT invent new imports or undefined functions. Only use THREE, ctx, W, H, clamp, lerp, seg, eo, eio, eob, L, Wd, T, camera, Human, SETS (kitchen, xrayStage, vessel, xrayMaterial, insides), label, pill, warning, blackout.
- Every Wd('word', lineIndex) MUST reference a literal word that actually appears in script_json.lines[lineIndex].text (lowercase, no punctuation)! Or use cut(i) + offset.
- Keep 2D labels/pills outside y 1250-1550 (captions zone) and off faces.
- Camera must move in every shot.
{fix_instruction}

REFERENCE script.json:
{ref_script}

REFERENCE src/shots.js:
{ref_shots}
"""


def generate_project(requested_topic: str = "") -> Path:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("GEMINI_API_KEY is not set.")

    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    past_topics = history.get("topics", [])

    error_feedback = ""
    for attempt in range(1, 4):
        print(f"Generating daily Short with {MODEL} (attempt {attempt}/3)...", flush=True)
        raw = call_gemini(build_prompt(past_topics, requested_topic, error_feedback), api_key)
        payload = json.loads(raw)

        slug = slugify(payload.get("slug") or payload["script_json"]["title"])
        proj_dir = ROOT / "work" / slug
        if proj_dir.exists():
            shutil.rmtree(proj_dir)
        shutil.copytree(TEMPLATE, proj_dir)
        for stale in ("data/narration.wav", "data/mix.wav", "data/words.json", "data/lines.json", "data/cues.json"):
            p = proj_dir / stale
            if p.exists():
                p.unlink()
        (proj_dir / "renders").mkdir(parents=True, exist_ok=True)
        (proj_dir / "review").mkdir(parents=True, exist_ok=True)

        (proj_dir / "script.json").write_text(
            json.dumps(payload["script_json"], indent=2, ensure_ascii=False), encoding="utf-8"
        )
        (proj_dir / "src/shots.js").write_text(payload["shots_js"], encoding="utf-8")

        # Validate JS syntax and shot booting with node tools/capture.mjs check
        # Note: capture.mjs check needs data/words.json or falls back? Check syntax first via node --check
        syn = subprocess.run(
            ["node", "--check", str(proj_dir / "src/shots.js")],
            capture_output=True,
            text=True,
        )
        if syn.returncode != 0:
            error_feedback = f"node --check src/shots.js failed:\n{syn.stderr}"
            continue

        # Run voice + words + capture.mjs check to verify all Wd() and shot timings resolve cleanly
        py = sys.executable
        for cmd in (
            [py, str(ROOT / "scripts/voice.py"), str(proj_dir)],
            [py, str(ROOT / "scripts/words.py"), str(proj_dir)],
            ["node", "tools/capture.mjs", "check"],
        ):
            cwd = str(proj_dir) if cmd[0] == "node" else str(ROOT)
            res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
            if res.returncode != 0:
                error_feedback = f"Command {' '.join(cmd)} failed:\n{res.stdout}\n{res.stderr}"
                break
        else:
            return proj_dir

    raise RuntimeError(f"Failed to generate a valid Short after 3 attempts. Last error:\n{error_feedback}")


if __name__ == "__main__":
    topic = " ".join(sys.argv[1:]).strip()
    out = generate_project(topic)
    print(f"GENERATED_PROJECT={out}")
