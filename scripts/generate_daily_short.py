"""Generate an original, bright 2D cartoon kids-learning Short (Inside Out canvas engine)
inspired by today's trending kids YouTube Shorts, using the free Gemini API (GEMINI_API_KEY).
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from trending_kids import fetch_trending_kids_shorts

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "template"
HISTORY_FILE = ROOT / "history.json"
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash-preview")
DEFAULT_MODELS = [
    m.strip()
    for m in os.environ.get(
        "GEMINI_MODELS",
        "gemini-3-flash-preview,gemini-4-hydrogen,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-4-neon,gemini-3.8-flash,gemini-flash-latest,gemini-3.5-flash-lite",
    ).split(",")
    if m.strip()
]

TRENDING_FORMATS = [
    "Human Body Science for Kids (e.g., why do we sneeze, how many bones do kids have, why does your stomach growl, how fast does your heart beat)",
    "Science Myth-Busting (e.g., does sitting close to TV hurt eyes, does cracking knuckles cause damage, do carrots give night vision)",
    "Everyday Physics & Chemistry 'Why?' (e.g., why does ice float, how do rainbows form, why does soap pop germs, why is the sky blue)",
    "Gross-But-True Biology Facts (e.g., why do we get hiccups, why do onions make us cry, why do fingers wrinkle in water)",
    "Mind-Blowing Kitchen Science (e.g., why does popcorn pop, why does baking soda fizz with vinegar, how do magnets stick)",
]


def call_gemini(prompt: str, api_key: str) -> tuple[str, str]:
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.9,
            "maxOutputTokens": 16384,
        },
    }
    models = [MODEL] + [m for m in DEFAULT_MODELS if m != MODEL]
    last_err = None
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return model, data["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            last_err = f"{model} HTTP {e.code}: {body[:240]}"
            if e.code in (404, 429, 500, 502, 503, 504):
                print(f"Model {model} unavailable ({e.code}), trying next...", flush=True)
                time.sleep(2)
                continue
            raise RuntimeError(last_err) from e
        except (TimeoutError, urllib.error.URLError, OSError) as e:
            last_err = f"{model} network/timeout error: {e}"
            print(f"Model {model} timed out/errored ({e}), trying next...", flush=True)
            time.sleep(2)
            continue
    raise RuntimeError(f"All Gemini models failed. Last error: {last_err}")


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:48] or "kids-daily-short"


def build_prompt(
    past_topics: list[str],
    trending_refs: list[dict],
    requested_topic: str = "",
    error_feedback: str = "",
) -> str:
    ref_script = (TEMPLATE / "script.json").read_text(encoding="utf-8")
    ref_shots = (TEMPLATE / "src/shots.js").read_text(encoding="utf-8")

    trending_block = (
        json.dumps(trending_refs[:5], indent=2)
        if trending_refs
        else json.dumps(TRENDING_FORMATS, indent=2)
    )
    topic_instruction = (
        f"Use this exact kids-learning topic: {requested_topic}."
        if requested_topic
        else "Pick ONE high-curiosity Science, Human Body, or Science Myth-Busting topic for kids inspired by the trending kids references below (without copying any creator's title, script, or copyrighted characters). Open with a punchy 1-second hook question and close with a loop-friendly takeaway."
    )
    fix_instruction = (
        f"\nPREVIOUS ATTEMPT FAILED WITH:\n{error_feedback}\nFix that exact bug."
        if error_feedback
        else ""
    )

    return f"""You create bright, cheerful, educational YouTube Shorts for a kids learning channel ("Tiny Minds TV", ages 5-11, 9:16 vertical, 30-40s).
{topic_instruction}

TRENDING KIDS LEARNING REFERENCES TODAY:
{trending_block}

Already-used topics (DO NOT REPEAT):
{json.dumps(past_topics, indent=2)}

Return ONLY two delimited sections in this exact format (no extra commentary before or after):

===META_JSON===
{{
  "slug": "kebab-case-folder-name",
  "inspired_by": "brief note of which trending topic/format inspired this",
  "summary": "1-sentence kid-friendly learning takeaway",
  "script_json": {{ ... }}
}}
===SHOTS_JS===
import {{ ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, bigText }} from './core/lib.js';
...

RULES FOR script_json:
- Keys: title, yt_title (<= 80 chars, fun & kid-friendly, ending with #Shorts), yt_description (2-3 kid-friendly sentences + sources + #Shorts #KidsLearning), yt_tags (5-8 tags without #), voice ("af_bella" or "am_puck"), speed (1.0), lead (0.45), outro (0.9), gap (0.28), music ("bed"), sources (2+ real educational sources like NASA, National Geographic Kids, Britannica Kids), lines (9-11 items).
- Kid-friendly, warm, enthusiastic storytelling (~85-105 words total). Spell numbers out ("seven"). Safe, positive, accurate facts only.
- Each line has "text" and "caps" (2-3 chunks separated by " | ", each chunk 1-3 uppercase words, exactly ONE word per chunk prefixed with *).
- Every sentence ends with . ? or !; multi-line sentences split cleanly at commas/clauses.

RULES FOR shots_js (Inside Out 2D HTML5 Canvas engine, 1080x1920):
- Must keep the EXACT imports of the reference src/shots.js:
  import {{ ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, bigText }} from './core/lib.js';
  import {{ L, Le, Wd, T }} from './core/timing.js';
  import * as K from './core/kit.js';
- Export `export function buildShots() {{ ... return {{ shots: S, cues: CUES }}; }}`.
- Each shot object: `{{ id: 'S01', at: st, cam: [540, 960], zoom: 0.08, note: '...', draw(lt, d, t) {{ ... }} }}`.
- Draw colorful, kid-friendly 2D cartoon illustrations directly using `ctx` (bright sky/space/ocean/meadow gradients or flat pastel fills using hex strings like `'#4FD1E8'`, cute cartoon characters/kids/animals with expressive big eyes, smiling/talking mouths, waving arms, and bouncy motion using `lt`, `seg`, `eo`, `eio`, `eob`, and `bigText(...)`).
- STRICT API RULE — NEVER call undefined helpers! `C` ONLY has keys: `skin, pink, red, cyan, yellow, bg, pinkLight, pinkDark, skinShade, navy, xnavy, hair, hairHi, shirt, shirtShade, pants, pantsShade, ink, mouth, gum, gumEdge, white, stomachBg, stomachBgDark, stomachFold, floor, sky, leaf, pot, watch`. `K` ONLY has: `room, xray, insideStomach, man, gum, stomach, heart, stopwatch, calendar, pill, tag, redX, arrow, warning, chomper, burst, speedLines, shockLines, gutTube, ARM, armPose, foodAt`. `K.ARM` ONLY has keys: `down, mouth, point, wave, hip`. For ANY other background or object (ocean, forest, space, dinosaurs, planets, etc.), draw directly on `ctx`!
- Every `Wd('word', lineIndex)` MUST match a literal word inside `script_json.lines[lineIndex].text` (or just use `cut(i) + offset` so it never fails!).
- Keep main visuals in y 260-1150 so they never collide with captions at y 1400.
- Valid cue types for tools/mix.py: whoosh, slide, pop, plop, gulp, boing, bubbles, sizzle, sparkle, thud, slam, tock, zip, alarm.
{fix_instruction}

REFERENCE script.json:
{ref_script}

REFERENCE src/shots.js (first 60 lines pattern):
{chr(10).join(ref_shots.splitlines()[:60])}
"""


def parse_response(raw: str) -> tuple[dict, str]:
    if "===META_JSON===" not in raw or "===SHOTS_JS===" not in raw:
        raise ValueError("Response missing ===META_JSON=== / ===SHOTS_JS=== sections")
    after_meta = raw.split("===META_JSON===", 1)[1]
    meta_part, shots_part = after_meta.split("===SHOTS_JS===", 1)
    # Remove any accidental trailing ===SECTION=== markers
    shots_part = re.split(r"\n===[A-Z0-9_]+===", shots_part, maxsplit=1)[0]
    meta_txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", meta_part.strip(), flags=re.IGNORECASE)
    shots_js = re.sub(r"^```(?:js|javascript)?\s*|\s*```$", "", shots_part.strip(), flags=re.IGNORECASE)
    return json.loads(meta_txt), shots_js


def generate_project(requested_topic: str = "") -> Path:
    api_key = os.environ.get("GEMINI_API_KEY", "").lstrip("\ufeff").strip()
    if not api_key:
        raise SystemExit("GEMINI_API_KEY is not set.")

    history = (
        json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        if HISTORY_FILE.exists()
        else {"topics": [], "uploads": []}
    )
    past_topics = history.get("topics", [])
    trending_refs = fetch_trending_kids_shorts()

    error_feedback = ""
    for attempt in range(1, 4):
        print(f"Generating kids-learning Short (attempt {attempt}/3)...", flush=True)
        used_model, raw = call_gemini(build_prompt(past_topics, trending_refs, requested_topic, error_feedback), api_key)
        print(f"Generated with model: {used_model}", flush=True)
        try:
            payload, shots_js = parse_response(raw)
            script_json = payload["script_json"]
            slug = slugify(payload.get("slug") or script_json["title"])
        except Exception as exc:
            error_feedback = f"Output parsing failed: {exc}"
            print(f"Attempt {attempt} parse error: {exc}", flush=True)
            continue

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
            json.dumps(script_json, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        (proj_dir / "src/shots.js").write_text(shots_js, encoding="utf-8")

        syn = subprocess.run(["node", "--check", str(proj_dir / "src/shots.js")], capture_output=True, text=True)
        if syn.returncode != 0:
            error_feedback = f"node --check src/shots.js failed:\n{syn.stderr}"
            print(f"Attempt {attempt} failed syntax check: {error_feedback}", flush=True)
            continue

        py = sys.executable
        for cmd in (
            [py, str(ROOT / "scripts/voice.py"), str(proj_dir)],
            [py, str(ROOT / "scripts/words.py"), str(proj_dir)],
            ["node", "tools/capture.mjs", "check"],
            ["node", "tools/capture.mjs", "cues"],
            ["node", "tools/capture.mjs", "sheet", "review/preflight.jpg", "2", "6"],
        ):
            cwd = str(proj_dir) if cmd[0] == "node" else str(ROOT)
            res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
            if res.returncode != 0:
                error_feedback = f"Command {' '.join(cmd)} failed:\n{res.stdout}\n{res.stderr}"
                print(f"Attempt {attempt} failed check: {error_feedback[:400]}", flush=True)
                break
        else:
            print(f"Inspired by: {payload.get('inspired_by', 'trending kids formats')}")
            return proj_dir

    raise RuntimeError(f"Failed to generate a valid Short after 3 attempts. Last error:\n{error_feedback}")


if __name__ == "__main__":
    topic = " ".join(sys.argv[1:]).strip()
    out = generate_project(topic)
    print(f"GENERATED_PROJECT={out}")
