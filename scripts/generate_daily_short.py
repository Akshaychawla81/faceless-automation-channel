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
OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "nvidia/nemotron-3.5-lightning:free")
DEFAULT_OPENROUTER_MODELS = [
    m.strip()
    for m in os.environ.get(
        "OPENROUTER_MODELS",
        "nvidia/nemotron-3.5-lightning:free,openrouter/free,google/gemma-4-31b-it:free,google/gemma-4-26b-a4b-it:free",
    ).split(",")
    if m.strip()
]

TRENDING_FORMATS = [
    "Physical Body Self-Test Dare (e.g., 'Try crossing your fingers and touching your nose!', 'Can you lick your elbow?', 'Try lifting your ring finger while curling your middle finger!')",
    "On-Screen Optical or Sensory Brain Glitch (e.g., 'Stare at this dot for 5 seconds!', 'Find your eye blind spot right now!', 'Pinocchio hand-illusion or stroop color lag!')",
    "Reflex & Proprioception Body Trick (e.g., 'Press your arms against a doorway for 30 seconds!', 'Why you cannot jump while keeping heels against a wall!')",
    "Auditory & Brain-Wiring Illusion (e.g., 'You cannot hum while holding your nose!', 'Why your brain hears two different words in the McGurk effect!')",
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


def call_openrouter(prompt: str, api_key: str) -> tuple[str, str]:
    models = [OPENROUTER_MODEL] + [m for m in DEFAULT_OPENROUTER_MODELS if m != OPENROUTER_MODEL]
    last_err = None
    for model in models:
        use_no_reason = ("nemotron" in model or model == "openrouter/free")
        for include_reasoning in ([True, False] if use_no_reason else [False]):
            payload = {
                "model": model,
                "temperature": 0.85,
                "max_tokens": 2500,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are an elite viral YouTube Shorts scriptwriter. "
                            "Return ONLY valid JSON matching the exact requested keys and word limits."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
            }
            if include_reasoning:
                payload["reasoning"] = {"effort": "none"}
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                    "HTTP-Referer": "https://github.com/Akshaychawla81/faceless-automation-channel",
                    "X-Title": "PopZap Science Shorts",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=45) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                content = (data.get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
                if not content:
                    last_err = f"{model} returned empty content"
                    break
                return model, content
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="replace")
                last_err = f"{model} HTTP {e.code}: {body[:240]}"
                if e.code == 400 and include_reasoning:
                    continue
                if e.code in (400, 404, 429, 500, 502, 503, 504):
                    print(f"OpenRouter model {model} unavailable ({e.code}), trying next...", flush=True)
                    time.sleep(1)
                    break
                raise RuntimeError(last_err) from e
            except (TimeoutError, urllib.error.URLError, OSError) as e:
                last_err = f"{model} network/timeout error: {e}"
                print(f"OpenRouter model {model} timed out/errored ({e}), trying next...", flush=True)
                time.sleep(1)
                break
    raise RuntimeError(f"All OpenRouter models failed. Last error: {last_err}")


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
        else (
            "Pick ONE brand-new high-retention interactive self-test or real-time brain/body glitch ONLY — strictly matching the exact style of 'I Can Make You Feel Two Noses!', '99% FAIL This Finger Test!', and 'You Can't Hum Holding Your Nose!' (never passive trivia, food/object facts, or history explainers; never repeat already-used topics): "
            "(1) Physical body self-test dare viewers can try RIGHT NOW (finger locks, balance traps, flexibility limits, reflex/tendon glitches, swallowing/breathing limits), OR "
            "(2) On-screen optical, sensory, or auditory brain illusion viewers experience instantly while watching (blind-spot vanish, color afterimage, motion-induced blindness, stroop/sound illusion)."
        )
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


def build_script_prompt(
    past_topics: list[str],
    trending_refs: list[dict],
    channel_winners: list[dict] | None = None,
    requested_topic: str = "",
    error_feedback: str = "",
    topic_brief: dict | None = None,
) -> str:
    ref_script = (TEMPLATE / "script.json").read_text(encoding="utf-8")
    trending_block = json.dumps(trending_refs[:5], indent=2) if trending_refs else json.dumps(TRENDING_FORMATS, indent=2)
    winners_block = (
        f"\nYOUR OWN TOP-PERFORMING CHANNEL SHORTS (clone winning angle, NEVER duplicate):\n{json.dumps(channel_winners, indent=2)}\n"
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
            else "Pick ONE high-retention physical self-test or everyday human-body/physics paradox."
        )
    )
    fix_instruction = f"\nPREVIOUS ATTEMPT FAILED WITH:\n{error_feedback}\nFix that exact bug." if error_feedback else ""

    return f"""You write ultra-sharp, viral general-audience science YouTube Shorts scripts for "PopZapScience" (17-21 seconds STRICT MAX).
{topic_instruction}
{brief_block}
TRENDING ALL-AGES SCIENCE REFERENCES:
{trending_block}
{winners_block}
Already-used topics (DO NOT REPEAT):
{json.dumps(past_topics, indent=2)}

Return ONLY valid JSON (no markdown fences, no commentary) in this exact shape:
{{
  "slug": "kebab-case-folder-name",
  "inspired_by": "brief note of which trending topic/format inspired this",
  "summary": "1-sentence mind-blowing science takeaway",
  "script_json": {{ ... }}
}}

RULES FOR script_json (TIGHT & HIGH-RETENTION, 17-21 SECONDS, ALL AGES):
- Keys: title, yt_title (<= 55 chars, mobile-safe punchy curiosity hook with 1 emoji, ending with #Shorts), yt_description (2 crisp curiosity sentences + 1 short debate question + subtle series tease like "Follow for the next Body Glitch tomorrow at 6:30 PM IST!" + sources + #Shorts #PopZapScience #ScienceFacts — NEVER use #KidsScience or "for kids"), yt_tags (5-7 focused tags without #, include PopZapScience and ScienceFacts, NO kids tags), voice (vary naturally across "am_michael", "am_puck", "af_heart", "af_bella", "bm_george"), speed (1.04), lead (0.06), outro (0.25), gap (0.2), music ("bed"), sources (2+ real scientific sources like NASA, NIH, Nature, Smithsonian), lines (6-8 short punchy lines).
- Target 48-56 words TOTAL (~18-21 seconds, NEVER exceed 22s!) so viewers watch 100%+ and loop!
- 3-BEAT RETENTION ARC:
  1. HOOK (Line 0, 0-2s): Open with an instant physical challenge/dare anyone watching can try RIGHT NOW — NEVER open with passive trivia ("Did you know...", "Ancient people...")!
  2. LATE-TWIST BUILDUP (Lines 1-4, 2-14s): Trap the viewer's intuition and build suspense BEFORE revealing the twist — do NOT give away the full explanation before Line 5!
  3. TWIST + LOOP (Lines 5-6, 14-20s): Deliver the surprising scientific twist completely (never leave viewers feeling clickbaited) and end with a sharp incomplete/looping hook straight back into Line 0 — NEVER end with a goodbye, "follow", "subscribe", or channel name plug in spoken text! (Put the series/Part-2 subscriber hook in `yt_description`, e.g. "Body Glitch Series — Part 2 tomorrow at 6:30 PM IST!").
- Spell numbers out ("three", "seven"). Accurate science only.
- Spoken `text` must read smoothly aloud with NO slash `/` or pipe `|` characters (write natural spoken questions like "Did you feel two noses?" in `text`; keep short `YES / NO` labels only in `caps` or `shots.js`).
- Each line has "text" and "caps" (1-2 chunks separated by " | ", strictly 1-2 short uppercase words per chunk, exactly ONE word per chunk prefixed with *).
- Every sentence ends with . ? or !; multi-line sentences split cleanly at commas/clauses.
{fix_instruction}

REFERENCE script.json:
{ref_script}
"""


def build_shots_prompt(script_json: dict, topic_brief: dict | None = None, error_feedback: str = "") -> str:
    ref_shots = (TEMPLATE / "src/shots.js").read_text(encoding="utf-8")
    brief_block = f"\nVISUAL HOOK & DEBATE BRIEF:\n{json.dumps(topic_brief, indent=2)}\n" if topic_brief else ""
    fix_instruction = f"\nPREVIOUS ATTEMPT FAILED WITH:\n{error_feedback}\nFix that exact bug." if error_feedback else ""

    return f"""You animate a high-retention 1080x1920 HTML5 2D Canvas Short ("Inside Out" engine) for this EXACT locked script_json:
{json.dumps(script_json, indent=2, ensure_ascii=False)}
{brief_block}
Return ONLY valid JavaScript for `src/shots.js` (no markdown fences, no commentary).

RULES FOR src/shots.js:
- Must keep the EXACT imports:
  import {{ ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, bigText }} from './core/lib.js';
  import {{ L, Le, Wd, T }} from './core/timing.js';
  import * as K from './core/kit.js';
- Export `export function buildShots() {{ ... return {{ shots: S, cues: CUES }}; }}`.
- Each shot object: `{{ id: 'S01', at: st, cam: [540, 960], zoom: 0.12, note: '...', draw(lt, d, t) {{ ... }} }}`.
- VISUAL QUALITY & RETENTION RULES (ALL-AGES SCIENCE — ZERO DEAD FRAMES):
  - SCROLL-STOPPING FRAME-1 RULE (CRITICAL FOR >70% VIEWED RATE): Frame 1 (`lt = 0`) MUST already be at 100% visibility with an unmistakable visual challenge/shock AND readable hook banner at `t = 0.00` — NEVER scale `S01`'s `K.factCard` or main prop up from `0` during `0.0-0.3s` (use `sc = 0.95 + 0.03 * Math.sin(lt * 8)` instead of `seg(lt, 0, 0.3)`!), and avoid `K.kid(...)` or plain `K.room()` openings! Keep `cam: [540, 560]`, `zoom: 0.16` on S01 so `K.factCard(..., 265, ...)` never clips at the top.
  - FAST CUT PACING & VISUAL VARIETY: Use 7-9 shots total (matched to the {len(script_json.get('lines', []))} lines). NEVER hold any single shot longer than 3.0 seconds (keep S01 <= 2.4s!). NEVER repeat the same background scene on 3+ consecutive shots — alternate between custom high-contrast backdrops, `K.xray(t)`, `K.insideStomach(t)`, `K.labScene(t)`, split-screen `VS` panels, `K.spaceScene(t)`, `K.oceanScene(t)`, and `K.room()`. NEVER make an explanation shot out of floating text alone — every shot MUST show a chunky animated visual diagram (`>= 220px` wide) illustrating the mechanism!
  - FINAL SHOT DEBATE CARD: In the final shot, show a binary comment-debate `K.factCard` (e.g. `K.factCard('DID IT WORK?', 'COMMENT YES / NO', 265, 0.95, '#1982C4')`) while demonstrating the loop payoff back to Shot 1.
  - ZERO OVERLAPPING UI CARDS: Call `K.factCard(...)` AT MOST ONCE per shot (y = 240-275). Never stack two `K.factCard`s in one shot or let text badges overlap `K.countdown(...)`.
  - CONTINUOUS MOTION & ZERO BLANK RECTANGLES: Make ALL foreground props BIG and CHUNKY (>= 200px wide, thick `#1A1A1E` outlines, vibrant colors) with constant animation — NEVER apply negative `ctx.scale(-1, 1)` around labels/letters like `N`/`S`.
  - ZERO PROMO OUTRO CARDS: NEVER draw `POPZAPSCIENCE`, `STAY SAFE`, `SUBSCRIBE`, or `FOLLOW` banners/cards in any shot.
  - Use `K.man(...)`, `K.xray(t)`, `K.insideStomach(t)`, `K.heart`, `K.stomach`, `K.stopwatch`, and custom-drawn `ctx` scientific diagrams. Do NOT use child mascot `K.kid(...)`.
  - EXACT SIGNATURES:
    - `K.factCard(labelTxt, valueTxt, y = 240, sc = 1, col = '#FF595E')` — NO `x` argument!
    - `K.countdown(n, x = 540, y = 320, sc = 1, col = '#FF595E')`
    - `K.redX(x = 540, y = 850, s = 1, a = 1)`
    - `K.sparkles(x, y, t, count = 8, col = '#FFD43B')`
  - Keep `K.factCard` / `K.countdown` / labels at y 200-440 and foreground props/characters at y 650-1080 so NOTHING overlaps captions at y 1400.
- STRICT API RULE — NEVER call undefined helpers or reference `script_json` inside `shots.js`! `C` ONLY has keys: `skin, pink, red, cyan, yellow, bg, pinkLight, pinkDark, skinShade, navy, xnavy, hair, hairHi, shirt, shirtShade, pants, pantsShade, ink, mouth, gum, gumEdge, white, stomachBg, stomachBgDark, stomachFold, floor, sky, leaf, pot, watch`. `K` ONLY has: `skyScene, spaceScene, oceanScene, labScene, sparkles, factCard, countdown, kid, room, xray, insideStomach, man, gum, stomach, heart, stopwatch, calendar, pill, tag, redX, arrow, warning, chomper, burst, speedLines, shockLines, gutTube, ARM, armPose, foodAt`. `K.ARM` ONLY has keys: `down, mouth, point, wave, hip`.
- Every `Wd('word', lineIndex)` MUST match a literal word inside `script_json.lines[lineIndex].text` (or just use `cut(i) + offset`).
- Valid cue types for tools/mix.py: whoosh, slide, pop, plop, gulp, boing, bubbles, sizzle, sparkle, thud, slam, tock, zip, alarm.
{fix_instruction}

REFERENCE src/shots.js (first 60 lines pattern):
{chr(10).join(ref_shots.splitlines()[:60])}
"""


def parse_json_payload(raw: str) -> dict:
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}", txt)
        if m:
            return json.loads(m.group(0))
        raise


def parse_shots_code(raw: str) -> str:
    txt = raw.strip()
    if "===SHOTS_JS===" in txt:
        txt = txt.split("===SHOTS_JS===", 1)[1]
    txt = re.sub(r"^```(?:js|javascript)?\s*|\s*```$", "", txt.strip(), flags=re.IGNORECASE)
    return txt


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
    openrouter_key = os.environ.get("OPENROUTER_API_KEY", "").lstrip("\ufeff").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").lstrip("\ufeff").strip()
    if not gemini_key and not openrouter_key and not openai_key:
        raise SystemExit("No LLM API key is set (GEMINI_API_KEY / OPENROUTER_API_KEY / OPENAI_API_KEY).")

    history = (
        json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        if HISTORY_FILE.exists()
        else {"topics": [], "uploads": []}
    )
    past_topics = list(dict.fromkeys(
        list(history.get("topics", [])) + [u.get("title", "") for u in history.get("uploads", []) if u.get("title")]
    ))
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

    script_payload = None
    script_feedback = ""
    shots_feedback = ""
    for attempt in range(1, 4):
        if script_payload is None:
            print(f"Stage 2: Generating script_json (attempt {attempt}/3)...", flush=True)
            s_prompt = build_script_prompt(
                past_topics, trending_refs, channel_winners, requested_topic, script_feedback, topic_brief
            )
            s_model, s_raw = "", ""
            if openrouter_key:
                try:
                    s_model, s_raw = call_openrouter(s_prompt, openrouter_key)
                except Exception as exc:
                    print(f"OpenRouter script step unavailable ({exc}); trying next provider...", flush=True)
            if not s_raw and openai_key:
                try:
                    s_model, s_raw = call_openai(s_prompt, openai_key)
                except Exception as exc:
                    print(f"OpenAI script step unavailable ({exc}); falling back to Gemini...", flush=True)
            if not s_raw:
                if not gemini_key:
                    raise RuntimeError("OpenRouter/OpenAI failed and GEMINI_API_KEY is not set for fallback.")
                s_model, s_raw = call_gemini(s_prompt, gemini_key)
            print(f"Stage 2 script_json generated with: {s_model}", flush=True)
            try:
                script_payload = parse_json_payload(s_raw)
                script_json = script_payload["script_json"]
                slug = slugify(script_payload.get("slug") or script_json["title"])
            except Exception as exc:
                script_payload = None
                script_feedback = f"Script JSON parsing failed: {exc}"
                print(f"Attempt {attempt} script parse error: {exc}", flush=True)
                continue

        script_json = script_payload["script_json"]
        slug = slugify(script_payload.get("slug") or script_json["title"])
        print(f"Stage 3: Generating src/shots.js with Gemini (attempt {attempt}/3)...", flush=True)
        if not gemini_key:
            raise RuntimeError("GEMINI_API_KEY is required for Stage 3 shots.js generation.")
        sh_model, sh_raw = call_gemini(build_shots_prompt(script_json, topic_brief, shots_feedback), gemini_key)
        print(f"Stage 3 shots.js generated with: {sh_model}", flush=True)
        shots_js = parse_shots_code(sh_raw)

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
            shots_feedback = f"node --check src/shots.js failed:\n{syn.stderr}"
            print(f"Attempt {attempt} failed syntax check: {shots_feedback}", flush=True)
            continue

        src_issues = validate_shots_source(shots_js)
        if src_issues and attempt < 3:
            shots_feedback = " ".join(src_issues)
            print(f"Attempt {attempt} failed source quality gate: {shots_feedback}", flush=True)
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
                shots_feedback = f"Command {' '.join(cmd)} failed:\n{res.stdout}\n{res.stderr}"
                print(f"Attempt {attempt} failed check: {shots_feedback[:400]}", flush=True)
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
                if "Total audio duration" in msg:
                    script_payload = None
                    script_feedback = msg
                else:
                    shots_feedback = msg
                print(f"Attempt {attempt} failed retention gate: {msg}", flush=True)
                continue
            print(f"Warning on final attempt: {msg}", flush=True)

        print(f"Inspired by: {script_payload.get('inspired_by', 'trending body-test formats')}")
        return proj_dir

    raise RuntimeError(f"Failed to generate a valid Short after 3 attempts. Last error:\n{shots_feedback or script_feedback}")


if __name__ == "__main__":
    topic = " ".join(sys.argv[1:]).strip()
    out = generate_project(topic)
    print(f"GENERATED_PROJECT={out}")
