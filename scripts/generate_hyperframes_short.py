"""Generate a Hyperframes + 3D Macro Renders + Edge TTS + Whisper + FFmpeg Science Short."""

import base64
import json
import os
import shutil
import subprocess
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


def try_api_macro_images(prompts: dict, assets_dir: Path, gemini_key: str, openai_key: str) -> bool:
    """Attempt Gemini/OpenAI 9:16 image generation; return True if all 3 succeed."""
    generated: dict[str, bytes] = {}
    for key_name in ("hook", "cutaway", "physics"):
        raw = None
        if gemini_key:
            for fn in (_generate_image_gemini_interactions, _generate_image_gemini_content):
                try:
                    raw = fn(prompts[key_name], gemini_key)
                    break
                except Exception as exc:
                    print(f"Image API ({fn.__name__}) unavailable for {key_name}: {str(exc)[:120]}", flush=True)
        if raw is None and openai_key:
            try:
                raw = _generate_image_openai(prompts[key_name], openai_key)
            except Exception as exc:
                print(f"OpenAI image API unavailable for {key_name}: {str(exc)[:120]}", flush=True)
        if raw is None:
            return False
        generated[key_name] = raw

    assets_dir.mkdir(parents=True, exist_ok=True)
    for key_name, data in generated.items():
        (assets_dir / f"{key_name}.jpg").write_bytes(data)
        print(f"Saved {key_name}.jpg ({len(data) // 1024} KB) via Image API", flush=True)
    return True


def render_threejs_macro_stills(scenes_3d: dict, proj_dir: Path) -> None:
    """Render 3 bespoke 1080x1920 PBR Three.js 3D macro stills locally/in CI via headless Chrome."""
    spec_path = proj_dir / "scenes_3d.json"
    spec_path.write_text(json.dumps(scenes_3d, indent=2), encoding="utf-8")
    assets_dir = proj_dir / "hf-project" / "assets"
    subprocess.run(
        ["node", str(ROOT / "scripts" / "render_3d_stills.mjs"), str(spec_path), str(assets_dir)],
        cwd=str(ROOT),
        check=True,
    )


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
            "why bruises turn green and yellow, why blood looks blue under skin, why mirrors flip left-right). "
            "CRITICAL: NEVER repeat or rehash ANY topic, title, or concept in the ALREADY COVERED list below."
        )
    )
    trend_lines = "\n".join(
        f"- {r.get('title', '')} ({r.get('views', 0):,} views)" for r in trending_refs[:8]
    ) or "- Why Everyday Physics Tricks Work"
    win_lines = "\n".join(
        f"- {w.get('title', '')} ({w.get('views', 0):,} views)" for w in channel_winners[:5]
    ) or "- Watch These Yellow Dots VANISH! #Shorts"
    fb_block = f"\nPREVIOUS ATTEMPT ERROR TO FIX:\n{feedback}\n" if feedback else ""

    return f"""You are the lead showrunner for PopZap Science YouTube Shorts (Hyperframes + 3D Macro Documentary style).
{topic_rule}
{fb_block}
ALREADY COVERED TOPICS & TITLES (STRICTLY DO NOT REPEAT OR VARIANT):
{json.dumps(past_topics[-80:], indent=2)}

CHANNEL TOP PERFORMERS (match curiosity & retention style):
{win_lines}

TRENDING SCIENCE HOOKS:
{trend_lines}

OUTPUT STRICTLY ONE VALID JSON OBJECT WITH THESE EXACT KEYS:
{{
  "slug": "short-kebab-case-slug",
  "yt_title": "Punchy Title Under 55 Chars! 🤯 #Shorts",
  "yt_description": "2 crisp sentences summarizing the science twist + comment question.\\n\\n#ScienceFacts #Physics #PopZapScience #Shorts",
  "yt_tags": ["PopZapScience", "ScienceFacts", "Physics", "Shorts"],
  "script": "125 to 150 word tight documentary script (~43-48s spoken). Start IMMEDIATELY with a concrete physical hook in sentence 1 (no greetings, no subscribe beg). Bust a common myth in sentence 2-3, explain the micro-scale cutaway physics step by step, and finish on a sharp memorable payoff.",
  "image_prompts": {{
    "hook": "Vertical 9:16 photorealistic dark-studio 3D macro close-up photograph on #070b14 slate-navy backdrop, dramatic rim light, sharp central hero, dark clean top 25% and bottom 20%. Strictly NO text, numbers, or labels.",
    "cutaway": "Vertical 9:16 photorealistic 3D cross-section macro cutaway render showing internal layers on #070b14 dark slate-navy backdrop, rim lighting, dark clean top 25% and bottom 20%. Strictly NO text, arrows, numbers, or labels.",
    "physics": "Vertical 9:16 photorealistic 3D macro physics visualization showing luminous forces/waves/molecules/temperature in action on #070b14 backdrop, dark unobstructed top 25% and bottom 20%. Strictly NO text or labels."
  }},
  "scenes_3d": {{
    "hook": {{
      "bg": "#070b14",
      "key_color": "#fff1d6",
      "rim_color": "#38bdf8",
      "glow_color": "#f59e0b",
      "camera": {{"pos": [3.4, 1.8, 7.2], "target": [0, -0.1, 0], "fov": 36}},
      "objects": [
        {{"type": "sphere|cylinder|box|torus|cone|capsule|ring|perforated_plate|wave_ribbon|particles", "pos": [0,0,0], "rot": [0,0.4,0], "scale": [1,1,1], "color": "#cbd5e1", "metalness": 0.85, "roughness": 0.22, "glass": false, "emissive": "#000000"}}
      ]
    }},
    "cutaway": {{
      "bg": "#070b14",
      "key_color": "#e0f2fe",
      "rim_color": "#fbbf24",
      "glow_color": "#38bdf8",
      "camera": {{"pos": [4.0, 1.4, 7.0], "target": [0, -0.1, 0], "fov": 35}},
      "objects": [
        {{"type": "box", "pos": [-0.8,0,0], "rot": [0,0.2,0], "scale": [0.4,2.2,1.8], "color": "#38bdf8", "glass": true}},
        {{"type": "perforated_plate", "pos": [0,0,0], "rot": [0,0.2,0], "scale": [1,1,1], "color": "#94a3b8", "metalness": 0.9, "roughness": 0.25}},
        {{"type": "particles", "pos": [0.6,0,0], "count": 36, "spread": [2.2,2.4,1.2], "color": "#fde047", "emissive": "#facc15", "radius": 0.06}}
      ]
    }},
    "physics": {{
      "bg": "#070b14",
      "key_color": "#fed7aa",
      "rim_color": "#ef4444",
      "glow_color": "#f97316",
      "camera": {{"pos": [2.8, 1.2, 7.4], "target": [0, -0.1, 0], "fov": 36}},
      "objects": [
        {{"type": "wave_ribbon", "pos": [-1.2,0.7,0], "amp": 0.45, "freq": 3.5, "span": 3.6, "color": "#fb923c", "emissive": "#ea580c", "radius": 0.07}},
        {{"type": "wave_ribbon", "pos": [-1.2,-0.5,0], "amp": 0.45, "freq": 3.5, "span": 3.6, "color": "#fb923c", "emissive": "#ea580c", "radius": 0.07}},
        {{"type": "cylinder", "pos": [1.0,0,0], "rot": [0,0,0.2], "scale": [0.9,1.8,0.9], "color": "#64748b", "metalness": 0.88, "roughness": 0.2}}
      ]
    }}
  }},
  "scenes": [
    {{
      "asset": "hook.jpg",
      "template": "hook_ring",
      "start_word": "first word of script",
      "cue_word": "key noun in scene 1",
      "pill": "2-WORD PILL",
      "headline": "Short 4-5 Word Hook",
      "highlight": "2 Words",
      "accent_color": "#f5b71b",
      "callout": "2-4 WORD CALLOUT",
      "focus_x": 540,
      "focus_y": 1020
    }},
    {{
      "asset": "hook.jpg",
      "template": "myth_split",
      "start_word": "exact word where myth twist starts",
      "cue_word": "shock/danger word",
      "pill": "MYTH BUSTED",
      "headline": "Short 4-Word Twist",
      "highlight": "2 Words",
      "accent_color": "#ef4444",
      "callout": "SHORT SHOCK STAMP!",
      "left_label": "WRONG ASSUMPTION",
      "left_value": "SHORT FACT",
      "right_label": "REAL PHYSICS",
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
- Output ONLY valid JSON. No markdown fences.
- Make `scenes_3d` (4 to 8 sculpted primitives per scene!) represent the ACTUAL object and micro physics of your chosen topic accurately in 3D space (center objects near y = -0.3..0.4, z = -1..1 so top/bottom text areas stay clean!).
- Every `start_word` and `cue_word` MUST appear verbatim in `script` in chronological order.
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
    past_topics = list(
        dict.fromkeys(
            list(history.get("topics", []))
            + [u.get("title", "") for u in history.get("uploads", []) if u.get("title")]
        )
    )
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
            if len(plan.get("scenes", [])) != 6 or not plan.get("script"):
                raise ValueError("Missing script or 6 scenes")
            if not plan.get("image_prompts") and not plan.get("scenes_3d"):
                raise ValueError("Missing image_prompts/scenes_3d")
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

    used_api_images = False
    if plan.get("image_prompts"):
        used_api_images = try_api_macro_images(plan["image_prompts"], assets_dir, gemini_key, openai_key)

    if not used_api_images:
        scenes_3d = plan.get("scenes_3d")
        if not scenes_3d:
            raise ImageGenUnavailableError("Image APIs unavailable and no scenes_3d spec provided")
        print("Using built-in Three.js WebGL PBR 3D macro renderer ($0/day)...", flush=True)
        render_threejs_macro_stills(scenes_3d, proj_dir)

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
