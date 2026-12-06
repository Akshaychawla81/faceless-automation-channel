"""Generate an original, fast-paced Deep Dive 3D general-audience science Short (Three.js 3D engine)
inspired by today's trending science YouTube Shorts, using the free Gemini API (GEMINI_API_KEY).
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

from trending_kids import fetch_channel_winners, fetch_trending_kids_shorts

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
    "Zack D. Films-style 'What Happens If…?' Human Body Deep Dive (kitchen real-world -> glowing cyan x-ray -> inside vessel/organs -> twist)",
    "Everyday Science Myth Deep Dive (e.g., 'What happens when you crack your knuckles?', 'What actually happens if you swallow gum?', 'Why does ice stick to your tongue?')",
    "Relatable Body Curiosity Challenge (e.g., 'What happens if you hold your breath?', 'Why do your fingers wrinkle in water?', 'Why can't you tickle yourself?')",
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
    return s[:48] or "science-daily-short"


def build_prompt(
    past_topics: list[str],
    trending_refs: list[dict],
    channel_winners: list[dict] | None = None,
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
    winners_block = (
        f"\nYOUR OWN TOP-PERFORMING CHANNEL SHORTS (use these as inspiration for fresh sequel/sister topics, NEVER duplicate):\n{json.dumps(channel_winners, indent=2)}\n"
        if channel_winners
        else ""
    )
    topic_instruction = (
        f"Use this exact science topic: {requested_topic}."
        if requested_topic
        else "Pick ONE high-retention 'What Happens If…?' or everyday human-body/science Deep Dive 3D mystery inspired by the trending references and channel winners below (without copying any creator's title, script, or copyrighted video). Open on the most dramatic personal moment, dive from the real world into glowing x-ray and macro internal visuals, and finish on a crisp twist."
    )
    fix_instruction = (
        f"\nPREVIOUS ATTEMPT FAILED WITH:\n{error_feedback}\nFix that exact bug."
        if error_feedback
        else ""
    )

    return f"""You create cinematic, high-retention 3D science YouTube Shorts in the **Deep Dive 3D** style (Zack D. Films-inspired stylized 3D people, glowing cyan x-ray cutaways, macro blood-vessel/organ journeys) for an all-ages channel ("PopZapScience", general audience, 9:16 vertical, 18-24 seconds STRICT MAX).
{topic_instruction}

TRENDING ALL-AGES SCIENCE REFERENCES TODAY:
{trending_block}
{winners_block}
Already-used topics (DO NOT REPEAT):
{json.dumps(past_topics, indent=2)}

Return ONLY two delimited sections in this exact format (no extra commentary before or after):

===META_JSON===
{{
  "slug": "kebab-case-folder-name",
  "inspired_by": "brief note of which trending topic/format inspired this",
  "summary": "1-sentence mind-blowing science takeaway",
  "script_json": {{ ... }}
}}
===SHOTS_JS===
import * as THREE from 'three';
...

RULES FOR script_json (TIGHT & HIGH-RETENTION, 18-24 SECONDS, ALL AGES):
- Keys: title, yt_title (<= 55 chars, mobile-safe punchy curiosity hook with 1 emoji, ending with #Shorts), yt_description (2 crisp curiosity sentences + 1 short debate question to spark comments + sources + #Shorts #PopZapScience #ScienceFacts — NEVER use #KidsScience or "for kids"), yt_tags (5-7 focused tags without #, include PopZapScience and ScienceFacts, NO kids tags), voice (vary across "am_michael", "am_puck", "af_heart", "af_bella", "bm_george"), speed (1.06), lead (0.25), outro (0.5), gap (0.2), music ("bed" or "tension"), sources (2+ real scientific sources like NIH, Healthline, NASA, Nature), lines (6-8 short flowing conversational lines).
- Target 50-65 words TOTAL (~18-24 seconds, NEVER exceed 25s!).
- HOOK & PERSONAL TEST RULE: EVERY topic must pass the "Happens to YOU right now" test — relatable everyday human-body/food/physics experiments ("5-second rule", "why fingers wrinkle", "holding breath", "cracking knuckles"). NEVER open with passive historical trivia ("Did ancient people believe...")!
- Spell numbers out ("thirty", "seven"). Accurate science only; NO gore (show danger/pain with x-ray glow, red highlight, or `warning(...)`, never wounds).
- Each line has "text" and "caps" (sentence case, 1-3 words per chunk separated by " | ", strictly ONE key word prefixed with `*`, e.g. `"Your *stomach | can't *digest it"`).
- Every sentence ends with . ? or !; multi-line sentences split cleanly at commas/clauses.
- End the last line with a sharp twist or callback question that loops smoothly back to Line 1 — NEVER add "follow", "subscribe", or channel name promos!

RULES FOR shots_js (Deep Dive 3D Three.js Engine, 1080x1920):
- Keep the EXACT imports:
  import * as THREE from 'three';
  import {{ ctx, W, H, clamp, lerp, seg, eo, eio, eob }} from './core/lib.js';
  import {{ L, Wd, T }} from './core/timing.js';
  import {{ camera }} from './core/engine.js';
  import {{ Human }} from './core/human.js';
  import * as SETS from './core/sets.js';
  import {{ label, pill, warning, blackout }} from './core/look2d.js';
- Export `export function buildShots(E) {{ ... return {{ shots: S, cues: CUES }}; }}` (MUST take `E`!).
- Each shot object: `{{ id: 'S01', at: st, note: '...', draw(lt, d, t, blit) {{ ... E.render(scene, cam, look); blit(); ... }} }}`. You MUST call `blit()` right after `E.render(...)` before any 2D overlay (`label`, `pill`, `warning`, `blackout`)!
- THREE WORLDS & CONSTANT CAMERA MOTION:
  - Alternate between `(A) kitchen` (`SETS.kitchen(E)` + `new Human({{ skin, shirt, pants, shoes, hair, iris }})`), `(B) x-ray` (`SETS.xrayStage(E)` + `Human` with `SETS.xrayMaterial()` + `SETS.insides()`), and `(C) macro` (`SETS.vessel(E)` or custom `THREE` meshes added cleanly). Always `reset()` character/organ transforms at the top of `draw()`.
  - Camera MUST move smoothly in EVERY shot (`cam.position.copy(lerpV(...))` + `cam.lookAt(...)`) with shallow depth of field (`focus: cam.position.distanceTo(target)`).
  - Use `7-9` fast cuts (each `<= 3.5s`). Swap `Human({{ skin, shirt, pants, hair }})` look slightly between videos for variety.
  - Place `pill(...)` / `label(...)` away from faces and away from captions at y 1450-1650 (put pills at top y 320 or torso y 1150). NEVER call `pill(...)` more than once at a time and NEVER draw promo text (`POPZAPSCIENCE`, `SUBSCRIBE`, `STAY SAFE`).
- STRICT API RULE: Do NOT import Three.js from CDNs or invent helpers!
  - `SETS` ONLY has: `kitchen(E)`, `xrayStage(E)`, `xrayMaterial(color, strength)`, `insides()` -> `{{ group, stomach, heart, lungs }}`, `vessel(E)` -> `{{ scene, light, update(t, camZ, co2, dark) }}`.
  - `Human` ONLY has: `.group`, `.parts[0]` (torso), `.spine`, `.hips`, `.head`, `.pose({{ spine, head, shL, elL, shR, elR, hipL, knL, hipR, knR, lid, look }})`, `.setBodyMaterial(m)`. Note: `Deep Dive` uses 3D `THREE.Mesh` / `THREE.SphereGeometry` / `THREE.CapsuleGeometry` — NEVER call 2D `Inside Out` helpers (`K.kid`, `K.man`, `K.factCard`, `K.countdown`, `K.labScene`, `C.*`).
- Every `Wd('word', lineIndex)` MUST match a literal word in `script_json.lines[lineIndex].text` (or use `cut(i) + offset`).
- Valid cue types for tools/mix.py: inhale, heartbeat, whoosh, slide, pop, plop, gulp, boing, bubbles, sizzle, sparkle, thud, slam, tock, zip, alarm.
{fix_instruction}

REFERENCE script.json:
{ref_script}

REFERENCE src/shots.js (complete Deep Dive 3D example pattern):
{ref_shots}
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


BANNED_OUTRO_TERMS = ("POPZAPSCIENCE", "STAY SAFE", "SUBSCRIBE", "FOLLOW FOR MORE")
FORBIDDEN_2D_CALLS = ("K.kid(", "K.labScene(", "K.factCard(", "K.countdown(", "K.man(")


def validate_shots_source(shots_js: str) -> list[str]:
    """Catch promo outro banners or stale 2D Inside-Out API calls before running TTS/Chrome."""
    issues: list[str] = []
    upper = shots_js.upper()
    hits = [term for term in BANNED_OUTRO_TERMS if term in upper]
    if hits:
        issues.append(f"Remove promo/outro text ({', '.join(hits)}) from shots.js and end cleanly on a visual loop.")
    legacy = [fn for fn in FORBIDDEN_2D_CALLS if fn in shots_js]
    if legacy:
        issues.append(f"Use Deep Dive 3D API (Human, SETS, pill/label) instead of 2D helpers ({', '.join(legacy)}).")
    if "buildShots(E)" not in shots_js and "buildShots( E )" not in shots_js:
        issues.append("Export signature must be `export function buildShots(E)`.")
    if "blit()" not in shots_js:
        issues.append("Every shot draw(lt, d, t, blit) must call blit() after E.render(...) before drawing 2D overlays.")
    return issues


def validate_timing_quality(proj_dir: Path, check_stdout: str) -> list[str]:
    """Enforce tight 18-24s total runtime and fast <=4.2s per-shot pacing."""
    issues: list[str] = []
    lines_file = proj_dir / "data/lines.json"
    if lines_file.exists():
        dur = float(json.loads(lines_file.read_text(encoding="utf-8")).get("duration", 0) or 0)
        if dur > 25.0:
            issues.append(f"Total audio duration is {dur:.2f}s (must be <= 24.5s; trim to 50-65 words total).")

    spans = re.findall(r"^S\d+\s+([0-9.]+)\s+→\s+([0-9.]+)", check_stdout, re.MULTILINE)
    if spans:
        max_shot = max(float(e) - float(s) for s, e in spans)
        if max_shot > 4.2:
            issues.append(
                f"Longest shot lasts {max_shot:.2f}s (keep every shot <= 3.5s; split long explanations into fresh cuts)."
            )
    return issues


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
    channel_winners = fetch_channel_winners()
    if channel_winners:
        print(f"Channel winners loaded: {[w['title'] for w in channel_winners]}", flush=True)

    error_feedback = ""
    for attempt in range(1, 4):
        print(f"Generating kids-learning Short (attempt {attempt}/3)...", flush=True)
        used_model, raw = call_gemini(
            build_prompt(past_topics, trending_refs, channel_winners, requested_topic, error_feedback),
            api_key,
        )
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

        syn = subprocess.run(
            ["node", "--check", str(proj_dir / "src/shots.js")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if syn.returncode != 0:
            error_feedback = f"node --check src/shots.js failed:\n{syn.stderr}"
            print(f"Attempt {attempt} failed syntax check: {error_feedback}", flush=True)
            continue

        src_issues = validate_shots_source(shots_js)
        if src_issues and attempt < 3:
            error_feedback = " ".join(src_issues)
            print(f"Attempt {attempt} failed source quality gate: {error_feedback}", flush=True)
            continue

        py = sys.executable
        check_stdout = ""
        failed_step = False
        for cmd in (
            [py, str(ROOT / "scripts/voice.py"), str(proj_dir)],
            [py, str(ROOT / "scripts/words.py"), str(proj_dir)],
            ["node", "tools/capture.mjs", "check"],
            ["node", "tools/capture.mjs", "cues"],
            ["node", "tools/capture.mjs", "sheet", "review/preflight.jpg", "2", "6"],
        ):
            cwd = str(proj_dir) if cmd[0] == "node" else str(ROOT)
            res = subprocess.run(
                cmd,
                cwd=cwd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if res.returncode != 0:
                error_feedback = f"Command {' '.join(cmd)} failed:\n{res.stdout}\n{res.stderr}"
                print(f"Attempt {attempt} failed check: {error_feedback[:400]}", flush=True)
                failed_step = True
                break
            if cmd[-1] == "check":
                check_stdout = res.stdout

        if failed_step:
            continue

        timing_issues = validate_timing_quality(proj_dir, check_stdout)
        if timing_issues:
            msg = " ".join(timing_issues)
            if attempt < 3:
                error_feedback = msg
                print(f"Attempt {attempt} failed retention gate: {msg}", flush=True)
                continue
            print(f"Warning on final attempt: {msg}", flush=True)

        print(f"Inspired by: {payload.get('inspired_by', 'trending kids formats')}")
        return proj_dir

    raise RuntimeError(f"Failed to generate a valid Short after 3 attempts. Last error:\n{error_feedback}")


if __name__ == "__main__":
    topic = " ".join(sys.argv[1:]).strip()
    out = generate_project(topic)
    print(f"GENERATED_PROJECT={out}")
