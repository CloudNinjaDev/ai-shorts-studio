"""Text-to-speech backends. `synth()` writes the audio file and returns (audio filename, word timings).

Set AI_SHORTS_FAKE_TTS=1 to write silent WAVs with synthetic word timings (no network; used by CI).
Word timings are `[{w, s, e}]` in seconds. To add an engine, branch in `synth()`.
"""
from __future__ import annotations

import asyncio
import os
import wave
from pathlib import Path
from typing import Mapping

ATTEMPTS = 3


def fake_enabled() -> bool:
    return os.environ.get("AI_SHORTS_FAKE_TTS", "") not in ("", "0", "false")


def _fake(text: str, out_base: Path) -> tuple[str, list[dict]]:
    words, t = [], 0.0
    for w in text.split() or ["..."]:
        words.append({"w": w, "s": round(t, 3), "e": round(t + 0.32, 3)})
        t += 0.38
    dur = words[-1]["e"] + 0.2
    out = out_base.with_suffix(".wav")
    with wave.open(str(out), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(24000)
        f.writeframes(b"\x00\x00" * int(dur * 24000))
    return out.name, words


async def _edge(text: str, voice: Mapping, out: Path) -> list[dict]:
    import edge_tts  # imported lazily so other steps work without it

    c = edge_tts.Communicate(text, voice["name"], rate=voice.get("rate", "+0%"),
                             pitch=voice.get("pitch", "+0Hz"), boundary="WordBoundary")
    audio, words = bytearray(), []
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append({"w": ch["text"], "s": round(ch["offset"] / 1e7, 3),
                          "e": round((ch["offset"] + ch["duration"]) / 1e7, 3)})
    if not audio or not words:
        raise RuntimeError(f"TTS returned no audio/word timings for: {text[:40]}...")
    out.write_bytes(audio)
    return words


async def synth(text: str, voice: Mapping, out_base: Path) -> tuple[str, list[dict]]:
    """Returns (audio file name relative to the vo/ dir, words). Retries edge-tts with backoff."""
    if fake_enabled():
        return _fake(text, out_base)
    out = out_base.with_suffix(".mp3")
    last: Exception | None = None
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return out.name, await _edge(text, voice, out)
        except Exception as e:  # network errors, service hiccups, empty responses
            last = e
            if attempt < ATTEMPTS:
                delay = 2 ** (attempt - 1)
                print(f"  tts attempt {attempt}/{ATTEMPTS} failed ({type(e).__name__}: {e}); retrying in {delay}s")
                await asyncio.sleep(delay)
    raise RuntimeError(f"edge-tts failed after {ATTEMPTS} attempts: {last}") from last
