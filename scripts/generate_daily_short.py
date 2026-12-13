"""Generate an original, fast-paced, all-ages science Short (Inside Out canvas engine)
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
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4.1")
DEFAULT_OPENAI_MODELS = [
    m.strip()
    for m in os.environ.get("OPENAI_MODELS", "gpt-4.1,gpt-4o,gpt-4.1-mini,gpt-4o-mini").split(",")
    if m.strip()
]

TRENDING_FORMATS = [
    "Instant Physical Self-Test Dare (e.g., 'Can you sneeze with eyes open?', 'Try spinning your foot and drawing 6!', 'Can you swallow twice without water?')",
    "99%-Fail Everyday Physics Paradox (e.g., 'Why can't you snap inside a cup?', 'Try balancing a broom on one finger!', 'Why do fingers wrinkle ONLY when wet?')",
    "Brain vs. Body Reflex Glitch (e.g., 'Try blinking one eye while tapping your nose!', 'Why does your leg jump when tapped?', 'Can you breathe and swallow together?')",
    "Visual Illusion & Scale Shock (e.g., 'Stare at this dot for 5 seconds!', 'Why can't you smell yourself?', 'Can your fingers EVER actually touch?')",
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
            if e.code == 429 and "insufficient_quota" in body:
                raise RuntimeError(last_err) from e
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


def call_openai(prompt: str, api_key: str) -> tuple[str, str]:
    models = [OPENAI_MODEL] + [m for m in DEFAULT_OPENAI_MODELS if m != OPENAI_MODEL]
    last_err = None
    for model in models:
        payload = {
            "model": model,
            "temperature": 0.85,
            "max_tokens": 8192,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are an elite viral YouTube Shorts scriptwriter and HTML5 2D Canvas animator. "
                        "Follow every JSON, timing, and JavaScript API rule literally."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
        }
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return model, data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            last_err = f"{model} HTTP {e.code}: {body[:240]}"
            if e.code == 429 and "insufficient_quota" in body:
                raise RuntimeError(last_err) from e
            if e.code in (404, 429, 500, 502, 503, 504):
                print(f"OpenAI model {model} unavailable ({e.code}), trying next...", flush=True)
                time.sleep(2)
                continue
            raise RuntimeError(last_err) from e
        except (TimeoutError, urllib.error.URLError, OSError) as e:
            last_err = f"{model} network/timeout error: {e}"
            print(f"OpenAI model {model} timed out/errored ({e}), trying next...", flush=True)
            time.sleep(2)
            continue
    raise RuntimeError(f"All OpenAI models failed. Last error: {last_err}")


def pick_topic_and_hook(
    past_topics: list[str],
    trending_refs: list[dict],
    channel_winners: list[dict] | None,
    requested_topic: str,
    gemini_key: str,
) -> dict | None:
    """Stage 1 (Gemini): Choose a fresh physical self-test topic, Frame-1 hook, and late-twist beat brief."""
    trending_block = json.dumps(trending_refs[:5], indent=2) if trending_refs else json.dumps(TRENDING_FORMATS, indent=2)
    winners_block = (
        f"\nTOP-PERFORMING CHANNEL SHORTS (clone winning format, NEVER duplicate topic):\n{json.dumps(channel_winners, indent=2)}\n"
        if channel_winners
        else ""
    )
    topic_rule = (
        f'Build the hook brief specifically around this requested topic: "{requested_topic}".'
        if requested_topic
        else "Pick ONE brand-new physical self-test, reflex glitch, or everyday body/physics paradox viewers can test RIGHT NOW while watching (never repeat already-used topics)."
    )
    prompt = f"""You are a YouTube Shorts viral strategist for PopZap Science (all-ages science, NOT preschool).
{topic_rule}

TRENDING REFERENCES:
{trending_block}
{winners_block}
ALREADY-USED TOPICS (DO NOT REPEAT OR CLOSELY PARAPHRASE):
{json.dumps(past_topics, indent=2)}

Return ONLY valid JSON (no markdown commentary) with these exact keys:
{{
  "slug": "kebab-case-folder-name",
  "topic": "Clear science topic name",
  "hook_line": "Punchy <= 8-word spoken opening dare for Line 0",
  "frame1_banner": "2-4 WORD UPPERCASE HOOK",
  "frame1_visual": "Concrete oversized close-up or split-screen VS visual at t=0",
  "prediction_trap": "What most viewers wrongly guess will happen",
  "late_twist": "Surprising real scientific mechanism revealed only in the final 2 lines",
  "debate_prompt": "Short binary question for final screen card (e.g. DID IT WORK? | COMMENT YES / NO)",
  "inspired_by": "brief note of which trending reference or winner inspired this",
  "summary": "1-sentence mind-blowing science takeaway"
}}"""
    used_model, raw = call_gemini(prompt, gemini_key)
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    brief = json.loads(txt)
    print(f"Stage 1 topic & hook picked by {used_model}: {brief.get('topic')} ({brief.get('slug')})", flush=True)
    return brief


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:48] or "science-daily-short"


def build_prompt(
    past_topics: list[str],
    trending_refs: list[dict],
    channel_winners: list[dict] | None = None,
    requested_topic: str = "",
    error_feedback: str = "",
    topic_brief: dict | None = None,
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
    brief_block = (
        f"\nSELECTED TOPIC & HOOK BRIEF (follow this exact topic, Frame-1 hook, and late twist):\n{json.dumps(topic_brief, indent=2)}\n"
        if topic_brief
        else ""
    )
    topic_instruction = (
        f"Use the selected topic & hook brief below (slug: {topic_brief.get('slug', '')}, topic: {topic_brief.get('topic', '')})."
        if topic_brief
        else (
            f"Use this exact science topic: {requested_topic}."
            if requested_topic
            else "Pick ONE high-retention Interactive 3-Second Science Quiz or 'Try This / Happens to YOU Right Now' everyday human-body/physics mystery inspired by the trending references and channel winners below (without copying any creator's title, script, or copyrighted characters). Open mid-action with a 1-second personal test/question + 3-2-1 countdown (`K.countdown`), reveal the jaw-dropping science proof, and close with a loop-friendly twist."
        )
    )
    fix_instruction = (
        f"\nPREVIOUS ATTEMPT FAILED WITH:\n{error_feedback}\nFix that exact bug."
        if error_feedback
        else ""
    )

    return f"""You create super sharp, fast-paced, high-retention general-audience science YouTube Shorts for an all-ages science channel ("PopZapScience", teens & adults general audience, NOT a children's cartoon channel, 9:16 vertical, 17-21 seconds STRICT MAX).
{topic_instruction}
{brief_block}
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
import {{ ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, bigText }} from './core/lib.js';
...

RULES FOR script_json (TIGHT & HIGH-RETENTION, 17-21 SECONDS, ALL AGES):
- Keys: title, yt_title (<= 55 chars, mobile-safe punchy curiosity hook with 1 emoji, ending with #Shorts), yt_description (2 crisp curiosity sentences + 1 short debate question to spark comments + sources + #Shorts #PopZapScience #ScienceFacts — NEVER use #KidsScience or "for kids"), yt_tags (5-7 focused tags without #, include PopZapScience and ScienceFacts, NO kids tags), voice (vary naturally across "am_michael", "am_puck", "af_heart", "af_bella", "bm_george"), speed (1.04), lead (0.06), outro (0.25), gap (0.2), music ("bed"), sources (2+ real scientific sources like NASA, NIH, Nature, Smithsonian), lines (6-8 short punchy lines).
- Target 48-56 words TOTAL (~18-21 seconds, NEVER exceed 22s!) so viewers watch 100%+ and loop!
- 3-BEAT RETENTION ARC (CRITICAL FOR WAVE-2 BREAKOUT):
  1. HOOK (Line 0, 0-2s): Open with an instant physical challenge/dare anyone watching can try RIGHT NOW ("Try holding your nose...", "Fold paper seven times...", "Try this right now...") — NEVER open with passive trivia ("Did you know...", "Ancient people...")!
  2. LATE-TWIST BUILDUP (Lines 1-4, 2-14s): Trap the viewer's intuition ("Most people guess YES...") and build visual proof BEFORE revealing the real twist — do NOT give away the full explanation before Line 5!
  3. TWIST + DEBATE LOOP (Lines 5-6, 14-20s): Deliver the surprising scientific twist and end with a sharp incomplete/looping hook straight back into Line 0 — NEVER end with a goodbye, "follow", "subscribe", or channel name plug! In the final shot, show a binary comment-debate `K.factCard` (e.g. `K.factCard('DID IT WORK?', 'COMMENT YES / NO', 265, 0.95, '#1982C4')`) to spark comments!
- Spell numbers out ("three", "seven"). Accurate science only.
- Each line has "text" and "caps" (1-2 chunks separated by " | ", strictly 1-2 short uppercase words per chunk so captions stay huge and never clip, exactly ONE word per chunk prefixed with *).
- Every sentence ends with . ? or !; multi-line sentences split cleanly at commas/clauses.

RULES FOR shots_js (Inside Out 2D HTML5 Canvas engine, 1080x1920 — All-Ages Visual Science Style):
- Must keep the EXACT imports:
  import {{ ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, bigText }} from './core/lib.js';
  import {{ L, Le, Wd, T }} from './core/timing.js';
  import * as K from './core/kit.js';
- Export `export function buildShots() {{ ... return {{ shots: S, cues: CUES }}; }}`.
- Each shot object: `{{ id: 'S01', at: st, cam: [540, 960], zoom: 0.12, note: '...', draw(lt, d, t) {{ ... }} }}`.
- VISUAL QUALITY & RETENTION RULES (ALL-AGES SCIENCE — ZERO DEAD FRAMES):
  - SCROLL-STOPPING FRAME-1 RULE (CRITICAL FOR >70% VIEWED RATE): Frame 1 (`lt = 0`) MUST already be at 100% visibility with an unmistakable visual challenge/shock AND readable hook banner at `t = 0.00` — NEVER scale `S01`'s `K.factCard` or main prop up from `0` during `0.0-0.3s` (use `sc = 0.95 + 0.05 * Math.sin(lt * 8)` instead of `seg(lt, 0, 0.3)`!), and avoid `K.kid(...)` or plain `K.room()` openings! Pick ONE of these high-CTR Frame-1 openings (keeping `cam: [540, 560]`, `zoom: 0.16` so `K.factCard(..., 265, ...)` never clips at the top):
    (A) OVERSIZED CLOSE-UP (> 460px wide hero object drawn large directly at `t = 0`, e.g. cookie hitting tile floor with germs, two glowing fingers millimeter-apart, ice on a tongue, pulsing heart/brain, or `K.man({{ x: 540, y: 1120, s: 1.5, xray: true, ... }})` + `K.shockLines(...)` + `K.factCard('TRY THIS NOW', '...', 265, 0.95, '#FF595E')`); OR
    (B) BOLD SPLIT-SCREEN `VS` CHALLENGE (contrasting left/right vertical panels comparing MYTH vs REALITY) + `K.factCard(...)` hook badge already visible at `lt = 0`.
  - FAST CUT PACING & VISUAL VARIETY: Use 7-9 shots total (matched to the 6-8 lines). NEVER hold any single shot longer than 3.0 seconds (keep S01 <= 2.4s!). NEVER repeat the same background scene on 3+ consecutive shots — alternate between custom high-contrast backdrops, `K.xray(t)`, `K.insideStomach(t)`, `K.labScene(t)`, split-screen `VS` panels, `K.spaceScene(t)`, `K.oceanScene(t)`, and `K.room()`. NEVER make an explanation shot out of floating text alone — every shot MUST show a chunky animated visual diagram (`>= 220px` wide) illustrating the mechanism!
  - ZERO OVERLAPPING UI CARDS: Call `K.factCard(...)` AT MOST ONCE per shot (y = 240). Never stack two `K.factCard`s in one shot or let text badges overlap `K.countdown(...)`.
  - CONTINUOUS MOTION & ZERO BLANK RECTANGLES: Make ALL foreground props BIG and CHUNKY (>= 200px wide, thick `#1A1A1E` outlines, vibrant colors) with constant animation (`cam` zoom, `K.man(...)` / `K.xray(t)`, orbiting/moving objects, `K.sparkles`) — NEVER draw a plain flat box/rectangle with text for several seconds, and NEVER apply negative `ctx.scale(-1, 1)` around labels/letters like `N`/`S`.
  - ZERO PROMO OUTRO CARDS: NEVER draw `POPZAPSCIENCE`, `STAY SAFE`, `SUBSCRIBE`, or `FOLLOW` banners/cards in any shot. The final shot must show the payoff demonstration looping back to Shot 1.
  - Use `K.man(...)`, `K.xray(t)`, `K.insideStomach(t)`, `K.heart`, `K.stomach`, `K.stopwatch`, and custom-drawn `ctx` scientific diagrams for an all-ages explainer look. Do NOT use child mascot `K.kid(...)`.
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


BANNED_OUTRO_TERMS = ("POPZAPSCIENCE", "STAY SAFE", "SUBSCRIBE", "FOLLOW FOR MORE", "DID YOU KNOW", "FUN FACT")


def validate_shots_source(shots_js: str) -> list[str]:
    """Catch static promo banners, filler labels, and hidden Frame-1 hook cards before TTS/Chrome."""
    issues: list[str] = []
    upper = shots_js.upper()
    hits = [term for term in BANNED_OUTRO_TERMS if term in upper]
    if hits:
        issues.append(f"Remove promo/filler text ({', '.join(hits)}) from shots.js and use specific challenge hooks.")
    s01_m = re.search(r"id:\s*['\"]S01['\"].*?(?=id:\s*['\"]S02['\"]|return\s*\{)", shots_js, re.DOTALL)
    if s01_m and re.search(r"factCard\([^\n;]*seg\(\s*lt\s*,\s*0", s01_m.group(0)):
        issues.append("S01 must show K.factCard at full scale at lt=0 (never scale from 0 via seg(lt, 0, ...)).")
    return issues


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
        s01_dur = float(spans[0][1]) - float(spans[0][0])
        if s01_dur > 2.8:
            issues.append(f"S01 lasts {s01_dur:.2f}s (keep Frame-1 shot S01 <= 2.4s so pacing hooks fast).")
        max_shot = max(float(e) - float(s) for s, e in spans)
        if max_shot > 3.3:
            issues.append(
                f"Longest shot lasts {max_shot:.2f}s (keep every shot <= 3.0s; split long explanations into fresh cuts)."
            )
    return issues


def generate_project(requested_topic: str = "") -> Path:
    gemini_key = os.environ.get("GEMINI_API_KEY", "").lstrip("\ufeff").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").lstrip("\ufeff").strip()
    if not gemini_key and not openai_key:
        raise SystemExit("Neither GEMINI_API_KEY nor OPENAI_API_KEY is set.")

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

    topic_brief = None
    if gemini_key:
        try:
            topic_brief = pick_topic_and_hook(past_topics, trending_refs, channel_winners, requested_topic, gemini_key)
        except Exception as exc:
            print(f"Stage 1 Gemini topic/hook picker failed ({exc}); Stage 2 will pick topic directly.", flush=True)

    error_feedback = ""
    for attempt in range(1, 4):
        print(f"Generating Short script & shots (attempt {attempt}/3)...", flush=True)
        prompt = build_prompt(past_topics, trending_refs, channel_winners, requested_topic, error_feedback, topic_brief)
        used_model = ""
        raw = ""
        if openai_key:
            try:
                used_model, raw = call_openai(prompt, openai_key)
            except Exception as exc:
                print(f"OpenAI Stage 2 failed ({exc}); falling back to Gemini...", flush=True)
        if not raw:
            if not gemini_key:
                raise RuntimeError("OpenAI failed and GEMINI_API_KEY is not set for fallback.")
            used_model, raw = call_gemini(prompt, gemini_key)
        print(f"Generated script & shots with model: {used_model}", flush=True)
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
