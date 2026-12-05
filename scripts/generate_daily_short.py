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
    "Interactive 3-Second Everyday Myth Quiz (e.g., 'Can you sneeze with eyes open?', 'Is the five-second rule real?' with K.countdown(3/2/1) + visual proof)",
    "Relatable Human Body Paradox (e.g., 'Why can't you tickle yourself?', 'Why do fingers wrinkle in water?', 'Can you breathe and swallow together?')",
    "Household & Food Physics Mystery (e.g., 'Why doesn't glue stick inside the bottle?', 'Why does ice float instead of sink?')",
    "Mind-Bending Scale Quiz (e.g., 'Can your fingers EVER actually touch?', 'Guess how many times you blink in a day!')",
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
        f"Use this exact kids-learning topic: {requested_topic}."
        if requested_topic
        else "Pick ONE high-retention Interactive 3-Second Science Quiz or 'Try This / Happens to YOU Right Now' everyday myth inspired by the trending references and channel winners below (without copying any creator's title, script, or copyrighted characters). Open in mid-action with a 1-second personal test/question + 3-2-1 countdown (`K.countdown`), reveal the jaw-dropping science proof, and close with a loop-friendly twist."
    )
    fix_instruction = (
        f"\nPREVIOUS ATTEMPT FAILED WITH:\n{error_feedback}\nFix that exact bug."
        if error_feedback
        else ""
    )

    return f"""You create super vibrant, fast-paced, colorful educational YouTube Shorts for a kids science channel ("PopZapScience", ages 5-11, 9:16 vertical, 17-21 seconds STRICT MAX).
{topic_instruction}

TRENDING KIDS LEARNING REFERENCES TODAY:
{trending_block}
{winners_block}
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

RULES FOR script_json (TIGHT & HIGH-RETENTION, 17-21 SECONDS):
- Keys: title, yt_title (<= 55 chars, mobile-safe punchy curiosity hook with 1 emoji, ending with #Shorts), yt_description (2-3 kid-friendly sentences + sources + #Shorts #PopZapScience #KidsScience), yt_tags (5-7 focused tags without #, include PopZapScience), voice ("af_bella" or "am_puck"), speed (1.08), lead (0.25), outro (0.4), gap (0.18), music ("bed"), sources (2+ real educational sources like NASA, National Geographic Kids, Britannica Kids), lines (6-8 short punchy lines).
- Target 45-58 words TOTAL (~17-21 seconds, NEVER exceed 22s!) so kids watch 100% and loop!
- HOOK & PERSONAL TEST RULE: EVERY topic must pass the "Happens to YOU right now" test — relatable everyday food/body/object experiments the viewer can imagine trying immediately ("5-second rule", "why fingers wrinkle", "can you tickle yourself?", "can fingers touch"). NEVER open with passive historical trivia ("Did ancient people believe...") or parenting lectures!
- Spell numbers out ("three", "seven"). Safe, positive, accurate facts only.
- Each line has "text" and "caps" (1-2 chunks separated by " | ", strictly 1-2 short uppercase words per chunk so captions stay huge and never clip, exactly ONE word per chunk prefixed with *).
- Every sentence ends with . ? or !; multi-line sentences split cleanly at commas/clauses.
- End the last line with a sharp twist or callback question that naturally loops straight back into Line 1 — NEVER end with a goodbye, "follow", "subscribe", or channel name plug!

RULES FOR shots_js (Inside Out 2D HTML5 Canvas engine, 1080x1920 — "Giant Toy Lab" Best-Performing Style):
- Must keep the EXACT imports:
  import {{ ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, bigText }} from './core/lib.js';
  import {{ L, Le, Wd, T }} from './core/timing.js';
  import * as K from './core/kit.js';
- Export `export function buildShots() {{ ... return {{ shots: S, cues: CUES }}; }}`.
- Each shot object: `{{ id: 'S01', at: st, cam: [540, 960], zoom: 0.12, note: '...', draw(lt, d, t) {{ ... }} }}`.
- VISUAL QUALITY & RETENTION RULES ("GIANT TOY LAB" — ZERO DEAD FRAMES):
  - SCROLL-STOPPING FRAME-1 RULE: Do NOT make Shot 1 (0s-2.5s) another repetitive wide shot of `K.kid` standing beside a medium icon! Pick ONE of these visually striking openings instead:
    (A) EXTREME CLOSE-UP (`zoom: 0.40+`) filling the frame with an OVERSIZED kinetic prop (> 420px wide, e.g. cookie hitting tile floor, two fingers glowing millimeter-apart, ice melting on a giant tongue) while `K.kid` peeks/reacts from a corner; OR
    (B) BOLD SPLIT-SCREEN `VS` CHALLENGE (contrasting left/right vertical panels comparing MYTH vs REALITY) + `K.factCard(...)` hook badge.
  - FAST CUT PACING: Use 7-9 shots total (matched to the 6-8 lines). NEVER hold any single shot longer than 3.0 seconds — split every explanation step into fresh visual angles or contrasting scenes (`K.labScene(t)`, `K.spaceScene(t)`, `K.skyScene(t)`, `K.oceanScene(t)`, `K.xray(t)`, `K.room()`).
  - ZERO OVERLAPPING UI CARDS: Call `K.factCard(...)` AT MOST ONCE per shot (y = 240). Never stack two `K.factCard`s in one shot or let text badges overlap `K.countdown(...)`.
  - CONTINUOUS MOTION & ZERO BLANK RECTANGLES: Make ALL foreground props BIG and CHUNKY (>= 200px wide, thick `#1A1A1E` outlines, vibrant colors) with constant animation (`cam` zoom, bouncing `K.kid`, orbiting/moving objects, `K.sparkles`) — NEVER draw a plain flat box/rectangle with text for several seconds, and NEVER apply negative `ctx.scale(-1, 1)` around labels/letters like `N`/`S`.
  - ZERO PROMO OUTRO CARDS: NEVER draw `POPZAPSCIENCE`, `STAY SAFE`, `SUBSCRIBE`, or `FOLLOW` banners/cards in any shot. The final shot must show the payoff demonstration looping back to Shot 1.
  - Use `K.kid({{ x: 540, y: 880, s: 1.0, mood: 'happy'|'shock'|'think', wave: lt, bounce: Math.abs(Math.sin(lt * 5)) * 0.6 }})` as your lively mascot instead of `K.man` unless showing x-ray anatomy.
  - EXACT SIGNATURES (do not guess extra `x` args!):
    - `K.factCard(labelTxt, valueTxt, y = 240, sc = 1, col = '#FF595E')` — NO `x` argument! `valueTxt` MUST be a short readable string like `'NO BURPS!'` or `'300 BONES'`, NEVER a pixel number like `540`.
    - `K.countdown(n, x = 540, y = 320, sc = 1, col = '#FF595E')`
    - `K.redX(x = 540, y = 850, s = 1, a = 1)`
    - `K.sparkles(x, y, t, count = 8, col = '#FFD43B')`
  - Keep `K.factCard` / `K.countdown` / labels at y 200-440 and foreground props/characters at y 650-1080 so NOTHING overlaps captions at y 1400. Never draw opaque rectangles over scenes.
- STRICT API RULE — NEVER call undefined helpers or reference `script_json` inside `shots.js`! `C` ONLY has keys: `skin, pink, red, cyan, yellow, bg, pinkLight, pinkDark, skinShade, navy, xnavy, hair, hairHi, shirt, shirtShade, pants, pantsShade, ink, mouth, gum, gumEdge, white, stomachBg, stomachBgDark, stomachFold, floor, sky, leaf, pot, watch`. `K` ONLY has: `skyScene, spaceScene, oceanScene, labScene, sparkles, factCard, countdown, kid, room, xray, insideStomach, man, gum, stomach, heart, stopwatch, calendar, pill, tag, redX, arrow, warning, chomper, burst, speedLines, shockLines, gutTube, ARM, armPose, foodAt`. `K.ARM` ONLY has keys: `down, mouth, point, wave, hip`. For custom animals/rockets/objects, draw directly on `ctx` with explicit hex colors!
- Every `Wd('word', lineIndex)` MUST match a literal word inside `script_json.lines[lineIndex].text` (or just use `cut(i) + offset` so it never fails!).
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


BANNED_OUTRO_TERMS = ("POPZAPSCIENCE", "STAY SAFE", "SUBSCRIBE", "FOLLOW FOR MORE")


def validate_shots_source(shots_js: str) -> list[str]:
    """Catch static promo outro banners before running TTS and headless Chrome."""
    upper = shots_js.upper()
    hits = [term for term in BANNED_OUTRO_TERMS if term in upper]
    if hits:
        return [f"Remove promo/outro text ({', '.join(hits)}) from shots.js and end cleanly on a visual loop."]
    return []


def validate_timing_quality(proj_dir: Path, check_stdout: str) -> list[str]:
    """Enforce tight 17-22s total runtime and fast <=4.0s per-shot pacing."""
    issues: list[str] = []
    lines_file = proj_dir / "data/lines.json"
    if lines_file.exists():
        dur = float(json.loads(lines_file.read_text(encoding="utf-8")).get("duration", 0) or 0)
        if dur > 22.5:
            issues.append(f"Total audio duration is {dur:.2f}s (must be <= 22.0s; trim to 45-58 words total).")

    spans = re.findall(r"^S\d+\s+([0-9.]+)\s+→\s+([0-9.]+)", check_stdout, re.MULTILINE)
    if spans:
        max_shot = max(float(e) - float(s) for s, e in spans)
        if max_shot > 4.0:
            issues.append(
                f"Longest shot lasts {max_shot:.2f}s (keep every shot <= 3.0s; split long explanations into fresh cuts)."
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
