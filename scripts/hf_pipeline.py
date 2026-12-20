"""Shared Hyperframes + Edge TTS + Whisper + FFmpeg pipeline for PopZap Science Shorts."""

import asyncio
import html
import json
import re
import subprocess
from pathlib import Path

import edge_tts
import numpy as np
from faster_whisper import WhisperModel
import wave

SR = 44100
HYPERFRAMES_PKG = "hyperframes@0.10.57"


def _write_wav(path: Path, samples: np.ndarray) -> None:
    s = np.clip(samples, -0.98, 0.98)
    pcm = (s * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def make_sfx_and_bgm(out_dir: Path, duration: float, seed: int = 19) -> None:
    """Synthesize crisp documentary SFX WAVs and subtle rhythmic BGM bed."""
    sfx_dir = out_dir / "sfx"
    sfx_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    # 1. Whoosh
    t = np.linspace(0, 0.35, int(SR * 0.35), endpoint=False)
    n = rng.standard_normal(len(t))
    env = np.sin(np.pi * t / 0.35) ** 1.6
    freq = 280 + 1800 * (t / 0.35)
    whoosh = env * (
        0.35 * np.sin(2 * np.pi * np.cumsum(freq) / SR)
        + 0.45 * np.convolve(n, np.ones(18) / 18, mode="same")
    )
    _write_wav(sfx_dir / "whoosh.wav", whoosh * 0.85)

    # 2. Boom
    t = np.linspace(0, 0.55, int(SR * 0.55), endpoint=False)
    f = 115 * np.exp(-t * 4.2) + 34
    boom = np.exp(-t * 5.2) * np.sin(2 * np.pi * np.cumsum(f) / SR)
    _write_wav(sfx_dir / "boom.wav", boom * 0.9)

    # 3. Pop
    t = np.linspace(0, 0.11, int(SR * 0.11), endpoint=False)
    f = 540 * np.exp(-t * 18) + 190
    pop = np.exp(-t * 28) * np.sin(2 * np.pi * np.cumsum(f) / SR)
    _write_wav(sfx_dir / "pop.wav", pop * 0.82)

    # 4. Impact
    t = np.linspace(0, 0.30, int(SR * 0.30), endpoint=False)
    f = 340 * np.exp(-t * 14) + 78
    impact = np.exp(-t * 13) * np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.25 * np.exp(-t * 25) * np.sin(
        2 * np.pi * 1240 * t
    )
    _write_wav(sfx_dir / "impact.wav", impact * 0.88)

    # 5. Ding
    t = np.linspace(0, 0.75, int(SR * 0.75), endpoint=False)
    ding = (
        0.55 * np.sin(2 * np.pi * 880 * t) * np.exp(-t * 4.5)
        + 0.30 * np.sin(2 * np.pi * 1760 * t) * np.exp(-t * 6.5)
        + 0.15 * np.sin(2 * np.pi * 2640 * t) * np.exp(-t * 8.0)
    )
    _write_wav(sfx_dir / "ding.wav", ding * 0.85)

    # 6. Tech-pulse BGM bed
    total_len = int(SR * (duration + 1.2))
    tt = np.linspace(0, duration + 1.2, total_len, endpoint=False)
    bgm = np.zeros(total_len, dtype=np.float64)
    beat_s = 60.0 / 120.0
    notes = [220.0, 261.63, 329.63, 293.66, 220.0, 246.94, 293.66, 196.0]
    num_beats = int((duration + 1.2) / beat_s)
    for b in range(num_beats):
        start = int(b * beat_s * SR)
        seg_n = int(min(beat_s * 0.92 * SR, total_len - start))
        if seg_n <= 0:
            break
        lt = np.linspace(0, seg_n / SR, seg_n, endpoint=False)
        hz = notes[b % len(notes)]
        pluck = (0.45 * np.sin(2 * np.pi * hz * lt) + 0.15 * np.sin(2 * np.pi * hz * 2 * lt)) * np.exp(-lt * 6.2)
        bgm[start : start + seg_n] += pluck * 0.28
        if b % 2 == 0:
            kn = min(int(0.18 * SR), total_len - start)
            kt = np.linspace(0, kn / SR, kn, endpoint=False)
            kf = 95 * np.exp(-kt * 20) + 42
            kick = np.exp(-kt * 16) * np.sin(2 * np.pi * np.cumsum(kf) / SR)
            bgm[start : start + kn] += kick * 0.26
    pad = 0.055 * (np.sin(2 * np.pi * 110 * tt) + np.sin(2 * np.pi * 164.81 * tt))
    bgm += pad
    fi = min(int(0.4 * SR), total_len)
    fo = min(int(1.2 * SR), total_len)
    bgm[:fi] *= np.linspace(0, 1, fi)
    bgm[-fo:] *= np.linspace(1, 0, fo)
    _write_wav(out_dir / "music.wav", bgm)


def _fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        cs -= 100
        s += 1
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass(words: list[dict]) -> str:
    """Build 3-word karaoke ASS subtitle file synced to Whisper word timings."""
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial Black,76,&H00FFFFFF,&H001BB7FF,&H00090D16,&H90000000,-1,0,0,0,100,100,1,0,1,7,4,2,70,70,290,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    chunk_size = 3
    for i in range(0, len(words), chunk_size):
        chunk = words[i : i + chunk_size]
        for j, active in enumerate(chunk):
            st = active["s"]
            en = active["e"]
            if j + 1 < len(chunk):
                en = max(en, chunk[j + 1]["s"])
            elif i + chunk_size < len(words):
                en = min(max(en, st + 0.12), words[i + chunk_size]["s"])
            parts = []
            for k, w in enumerate(chunk):
                txt = w["w"].strip()
                if k == j:
                    parts.append(r"{\c&H001BB7FF&\fscx108\fscy108}" + txt + r"{\c&H00FFFFFF&\fscx100\fscy100}")
                else:
                    parts.append(txt)
            lines.append(f"Dialogue: 0,{_fmt_ass_time(st)},{_fmt_ass_time(en)},Cap,,0,0,0,,{' '.join(parts)}")
    return header + "\n".join(lines) + "\n"


async def _tts_save(text: str, voice: str, rate: str, mp3_path: Path) -> None:
    comm = edge_tts.Communicate(text, voice, rate=rate)
    await comm.save(str(mp3_path))


def build_audio(
    proj_dir: Path,
    script_text: str,
    voice: str = "en-US-AndrewNeural",
    rate: str = "+7%",
    seed: int = 19,
) -> dict:
    """Generate narration.mp3 via Edge TTS, words.json via Whisper, captions.ass, BGM & SFX."""
    proj_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = proj_dir / "narration.mp3"
    words_path = proj_dir / "words.json"
    ass_path = proj_dir / "captions.ass"

    asyncio.run(_tts_save(script_text, voice, rate, mp3_path))
    model = WhisperModel("base.en", device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(mp3_path), word_timestamps=True)
    words = []
    for seg in segments:
        for w in seg.words or []:
            tok = (w.word or "").strip()
            if tok:
                words.append({"w": tok, "s": round(float(w.start), 3), "e": round(float(w.end), 3)})
    dur = float(info.duration)
    payload = {"duration": round(dur, 3), "words": words}
    words_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    ass_path.write_text(build_ass(words), encoding="utf-8")
    make_sfx_and_bgm(proj_dir, dur, seed=seed)
    print(f"Hyperframes audio ready: {dur:.2f}s, {len(words)} words ({voice})", flush=True)
    return payload


def find_word_time(words: list[dict], phrase: str, min_t: float = 0.0, fallback: float = 0.0) -> float:
    """Return start timestamp of the first matching word/phrase at or after min_t."""
    tokens = [re.sub(r"[^a-z0-9]", "", t.lower()) for t in (phrase or "").split() if t.strip()]
    if not tokens or not words:
        return fallback
    norm = [re.sub(r"[^a-z0-9]", "", w["w"].lower()) for w in words]
    for i in range(len(words)):
        if words[i]["s"] + 0.05 < min_t:
            continue
        if norm[i] == tokens[0]:
            ok = True
            for k in range(1, len(tokens)):
                if i + k >= len(norm) or norm[i + k] != tokens[k]:
                    ok = False
                    break
            if ok:
                return float(words[i]["s"])
    return fallback


def _fmt_headline(headline: str, highlight: str, color: str) -> str:
    esc_h = html.escape(headline or "")
    esc_hi = html.escape(highlight or "")
    if esc_hi and esc_hi.lower() in esc_h.lower():
        idx = esc_h.lower().index(esc_hi.lower())
        pre = esc_h[:idx]
        mid = esc_h[idx : idx + len(esc_hi)]
        post = esc_h[idx + len(esc_hi) :]
        return f'{pre}<span style="color:{color};">{mid}</span>{post}'
    return esc_h


def _render_scene_html(scene: dict, idx: int, dur: float, cue_local: float) -> str:
    """Render one GSAP-animated Hyperframes composition template with zero tween overlaps."""
    sid = f"s{idx + 1}"
    tpl = scene.get("template", "hook_ring")
    asset = html.escape(scene.get("asset", "hook.jpg"))
    pill = html.escape(scene.get("pill", "SCIENCE PHYSICS"))
    color = scene.get("accent_color", "#f5b71b")
    h1_html = _fmt_headline(scene.get("headline", ""), scene.get("highlight", ""), color)
    callout = html.escape(scene.get("callout", ""))
    sub1_k = html.escape(scene.get("left_label", "LIGHT"))
    sub1_v = html.escape(scene.get("left_value", "PASSES"))
    sub2_k = html.escape(scene.get("right_label", "WAVES"))
    sub2_v = html.escape(scene.get("right_value", "BLOCKED"))
    cx = int(scene.get("focus_x", 540))
    cy = int(scene.get("focus_y", 1040))
    cue_t = max(0.6, min(dur - 1.2, cue_local))
    dur_s = f"{dur:.2f}"

    common_css = (
        "#root { position: absolute; inset: 0; font-family: 'Segoe UI', Arial, sans-serif; "
        "color: #f8fafc; overflow: hidden; background: #070b14; }\n"
        f".bg-img {{ position: absolute; inset: 0; width: 1080px; height: 1920px; object-fit: cover; "
        f"transform-origin: {int(cx * 100 / 1080)}% {int(cy * 100 / 1920)}%; }}\n"
        ".vig { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(7,11,20,0.90) 0%, "
        "rgba(7,11,20,0.10) 30%, rgba(7,11,20,0.10) 72%, rgba(7,11,20,0.90) 100%); }\n"
        ".top { position: absolute; top: 158px; left: 66px; right: 66px; text-align: center; "
        "display: flex; flex-direction: column; align-items: center; }\n"
        f".badge {{ padding: 12px 30px; border-radius: 999px; background: rgba(15,23,42,0.75); "
        f"border: 2px solid {color}; color: {color}; font-size: 28px; font-weight: 900; letter-spacing: 3px; }}\n"
        ".h1 { margin-top: 22px; font-size: 74px; font-weight: 900; line-height: 1.04; "
        "text-shadow: 0 10px 30px rgba(0,0,0,0.85); }\n"
        ".overlay { position: absolute; inset: 0; width: 1080px; height: 1920px; pointer-events: none; }\n"
    )

    extra_css = ""
    extra_dom = ""
    extra_js = ""

    if tpl == "hook_ring":
        extra_css = (
            f".callout {{ position: absolute; left: {max(80, min(620, cx - 170))}px; top: {min(1340, cy + 165)}px; "
            f"padding: 14px 28px; border-radius: 14px; background: #ef4444; color: #fff; font-size: 30px; "
            "font-weight: 900; letter-spacing: 1px; box-shadow: 0 14px 34px rgba(239,68,68,0.5); opacity: 0; }\n"
        )
        extra_dom = (
            '<svg class="overlay" viewBox="0 0 1080 1920">'
            f'<circle id="{sid}-ring" cx="{cx}" cy="{cy}" r="58" fill="none" stroke="#ef4444" stroke-width="10"/>'
            f'<circle id="{sid}-pulse" cx="{cx}" cy="{cy}" r="84" fill="none" stroke="#ef4444" stroke-width="5" opacity="0"/>'
            f'<line id="{sid}-line" x1="{cx}" y1="{min(1340, cy + 165)}" x2="{cx}" y2="{cy + 64}" stroke="#ffffff" stroke-width="7" stroke-linecap="round"/>'
            "</svg>"
            f'<div id="{sid}-call" class="callout">{callout or "LOOK RIGHT HERE"}</div>'
        )
        extra_js = (
            f".fromTo('#{sid}-img', {{ scale: 1.0, y: 0 }}, {{ scale: 1.18, y: -18, duration: {dur_s}, ease: 'power1.inOut' }}, 0)\n"
            f".fromTo('#{sid}-ring', {{ scale: 0.5, opacity: 0, transformOrigin: '{cx}px {cy}px' }}, {{ scale: 1, opacity: 1, duration: 0.45, ease: 'back.out(1.8)' }}, {cue_t:.2f})\n"
            f".fromTo('#{sid}-pulse', {{ scale: 0.8, opacity: 0.9, transformOrigin: '{cx}px {cy}px' }}, {{ scale: 1.75, opacity: 0, duration: 0.95, repeat: 4, ease: 'power2.out' }}, {cue_t + 0.2:.2f})\n"
            f".fromTo('#{sid}-line', {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, {cue_t + 0.35:.2f})\n"
            f".fromTo('#{sid}-call', {{ scale: 0.6, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.45, ease: 'back.out(1.7)' }}, {cue_t + 0.4:.2f})"
        )
    elif tpl == "myth_split":
        extra_css = (
            ".danger { position: absolute; inset: 0; background: radial-gradient(circle at 55% 56%, rgba(239,68,68,0.42) 0%, rgba(7,11,20,0.58) 72%); opacity: 0; }\n"
            ".warn { position: absolute; top: 430px; left: 50%; transform: translateX(-50%); padding: 16px 36px; border-radius: 16px; "
            "background: #ef4444; color: #fff; font-size: 40px; font-weight: 900; white-space: nowrap; opacity: 0; }\n"
            ".cards { position: absolute; top: 1230px; left: 60px; right: 60px; display: flex; justify-content: space-between; gap: 22px; opacity: 0; }\n"
            ".card { flex: 1; padding: 20px 18px; border-radius: 18px; text-align: center; background: rgba(15,23,42,0.92); border: 2.5px solid #38bdf8; }\n"
            f".card.r {{ border-color: {color}; }}\n"
            ".ck { font-size: 22px; font-weight: 800; color: #94a3b8; }\n"
            ".cv { margin-top: 6px; font-size: 32px; font-weight: 900; color: #38bdf8; }\n"
            f".card.r .cv {{ color: {color}; }}\n"
        )
        extra_dom = (
            f'<div id="{sid}-danger" class="danger"></div>'
            f'<div id="{sid}-warn" class="warn">{callout or "HIDDEN DANGER!"}</div>'
            f'<div id="{sid}-cards" class="cards"><div class="card"><div class="ck">{sub1_k}</div><div class="cv">{sub1_v}</div></div>'
            f'<div class="card r"><div class="ck">{sub2_k}</div><div class="cv">{sub2_v}</div></div></div>'
        )
        card_t = min(dur - 0.8, cue_t + 1.8)
        extra_js = (
            f".fromTo('#{sid}-img', {{ scale: 1.18, x: 18 }}, {{ scale: 1.36, x: -24, duration: {dur_s}, ease: 'power1.inOut' }}, 0)\n"
            f".to('#{sid}-danger', {{ opacity: 1, duration: 0.5 }}, {max(0.4, cue_t - 0.3):.2f})\n"
            f".fromTo('#{sid}-warn', {{ scale: 0.55, opacity: 0, rotation: -3 }}, {{ scale: 1, opacity: 1, rotation: -1.5, duration: 0.4, ease: 'back.out(1.8)' }}, {cue_t:.2f})\n"
            f".fromTo('#{sid}-cards', {{ y: 36, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.45, ease: 'power3.out' }}, {card_t:.2f})"
        )
    elif tpl == "cutaway_flow":
        extra_css = (
            ".row { position: absolute; top: 1275px; left: 68px; right: 68px; display: flex; justify-content: space-between; gap: 20px; opacity: 0; }\n"
            f".pill2 {{ flex: 1; padding: 16px 20px; border-radius: 16px; text-align: center; background: rgba(15,23,42,0.92); "
            f"border: 2.5px solid {color}; color: #fff; font-size: 28px; font-weight: 900; }}\n"
        )
        extra_dom = (
            '<svg class="overlay" viewBox="0 0 1080 1920">'
            f'<g id="{sid}-flow" opacity="0">'
            f'<circle cx="140" cy="840" r="10" fill="{color}"/><circle cx="140" cy="960" r="12" fill="#fff"/><circle cx="140" cy="1080" r="10" fill="{color}"/>'
            f'<line x1="65" y1="840" x2="140" y2="840" stroke="{color}" stroke-width="5" stroke-linecap="round"/>'
            '<line x1="55" y1="960" x2="140" y2="960" stroke="#fff" stroke-width="6" stroke-linecap="round"/>'
            f'<line x1="65" y1="1080" x2="140" y2="1080" stroke="{color}" stroke-width="5" stroke-linecap="round"/>'
            "</g></svg>"
            f'<div id="{sid}-row" class="row"><div class="pill2">{sub1_k}: {sub1_v}</div><div class="pill2">{sub2_k}: {sub2_v}</div></div>'
        )
        extra_js = (
            f".fromTo('#{sid}-img', {{ scale: 1.0, x: 0 }}, {{ scale: 1.18, x: -24, duration: {dur_s}, ease: 'power1.inOut' }}, 0)\n"
            f".to('#{sid}-flow', {{ opacity: 1, duration: 0.25 }}, {cue_t:.2f})\n"
            f".fromTo('#{sid}-flow', {{ x: 0 }}, {{ x: 860, duration: 1.35, repeat: 4, ease: 'none' }}, {cue_t + 0.05:.2f})\n"
            f".fromTo('#{sid}-row', {{ y: 30, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.45, ease: 'back.out(1.6)' }}, {cue_t + 0.25:.2f})"
        )
    elif tpl == "scale_ruler":
        extra_css = (
            f".wp {{ position: absolute; left: 64px; top: 470px; padding: 14px 26px; border-radius: 14px; "
            f"background: {color}; color: #070b14; font-size: 30px; font-weight: 900; opacity: 0; }}\n"
            ".ratio { position: absolute; right: 64px; top: 1270px; padding: 16px 28px; border-radius: 16px; "
            "background: #f59e0b; color: #070b14; font-size: 34px; font-weight: 900; opacity: 0; }\n"
        )
        extra_dom = (
            '<svg class="overlay" viewBox="0 0 1080 1920">'
            f'<g id="{sid}-ruler" opacity="0"><line x1="65" y1="600" x2="365" y2="600" stroke="#fde68a" stroke-width="6"/>'
            '<line x1="65" y1="575" x2="65" y2="625" stroke="#fde68a" stroke-width="6"/>'
            '<line x1="365" y1="575" x2="365" y2="625" stroke="#fde68a" stroke-width="6"/></g></svg>'
            f'<div id="{sid}-wp" class="wp">{sub1_k}: {sub1_v}</div>'
            f'<div id="{sid}-ratio" class="ratio">{callout or sub2_v}</div>'
        )
        extra_js = (
            f".fromTo('#{sid}-img', {{ scale: 1.0, x: 0 }}, {{ scale: 1.18, x: 24, duration: {dur_s}, ease: 'power1.inOut' }}, 0)\n"
            f".fromTo('#{sid}-ruler', {{ scaleX: 0.3, opacity: 0, transformOrigin: '65px 600px' }}, {{ scaleX: 1, opacity: 1, duration: 0.45, ease: 'power2.out' }}, {cue_t:.2f})\n"
            f".fromTo('#{sid}-wp', {{ x: -40, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.45, ease: 'back.out(1.6)' }}, {cue_t + 0.15:.2f})\n"
            f".fromTo('#{sid}-ratio', {{ scale: 0.55, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.45, ease: 'back.out(1.8)' }}, {min(dur - 0.8, cue_t + 2.0):.2f})"
        )
    elif tpl == "impact_bounce":
        extra_css = (
            ".flash { position: absolute; inset: 0; background: radial-gradient(circle at 46% 52%, rgba(239,68,68,0.42) 0%, transparent 64%); opacity: 0; }\n"
            ".stamp { position: absolute; top: 430px; left: 50%; transform: translateX(-50%); padding: 16px 38px; border-radius: 16px; "
            "background: #ef4444; color: #fff; font-size: 40px; font-weight: 900; white-space: nowrap; opacity: 0; }\n"
        )
        extra_dom = (
            f'<div id="{sid}-flash" class="flash"></div>'
            '<svg class="overlay" viewBox="0 0 1080 1920">'
            f'<line id="{sid}-wall" x1="480" y1="450" x2="480" y2="1440" stroke="#f87171" stroke-width="8" stroke-dasharray="18 14" opacity="0"/>'
            f'<g id="{sid}-bounce" opacity="0"><path d="M 455 960 L 140 960 M 190 925 L 135 960 L 190 995" fill="none" stroke="#facc15" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/></g>'
            "</svg>"
            f'<div id="{sid}-stamp" class="stamp">{callout or "100% REFLECTED!"}</div>'
        )
        shake_t = min(dur - 0.9, cue_t)
        extra_js = (
            f".fromTo('#{sid}-img', {{ scale: 1.16, x: 10 }}, {{ scale: 1.30, x: -18, duration: {max(0.5, shake_t - 0.05):.2f}, ease: 'power1.inOut' }}, 0)\n"
            f".to('#{sid}-wall', {{ opacity: 0.9, duration: 0.4 }}, {max(0.3, shake_t - 1.2):.2f})\n"
            f".to('#{sid}-flash', {{ opacity: 1, duration: 0.25 }}, {shake_t:.2f})\n"
            f".fromTo('#{sid}-stamp', {{ scale: 0.5, opacity: 0, rotation: -4 }}, {{ scale: 1, opacity: 1, rotation: -2, duration: 0.4, ease: 'back.out(1.9)' }}, {shake_t + 0.05:.2f})\n"
            f".to('#{sid}-img', {{ x: -34, duration: 0.05, repeat: 6, yoyo: true }}, {shake_t + 0.1:.2f})\n"
            f".fromTo('#{sid}-bounce', {{ x: 40, opacity: 0 }}, {{ x: -30, opacity: 1, duration: 0.65, repeat: 3, ease: 'power2.out' }}, {shake_t + 0.45:.2f})"
        )
    else:  # payoff_cards
        extra_css = (
            ".summary { position: absolute; top: 1180px; left: 68px; right: 68px; display: flex; flex-direction: column; gap: 16px; opacity: 0; }\n"
            f".row {{ display: flex; justify-content: space-between; align-items: center; padding: 18px 26px; border-radius: 16px; "
            f"background: rgba(15,23,42,0.92); border: 2.5px solid {color}; font-size: 28px; font-weight: 900; }}\n"
            ".row.b { border-color: #f59e0b; }\n"
            f".ok {{ color: {color}; }} .blk {{ color: #fbbf24; }}\n"
        )
        extra_dom = (
            f'<div id="{sid}-sum" class="summary">'
            f'<div class="row"><span>{sub1_k}</span><span class="ok">{sub1_v}</span></div>'
            f'<div class="row b"><span>{sub2_k}</span><span class="blk">{sub2_v}</span></div>'
            "</div>"
        )
        extra_js = (
            f".fromTo('#{sid}-img', {{ scale: 1.14, y: 12 }}, {{ scale: 1.02, y: -12, duration: {dur_s}, ease: 'power1.inOut' }}, 0)\n"
            f".fromTo('#{sid}-sum', {{ y: 34, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.5, ease: 'back.out(1.5)' }}, {min(1.4, cue_t):.2f})"
        )

    return f"""<template>
  <style>
    {common_css}
    {extra_css}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
    <img id="{sid}-img" class="bg-img" src="../assets/{asset}" alt="{pill}" />
    <div class="vig"></div>
    {extra_dom}
    <div class="top">
      <div id="{sid}-badge" class="badge">{pill}</div>
      <h1 id="{sid}-h1" class="h1">{h1_html}</h1>
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo('#{sid}-badge', {{ y: -20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.4 }}, 0)
      .fromTo('#{sid}-h1', {{ y: 26, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.5 }}, 0.08)
      {extra_js};
    window.__timelines = window.__timelines || {{}};
    window.__timelines['{sid}'] = tl;
  </script>
</template>
"""


def write_and_render_hyperframes(proj_dir: Path, scenes: list[dict], words_payload: dict) -> Path:
    """Align scene spans to Whisper words, write hf-project, lint, and render hf_raw.mp4."""
    hf_dir = proj_dir / "hf-project"
    comp_dir = hf_dir / "compositions"
    assets_dir = hf_dir / "assets"
    comp_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    words = words_payload["words"]
    audio_dur = float(words_payload["duration"])
    total_dur = round(audio_dur + 0.35, 2)

    # Resolve scene start times monotonically from spoken anchor words
    starts = [0.0]
    for i in range(1, len(scenes)):
        prev_st = starts[-1]
        est = round(i * (audio_dur / len(scenes)), 2)
        st = find_word_time(words, scenes[i].get("start_word", ""), min_t=prev_st + 3.2, fallback=est)
        st = max(prev_st + 3.5, min(audio_dur - (len(scenes) - i) * 3.0, st - 0.18))
        starts.append(round(st, 2))

    (hf_dir / "hyperframes.json").write_text(
        json.dumps(
            {
                "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
                "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
                "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
                "media": {"autoProxy": True},
                "authoringSkill": "hyperframes",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (hf_dir / "package.json").write_text(
        json.dumps(
            {
                "name": proj_dir.name,
                "private": True,
                "type": "module",
                "scripts": {"check": f"npx --yes {HYPERFRAMES_PKG} check", "render": f"npx --yes {HYPERFRAMES_PKG} render"},
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    clip_divs = []
    sfx_cues = []
    for i, sc in enumerate(scenes):
        st = starts[i]
        en = total_dur if i + 1 >= len(starts) else starts[i + 1]
        dur = round(max(3.2, en - st), 2)
        cue_abs = find_word_time(words, sc.get("cue_word", ""), min_t=st + 0.5, fallback=st + dur * 0.35)
        cue_local = round(max(0.6, min(dur - 0.9, cue_abs - st)), 2)

        comp_file = comp_dir / f"s{i + 1}.html"
        comp_file.write_text(_render_scene_html(sc, i, dur, cue_local), encoding="utf-8")
        clip_divs.append(
            f'      <div id="s{i + 1}" class="clip" data-composition-id="s{i + 1}" '
            f'data-composition-src="compositions/s{i + 1}.html" data-start="{st:.2f}" '
            f'data-duration="{dur:.2f}" data-track-index="0" data-track-kind="graphics" '
            f'data-width="1080" data-height="1920"></div>'
        )
        if i > 0:
            sfx_cues.append(("whoosh.wav", st, 0.45))
        tpl = sc.get("template", "")
        sfx_name = "ding.wav" if tpl == "payoff_cards" else ("impact.wav" if tpl == "impact_bounce" else ("boom.wav" if tpl == "myth_split" else "pop.wav"))
        sfx_cues.append((sfx_name, st + cue_local, 0.62))

    index_html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #070b14; }}
      #root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total_dur:.2f}" data-width="1080" data-height="1920">
{chr(10).join(clip_divs)}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
    (hf_dir / "index.html").write_text(index_html, encoding="utf-8")
    (proj_dir / "sfx_cues.json").write_text(json.dumps(sfx_cues, indent=2), encoding="utf-8")

    subprocess.run(["npx", "--yes", HYPERFRAMES_PKG, "lint", "--strict"], cwd=str(hf_dir), check=True)
    raw_mp4 = proj_dir / "hf_raw.mp4"
    subprocess.run(["npx", "--yes", HYPERFRAMES_PKG, "render", "--output", str(raw_mp4)], cwd=str(hf_dir), check=True)
    return raw_mp4


def mux_final_video(proj_dir: Path, slug: str, sfx_cues: list | None = None) -> Path:
    """Mux hf_raw.mp4 with narration, BGM, beat-synced SFX, Whisper ASS captions & -14.1 LUFS loudnorm."""
    raw_mp4 = proj_dir / "hf_raw.mp4"
    narr_mp3 = proj_dir / "narration.mp3"
    bgm_wav = proj_dir / "music.wav"
    ass_path = proj_dir / "captions.ass"
    renders_dir = proj_dir / "renders"
    review_dir = proj_dir / "review"
    renders_dir.mkdir(parents=True, exist_ok=True)
    review_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = renders_dir / f"{slug.replace('-', '_')}.mp4"

    if sfx_cues is None:
        cues_file = proj_dir / "sfx_cues.json"
        sfx_cues = json.loads(cues_file.read_text(encoding="utf-8")) if cues_file.exists() else []

    cmd = ["ffmpeg", "-y", "-i", str(raw_mp4), "-i", str(narr_mp3), "-i", str(bgm_wav)]
    for sfx_name, _, _ in sfx_cues:
        cmd += ["-i", str(proj_dir / "sfx" / sfx_name)]

    filter_parts = [
        "[1:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=mono[narr]",
        "[2:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=mono,volume=0.22[bgm]",
    ]
    mix_labels = ["[narr]", "[bgm]"]
    for idx, (_, sec, vol) in enumerate(sfx_cues):
        inp_idx = 3 + idx
        ms = int(round(float(sec) * 1000))
        lbl = f"s{idx}"
        filter_parts.append(
            f"[{inp_idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=mono,adelay={ms},volume={vol}[{lbl}]"
        )
        mix_labels.append(f"[{lbl}]")

    n_inputs = len(mix_labels)
    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={n_inputs}:duration=first:dropout_transition=2:normalize=0,"
        "loudnorm=I=-14.1:TP=-1.0:LRA=11[aout]"
    )
    filter_parts.append(f"[0:v]ass='{ass_path.name}'[vout]")

    cmd += [
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "[vout]",
        "-map",
        "[aout]",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-r",
        "30",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "44100",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, cwd=str(proj_dir), check=True)

    # Build compact 4-up review sheet for artifact inspection
    sheet_jpg = review_dir / "all.jpg"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(out_mp4),
            "-vf",
            "fps=1/10,scale=540:960,tile=4x1",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(sheet_jpg),
        ],
        cwd=str(proj_dir),
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_mp4
