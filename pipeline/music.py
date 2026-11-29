"""Original, royalty-free music bed synthesized with numpy — no samples, no licensing issues.

Styles:
  drone    plucked-string drone cycle (5th-root-root-low root) with rich partials + low pad (moody / historical / meditative)
  ambient  slow detuned pad chords (tech / explainer / calm)
  none     SFX only
  (set music.style "off" to skip synthesis entirely; the renderer then plays no music track)
The bed is ducked ~8 dB under the voice (music.duck: false disables) with a smooth attack/release.
Every style gets: impact boom at frame 0, whoosh + soft boom at each scene change,
big boom + bell on scenes with `impactWord`, and a closing bell on the CTA.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf
from words import find_phrase_start

SR = 44100


def duck_envelope(tl: dict, n: int, depth_db: float = 8.0, attack: float = 0.08, release: float = 0.4) -> np.ndarray:
    """Per-sample bed gain: ~`depth_db` lower while words are spoken, smooth attack/release (computed at 200 Hz)."""
    rate = 200
    m = int(n / SR * rate) + 2
    want = np.zeros(m)
    for sc in tl["scenes"]:
        for w in sc["words"]:
            a, b = int((sc["start"] + w["s"]) * rate), int((sc["start"] + w["e"] + 0.12) * rate) + 1
            want[max(0, a):min(m, b)] = 1.0
    env, cur = np.empty(m), 0.0
    ka, kr = 1 - np.exp(-1 / (attack * rate)), 1 - np.exp(-1 / (release * rate))
    for i in range(m):
        cur += (want[i] - cur) * (ka if want[i] > cur else kr)
        env[i] = cur
    gain = 1 - (1 - 10 ** (-depth_db / 20)) * env
    return np.interp(np.arange(n) / SR, np.arange(m) / rate, gain).astype(np.float32)


def build(story: dict, tl: dict, out: Path) -> None:
    cfg = story.get("music", {})
    style, root = cfg.get("style", "ambient"), float(cfg.get("rootHz", 130.81))
    total = float(tl["total"])
    n = int(total * SR)
    mix = np.zeros((n, 2), np.float32)   # SFX (never ducked)
    bed = np.zeros((n, 2), np.float32)   # tonal bed (ducked under the voice)
    rng = np.random.default_rng(7)

    def add(sig: np.ndarray, at: float, pan: float = 0.0, g: float = 1.0, bus: np.ndarray = mix) -> None:
        i = int(max(0.0, at) * SR)
        k = min(len(sig), n - i)
        if k > 0:
            bus[i:i + k, 0] += sig[:k] * g * (1 - pan)
            bus[i:i + k, 1] += sig[:k] * g * (1 + pan)

    def tvec(d: float) -> np.ndarray:
        return np.arange(int(d * SR)) / SR

    def pluck(f: float, d: float = 3.2) -> np.ndarray:
        t = tvec(d)
        s = sum((1 / h ** 0.9) * np.sin(2 * np.pi * f * h * t * (1 + 0.0007 * np.sin(2 * np.pi * 0.3 * t * h)))
                * np.exp(-t * (0.6 + 0.12 * h)) for h in range(1, 18))
        return s * np.minimum(1, t / 0.01) * 0.06

    def boom(d: float = 2.5) -> np.ndarray:
        t = tvec(d)
        f = 55 * np.exp(-t * 2.5) + 32
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2) * 0.55 + rng.normal(0, 1, len(t)) * np.exp(-t * 18) * 0.08

    def whoosh(d: float = 0.9) -> np.ndarray:
        w = np.convolve(rng.normal(0, 1, int(d * SR)), np.ones(24) / 24, "same")
        return w * np.sin(np.linspace(0, np.pi, len(w))) ** 2 * 0.5

    def bell(f: float, d: float = 4.0) -> np.ndarray:
        t = tvec(d)
        return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * dc)
                   for a, r, dc in [(1, 1, .9), (.5, 2.76, 1.6), (.3, 5.4, 2.6), (.2, 1.5, 1.2)]) * 0.07

    t_all = np.arange(n) / SR
    if style == "drone":
        cyc, pans, x, k = [root * 0.75, root, root, root * 0.5], [-.3, .1, .3, -.1], 0.2, 0
        while x < total:
            add(pluck(cyc[k % 4]), x, pan=pans[k % 4], bus=bed)
            x += 0.62
            k += 1
        pad = sum(np.sin(2 * np.pi * root / 2 * m * t_all + rng.random() * 6) / m for m in (1, 2, 3, 1.5))
        pad *= 0.035 * (0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t_all))
        bed += pad[:, None]
    elif style == "ambient":
        chords = [(1, 1.25, 1.5), (0.84, 1.0, 1.26), (0.89, 1.12, 1.33), (0.75, 0.94, 1.12)]
        seg = 4.0
        for ci, x in enumerate(np.arange(0, total, seg)):
            t = tvec(seg + 1.5)
            env = np.minimum(1, t / 1.2) * np.minimum(1, (seg + 1.5 - t) / 1.5)
            s = sum(np.sin(2 * np.pi * root * r * det * t) for r in chords[ci % 4] for det in (0.997, 1.003)) * env * 0.03
            add(s, x, bus=bed)

    add(boom(), 0.0, g=1.2)
    add(bell(root * 4), 0.05, g=0.8)
    for sc in tl["scenes"][1:]:
        add(whoosh(), sc["start"] - 0.45, g=0.55)
        add(boom(1.8), sc["start"], g=0.6)
    by_key = {sc["key"]: sc for sc in tl["scenes"]}
    for s in story["scenes"]:
        word = s.get("impactWord")
        if not word:
            continue
        sc = by_key.get(s["key"])
        if sc is None:
            raise ValueError(f"scene '{s['key']}' is not in the timeline; rerun `voice`")
        hit = find_phrase_start(sc["words"], word)
        if hit is None:
            print(f"WARNING: scene '{s['key']}': impactWord {word!r} does not match any spoken word; no impact hit")
        else:
            add(boom(3.5), sc["start"] + hit, g=1.0)
            add(bell(root * 6, 5), sc["start"] + hit, g=0.7)
    last = tl["scenes"][-1]
    add(bell(root * 4, 5), last["start"] + last["len"] - 2.2, g=0.8)

    if cfg.get("duck", True):
        bed *= duck_envelope(tl, n)[:, None]
    mix += bed
    mix *= np.minimum(1, (total - t_all) / 1.2)[:, None]
    peak = np.abs(mix).max()
    if peak > 0:
        mix *= 0.8 / peak
    sf.write(str(out), mix, SR)
