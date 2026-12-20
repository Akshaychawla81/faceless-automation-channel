"""Generate a Hyperframes + 3D Macro Renders + Edge TTS + Whisper + FFmpeg Science Short."""

import base64
import json
import os
import shutil
import time
import urllib.error
import urllib.request
from pathlib import Path

from generate_daily_short import (
    HISTORY_FILE,
    call_gemini,
    call_openai,
    call_openrouter,
    parse_json_payload,
    slugify,
)
from hf_pipeline import build_audio, mux_final_video, write_and_render_hyperframes
from trending_kids import fetch_channel_winners, fetch_trending_kids_shorts

ROOT = Path(__file__).resolve().parent.parent

ROTATING_VOICES = [
    "en-US-AndrewNeural",
    "en-US-BrianNeural",
    "en-GB-RyanNeural",
    "en-US-GuyNeural",
]

GEMINI_IMAGE_INTERACTIONS_MODELS = [
    m.strip()
    for m in os.environ.get(
        "GEMINI_IMAGE_MODELS",
        "gemini-nano-banana-2.1,gemini-3.1-flash-image",
    ).split(",")
    if m.strip()
]

GEMINI_IMAGE_GENERATE_MODELS = [
    "gemini-2.5-flash-image",
    "gemini-2.0-flash-exp-image-generation",
]


class ImageGenUnavailableError(RuntimeError):
    """Raised when all external image generation APIs fail or exhaust quota."""


def _generate_image_gemini_interactions(prompt: str, api_key: str) -> bytes:
    last_err = None
    for model in GEMINI_IMAGE_INTERACTIONS_MODELS:
        url = "https://generativelanguage.googleapis.com/v1beta/interactions"
        payload = {
            "model": model,
            "input": prompt,
            "response_format": {
                "type": "image",
                "aspect_ratio": "9:16",
                "image_size": "1K",
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
                "Api-Revision": "2026-05-20",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            out_img = data.get("output_image") or {}
            b64 = out_img.get("data")
            if not b64:
                for out in data.get("outputs") or []:
                    if out.get("type") == "image" and out.get("data"):
                        b64 = out["data"]
                        break
            if b64:
                return base64.b64decode(b64)
            last_err = f"{model} returned no image data"
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            last_err = f"{model} HTTP {e.code}: {body[:200]}"
            time.sleep(1.5)
        except Exception as e:
            last_err = f"{model} error: {e}"
            time.sleep(1.5)
    raise RuntimeError(last_err or "Gemini interactions image gen failed")


def _generate_image_gemini_content(prompt: str, api_key: str) -> bytes:
    last_err = None
    for model in GEMINI_IMAGE_GENERATE_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseModalities": ["IMAGE"],
                "imageConfig": {"aspectRatio": "9:16"},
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
            for cand in data.get("candidates") or []:
                for part in (cand.get("content") or {}).get("parts") or []:
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        return base64.b64decode(inline["data"])
            last_err = f"{model} returned no inlineData image"
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            last_err = f"{model} HTTP {e.code}: {body[:200]}"
            time.sleep(1.5)
        except Exception as e:
            last_err = f"{model} error: {e}"
            time.sleep(1.5)
    raise RuntimeError(last_err or "Gemini generateContent image gen failed")


def _generate_image_openai(prompt: str, api_key: str) -> bytes:
    last_err = None
    for model, size in (("gpt-image-1", "1024x1536"), ("dall-e-3", "1024x1792")):
        payload = {
            "model": model,
            "prompt": prompt,
            "n": 1,
            "size": size,
        }
        if model == "dall-e-3":
            payload["response_format"] = "b64_json"
        req = urllib.request.Request(
            "https://api.openai.com/v1/images/generations",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            item = (data.get("data") or [{}])[0]
            if item.get("b64_json"):
                return base64.b64decode(item["b64_json"])
            if item.get("url"):
                with urllib.request.urlopen(item["url"], timeout=60) as img_r:
                    return img_r.read()
            last_err = f"{model} returned empty image payload"
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            last_err = f"{model} HTTP {e.code}: {body[:200]}"
            time.sleep(1.5)
        except Exception as e:
            last_err = f"{model} error: {e}"
            time.sleep(1.5)
    raise RuntimeError(last_err or "OpenAI image gen failed")


def generate_macro_image(prompt: str, out_path: Path, gemini_key: str, openai_key: str) -> None:
    """Generate a vertical 9:16 3D macro image using Gemini or OpenAI fallback."""
    errors = []
    if gemini_key:
        for fn in (_generate_image_gemini_interactions, _generate_image_gemini_content):
            try:
                raw = fn(prompt, gemini_key)
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_bytes(raw)
                print(f"Generated {out_path.name} ({len(raw) // 1024} KB) via {fn.__name__}", flush=True)
                return
            except Exception as exc:
                errors.append(str(exc))
    if openai_key:
        try:
            raw = _generate_image_openai(prompt, openai_key)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(raw)
            print(f"Generated {out_path.name} ({len(raw) // 1024} KB) via OpenAI", flush=True)
            return
        except Exception as exc:
            errors.append(str(exc))
    raise ImageGenUnavailableError(" | ".join(errors) or "No image generation API succeeded")


def build_hf_plan_prompt(
    past_topics: list[str],
    trending_refs: list[dict],
    channel_winners: list[dict],
    requested_topic: str,
    feedback: str = "",
) -> str:
    topic_rule = (
        f"REQUIRED TOPIC OVERRIDE: Create this exact topic: {requested_topic}"
        if requested_topic
        else (
            "Pick ONE fresh, surprising everyday-science, physics, biology, or hidden-design mystery "
            "(for example: why lightning zigzags, why metal feels freezing cold at room temperature, "
            "why onions make you cry, why ice floats on water, why soap destroys viruses, "
            "why bruises turn green and yellow, or why blood looks blue under skin). "
            "NEVER repeat or rehash any covered slug/topic below."
        )
    )
    trend_lines = "\n".join(
        f"- {r.get('title', '')} ({r.get('views', 0):,} views)" for r in trending_refs[:8]
    ) or "- Why Everyday Engineering Tricks Work"
    win_lines = "\n".join(
        f"- {w.get('title', '')} ({w.get('views', 0):,} views)" for w in channel_winners[:5]
    ) or "- Watch These Yellow Dots VANISH! #Shorts"
    fb_block = f"\nPREVIOUS ATTEMPT ERROR TO FIX:\n{feedback}\n" if feedback else ""

    return f"""You are the lead showrunner for PopZap Science YouTube Shorts (Hyperframes + 3D Macro Documentary style).
{topic_rule}
{fb_block}
ALREADY COVERED TOPICS (DO NOT REPEAT):
{json.dumps(past_topics[-60:], indent=2)}

CHANNEL TOP PERFORMERS (match this curiosity & hook energy):
{win_lines}

TRENDING SCIENCE HOOKS:
{trend_lines}

OUTPUT STRICTLY ONE VALID JSON OBJECT WITH THESE EXACT KEYS:
{{
  "slug": "short-kebab-case-slug",
  "yt_title": "Punchy Title Under 55 Chars! 🤯 #Shorts",
  "yt_description": "2 engaging sentences summarizing the science twist + CTA question.\\n\\n#ScienceFacts #Physics #PopZapScience #Shorts",
  "yt_tags": ["PopZapScience", "ScienceFacts", "Physics", "Shorts"],
  "script": "125 to 150 word tight documentary script (~43-48 seconds spoken). Start IMMEDIATELY on a visual object/phenomenon hook in sentence 1 (no greetings, no subscribe beg). Break a common myth in sentence 2-3, explain the real micro-scale physics/biology cutaway step by step, and finish on a sharp memorable payoff sentence.",
  "image_prompts": {{
    "hook": "Vertical 9:16 photorealistic dark-studio 3D macro close-up photograph of the subject on #070b14 slate-navy backdrop, dramatic rim lighting, razor-sharp detail near center/lower-center, clean dark empty top 25% and bottom 20% for text overlays. Strictly NO text, NO letters, NO numbers, NO watermarks.",
    "cutaway": "Vertical 9:16 photorealistic 3D engineering/science cross-section macro cutaway render showing internal layers/mechanism on #070b14 dark slate-navy background, crisp studio rim lighting, dark empty top 25% and bottom 20%. Strictly NO text, NO arrows, NO numbers, NO labels.",
    "physics": "Vertical 9:16 photorealistic 3D macro scientific visualization showing invisible forces/waves/molecules/temperature reacting inside or against the object on #070b14 dark slate-navy backdrop, luminous contrast, dark unobstructed top 25% and bottom 20%. Strictly NO text, NO numbers, NO labels."
  }},
  "scenes": [
    {{
      "asset": "hook.jpg",
      "template": "hook_ring",
      "start_word": "first word of script",
      "cue_word": "specific noun in scene 1 where target ring pops",
      "pill": "2-WORD PILL",
      "headline": "Short 4-5 Word Hook",
      "highlight": "2 Words",
      "accent_color": "#f5b71b",
      "callout": "2-4 WORD CALLOUT",
      "focus_x": 540,
      "focus_y": 1060
    }},
    {{
      "asset": "hook.jpg",
      "template": "myth_split",
      "start_word": "exact word where myth twist starts",
      "cue_word": "danger/shock word",
      "pill": "MYTH BUSTED",
      "headline": "Short 4-Word Twist",
      "highlight": "2 Words",
      "accent_color": "#ef4444",
      "callout": "SHORT SHOCK STAMP!",
      "left_label": "WRONG ASSUMPTION",
      "left_value": "SHORT FACT",
      "right_label": "REAL DANGER",
      "right_value": "SHORT FACT"
    }},
    {{
      "asset": "cutaway.jpg",
      "template": "cutaway_flow",
      "start_word": "exact word starting mechanism cutaway",
      "cue_word": "key mechanism word",
      "pill": "INSIDE VIEW",
      "headline": "Short Cutaway Title",
      "highlight": "2 Words",
      "accent_color": "#38bdf8",
      "left_label": "METRIC A",
      "left_value": "VAL A",
      "right_label": "METRIC B",
      "right_value": "VAL B"
    }},
    {{
      "asset": "physics.jpg",
      "template": "scale_ruler",
      "start_word": "exact word starting force/scale",
      "cue_word": "key number/scale word",
      "pill": "SCALE SHOCK",
      "headline": "Short Physics Title",
      "highlight": "2 Words",
      "accent_color": "#fb923c",
      "callout": "SHORT SCALE STAMP",
      "left_label": "MEASURE",
      "left_value": "NUMBER",
      "right_label": "FACTOR",
      "right_value": "COMPARISON"
    }},
    {{
      "asset": "physics.jpg",
      "template": "impact_bounce",
      "start_word": "exact word starting reaction/impact",
      "cue_word": "impact action verb",
      "pill": "PHYSICS RULE",
      "headline": "Short Impact Title",
      "highlight": "2 Words",
      "accent_color": "#f87171",
      "callout": "SHORT IMPACT STAMP!"
    }},
    {{
      "asset": "cutaway.jpg",
      "template": "payoff_cards",
      "start_word": "exact word starting final takeaway",
      "cue_word": "final concept word",
      "pill": "SMART DESIGN",
      "headline": "Short Takeaway Line",
      "highlight": "2 Words",
      "accent_color": "#34d399",
      "left_label": "PROCESS A",
      "left_value": "RESULT A",
      "right_label": "PROCESS B",
      "right_value": "RESULT B"
    }}
  ]
}}
RULES:
- Output ONLY valid JSON. No markdown fences or commentary.
- Every `start_word` and `cue_word` MUST appear verbatim in `script` in chronological order.
- Keep `headline` <= 5 words, `pill` <= 3 words, `callout` <= 4 words so UI never wraps badly.
"""


def generate_project(requested_topic: str = "") -> Path:
    gemini_key = os.environ.get("GEMINI_API_KEY", "").lstrip("\ufeff").strip()
    openrouter_key = os.environ.get("OPENROUTER_API_KEY", "").lstrip("\ufeff").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").lstrip("\ufeff").strip()
    if not gemini_key and not openrouter_key and not openai_key:
        raise RuntimeError("Missing LLM API key (GEMINI_API_KEY / OPENROUTER_API_KEY / OPENAI_API_KEY)")

    history = (
        json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        if HISTORY_FILE.exists()
        else {"topics": [], "uploads": []}
    )
    past_topics = history.get("topics", [])
    trending_refs = fetch_trending_kids_shorts()
    channel_winners = fetch_channel_winners()

    plan = None
    feedback = ""
    for attempt in range(1, 4):
        prompt = build_hf_plan_prompt(past_topics, trending_refs, channel_winners, requested_topic, feedback)
        model_used, raw = "", ""
        for provider_name, fn, key in (
            ("Gemini", call_gemini, gemini_key),
            ("OpenRouter", call_openrouter, openrouter_key),
            ("OpenAI", call_openai, openai_key),
        ):
            if not key:
                continue
            try:
                model_used, raw = fn(prompt, key)
                break
            except Exception as exc:
                print(f"Plan provider {provider_name} failed ({exc}); trying next...", flush=True)
        if not raw:
            raise RuntimeError("All LLM providers failed to produce Hyperframes plan")
        print(f"Hyperframes plan generated with {model_used} (attempt {attempt})", flush=True)
        try:
            plan = parse_json_payload(raw)
            if len(plan.get("scenes", [])) != 6 or not plan.get("script") or not plan.get("image_prompts"):
                raise ValueError("Missing script, 3 image_prompts, or 6 scenes")
            break
        except Exception as exc:
            feedback = str(exc)
            plan = None
    if not plan:
        raise RuntimeError(f"Invalid Hyperframes plan after 3 attempts: {feedback}")

    slug = slugify(plan.get("slug") or plan.get("yt_title") or "hf-science-short")
    proj_dir = ROOT / "work" / slug
    if proj_dir.exists():
        shutil.rmtree(proj_dir)
    assets_dir = proj_dir / "hf-project" / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    # Generate the 3 bespoke 9:16 3D macro images BEFORE rendering
    prompts = plan["image_prompts"]
    for key_name, fname in (("hook", "hook.jpg"), ("cutaway", "cutaway.jpg"), ("physics", "physics.jpg")):
        generate_macro_image(prompts[key_name], assets_dir / fname, gemini_key, openai_key)

    voice = ROTATING_VOICES[len(past_topics) % len(ROTATING_VOICES)]
    words_payload = build_audio(proj_dir, plan["script"], voice=voice, rate="+7%", seed=19 + len(past_topics))

    script_meta = {
        "render_mode": "hyperframes",
        "title": plan.get("yt_title", slug),
        "yt_title": plan.get("yt_title", f"{slug} #Shorts")[:95],
        "yt_description": plan.get("yt_description", "#Shorts #ScienceFacts #PopZapScience"),
        "yt_tags": plan.get("yt_tags", ["PopZapScience", "ScienceFacts", "Shorts"]),
        "voice": voice,
        "script": plan["script"],
        "scenes": plan["scenes"],
    }
    (proj_dir / "script.json").write_text(json.dumps(script_meta, indent=2, ensure_ascii=False), encoding="utf-8")

    write_and_render_hyperframes(proj_dir, plan["scenes"], words_payload)
    mux_final_video(proj_dir, slug)
    return proj_dir


if __name__ == "__main__":
    p = generate_project(os.environ.get("SHORT_TOPIC", "").strip())
    print(f"HYPERFRAMES_PROJECT_READY: {p}", flush=True)
