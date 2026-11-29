"""Word matching for word-synced fields (atWord, subtitleAtWord, impactWord, list.items).

Keep identical to video/src/words.ts: same punctuation set, same case folding, same algorithm.
"""
from __future__ import annotations

import re
from typing import Mapping, Sequence

_PUNCT = re.compile("[!?.,।॥…—–:;\"'“”‘’]")


def norm_word(s: str) -> str:
    return _PUNCT.sub("", s).strip().lower()


def _tokens(phrase: str) -> list[str]:
    return [t for t in (norm_word(p) for p in phrase.split()) if t]


def find_phrase_index(words: Sequence[Mapping], phrase: str) -> int:
    """Index of the first word where `phrase` starts, or -1.

    Matches a consecutive run of words whose normalized concatenation equals the normalized
    phrase (spaces ignored, so it also works for ja/zh/th where TTS chunks are not space-split).
    """
    target = "".join(_tokens(phrase))
    if not target:
        return -1
    norm = [norm_word(w["w"]) for w in words]
    for i in range(len(norm)):
        if not norm[i]:
            continue  # punctuation-only chunk (e.g. a dash) is never a phrase start
        acc = ""
        for j in range(i, len(norm)):
            acc += norm[j]
            if acc == target:
                return i
            if not target.startswith(acc):
                break
    return -1


def find_phrase_start(words: Sequence[Mapping], phrase: str) -> float | None:
    """Start time (s) of the phrase within the scene narration, or None if it is never spoken."""
    i = find_phrase_index(words, phrase)
    return None if i < 0 else float(words[i]["s"])


def sync_fields(scene: Mapping) -> list[tuple[str, str]]:
    """(field path, value) for every word-synced field of a story scene."""
    out: list[tuple[str, str]] = []
    if scene.get("impactWord"):
        out.append(("impactWord", scene["impactWord"]))
    o = scene.get("overlay") or {}
    for key in ("atWord", "subtitleAtWord"):
        if o.get(key):
            out.append((f"overlay.{key}", o[key]))
    if o.get("type") == "list":
        out += [(f"overlay.items[{i}]", it) for i, it in enumerate(o.get("items", []))]
    return out


def check_word_sync(story: Mapping, timeline: Mapping) -> list[str]:
    """Human-readable warnings for word-synced fields that do not match any spoken word."""
    by_key = {sc["key"]: sc for sc in timeline.get("scenes", [])}
    warns = []
    for s in story["scenes"]:
        sc = by_key.get(s["key"])
        if sc is None:
            continue
        for field, value in sync_fields(s):
            if find_phrase_index(sc["words"], value) < 0:
                warns.append(f"scene '{s['key']}': {field} = {value!r} does not match any spoken word")
    return warns
