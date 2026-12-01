#!/usr/bin/env python3
"""
generate_survival_audio.py — Companion Windows Script for Option C Survival Audio Pack
Reads the 24 Hindi + 24 Bangla survival phrases from partC4-audio-studio.html,
generates compact MP3 clips via edge-tts (with gTTS fallback), and writes survival_audio_pack.json.

Install once on Windows:
    pip install edge-tts
    # optional fallback: pip install gTTS
Run:
    python generate_survival_audio.py
    python compile_option_c.py
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import re
import sys
from pathlib import Path

PART_C4 = Path("partC4-audio-studio.html")
OUT_JSON = Path("survival_audio_pack.json")

VOICES = {
    "hi": "hi-IN-SwaraNeural",
    "bn": "bn-IN-TanishaaNeural",
}


def extract_survival_phrases(c4_path: Path) -> list[tuple[str, str]]:
    text = c4_path.read_text(encoding="utf-8")
    m = re.search(r"var SURVIVAL_PAIRS\s*=\s*\[([\s\S]*?)\];", text)
    if not m:
        raise RuntimeError("SURVIVAL_PAIRS not found in partC4-audio-studio.html")
    rows = re.findall(
        r"\[\s*'([^']+)'\s*,\s*'([^']+)'\s*,\s*'([^']+)'",
        m.group(1),
    )
    phrases: list[tuple[str, str]] = []
    for _slug, hi_text, bn_text in rows:
        phrases.append(("hi", hi_text))
        phrases.append(("bn", bn_text))
    if len(phrases) != 48:
        raise RuntimeError(f"Expected 48 phrases, parsed {len(phrases)}")
    return phrases


async def synth_edge_tts(text: str, lang: str) -> bytes:
    import edge_tts  # type: ignore

    comm = edge_tts.Communicate(text=text, voice=VOICES[lang], rate="-8%")
    chunks = []
    async for chunk in comm.stream():
        if chunk.get("type") == "audio":
            chunks.append(chunk["data"])
    return b"".join(chunks)


def synth_gtts(text: str, lang: str) -> bytes:
    from gtts import gTTS  # type: ignore

    buf = io.BytesIO()
    gTTS(text=text, lang=lang, slow=False).write_to_fp(buf)
    return buf.getvalue()


async def build_pack(phrases: list[tuple[str, str]]) -> dict[str, str]:
    use_edge = False
    try:
        import edge_tts  # noqa: F401
        use_edge = True
        print("[INFO] Using edge-tts (SwaraNeural / TanishaaNeural)")
    except ImportError:
        try:
            import gtts  # noqa: F401
            print("[INFO] edge-tts not installed; using gTTS fallback")
        except ImportError:
            sys.exit("ERROR: Install either 'edge-tts' (recommended) or 'gTTS':  pip install edge-tts")

    pack: dict[str, str] = {}
    total_raw = 0
    for idx, (lang, phrase) in enumerate(phrases, 1):
        key = f"{lang}|{phrase}"
        mp3_bytes = await synth_edge_tts(phrase, lang) if use_edge else synth_gtts(phrase, lang)
        total_raw += len(mp3_bytes)
        b64 = base64.b64encode(mp3_bytes).decode("ascii")
        pack[key] = f"data:audio/mpeg;base64,{b64}"
        print(f"  [{idx:02d}/48] {key} ({len(mp3_bytes)/1024:.1f} KB)")

    print(f"[INFO] Total raw MP3 size: {total_raw/1024:.1f} KB (base64 JSON ~{total_raw*1.34/1024:.1f} KB)")
    return pack


def main() -> None:
    if not PART_C4.exists():
        sys.exit(f"ERROR: Missing {PART_C4}")
    phrases = extract_survival_phrases(PART_C4)
    pack = asyncio.run(build_pack(phrases))
    OUT_JSON.write_text(json.dumps(pack, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[DONE] Saved {OUT_JSON.name} ({OUT_JSON.stat().st_size/1024:.1f} KB). Now run: python compile_option_c.py")


if __name__ == "__main__":
    main()