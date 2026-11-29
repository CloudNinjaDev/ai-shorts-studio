"""Scene image providers, plus pure-Python PNG/JPEG helpers (no PIL needed).

Adding a provider = write one function `(ImageJob) -> str | None` (return an error message on
failure, None on success; it must write a portrait image to `job.out`) and add it to PROVIDERS.
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
PORTRAIT_RATIO = 9 / 16  # width / height


# ---------------------------------------------------------------- header sniffing
def image_size(path: Path) -> tuple[str, int, int]:
    """Return (kind, width, height) for a real PNG/JPEG file by reading headers. Raises ValueError."""
    data = path.read_bytes()
    if data.startswith(PNG_MAGIC):
        if len(data) < 24 or data[12:16] != b"IHDR":
            raise ValueError("truncated PNG header")
        w, h = struct.unpack(">II", data[16:24])
        return "png", w, h
    if data[:3] == b"\xff\xd8\xff":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seglen = struct.unpack(">H", data[i + 2:i + 4])[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return "jpeg", w, h
            i += 2 + seglen
        raise ValueError("JPEG without a size marker")
    raise ValueError("not a PNG or JPEG file (bad magic bytes)")


def validate_image(path: Path) -> list[str]:
    """Raise ValueError if `path` is not a real image; return a list of warnings (aspect etc.)."""
    kind, w, h = image_size(path)
    if w < 16 or h < 16:
        raise ValueError(f"image is only {w}x{h}px")
    warns = []
    ratio = w / h
    if ratio > 0.75:
        warns.append(f"{path.name}: {w}x{h} is not portrait (expected about 9:16); it will be center-cropped")
    elif w < 720:
        warns.append(f"{path.name}: {w}x{h} is small; 1024x1536 or larger looks better")
    return warns


# ---------------------------------------------------------------- png writer
def write_png(path: Path, width: int, height: int, rows) -> None:
    """Write an 8-bit RGB PNG. `rows` yields `height` byte strings of `width*3` bytes."""
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag: bytes, body: bytes) -> bytes:
        c = struct.pack(">I", len(body)) + tag + body
        return c + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)

    path.write_bytes(PNG_MAGIC + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def parse_color(css: Optional[str], default: tuple[int, int, int]) -> tuple[int, int, int]:
    """#rgb / #rrggbb only; anything else (named colors, rgb(), color-mix) falls back to `default`."""
    if css and css.startswith("#"):
        h = css[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if len(h) == 6:
            try:
                return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            except ValueError:
                pass
    return default


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))  # type: ignore[return-value]


# ---------------------------------------------------------------- providers
@dataclass(frozen=True)
class ImageJob:
    key: str
    prompt: str
    out: Path
    index: int
    count: int
    accent: str
    accent2: str
    timeout: float


def placeholder_provider(job: ImageJob) -> Optional[str]:
    """1080x1920 portrait vertical gradient; colors come from style.accent/accent2 and the scene index."""
    w, h = 1080, 1920
    a = parse_color(job.accent, (255, 209, 102))
    b = parse_color(job.accent2, (239, 71, 111))
    dark = (8, 10, 18)
    # alternate which accent leads and shift the blend so neighbouring scenes differ
    top_c, bot_c = (b, a) if job.index % 2 else (a, b)
    shift = 0.25 + 0.5 * (job.index / max(1, job.count - 1))
    top = _mix(dark, top_c, 0.35 + 0.3 * (1 - shift))
    mid = _mix(dark, bot_c, 0.45 + 0.2 * shift)
    bot = _mix(dark, bot_c, 0.12)

    def row(y: int) -> bytes:
        t = y / (h - 1)
        c = _mix(top, mid, t / 0.6) if t < 0.6 else _mix(mid, bot, (t - 0.6) / 0.4)
        return bytes(c) * w

    write_png(job.out, w, h, (row(y) for y in range(h)))
    return None


def codex_provider(job: ImageJob) -> Optional[str]:
    if not shutil.which("codex"):
        return "codex CLI not found (npm i -g @openai/codex && codex login)"
    msg = (
        "Use your image generation tool to create ONE photorealistic cinematic vertical image "
        f"(9:16 portrait, 1024x1536): {job.prompt} Save the final PNG to {job.out} "
        "(copy it from wherever the tool writes it). Reply with only the path."
    )
    cmd = ["codex", "exec", "--skip-git-repo-check", "-s", "workspace-write", "-C", str(job.out.parent), msg]
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=job.timeout)
    except subprocess.TimeoutExpired:
        return f"timed out after {job.timeout:.0f}s (raise --image-timeout)"
    if not job.out.exists():
        return "codex finished but wrote no file:\n" + (p.stdout + p.stderr)[-600:]
    return None


# name -> provider. needs_prompt providers fail with a clear error if a scene has no `image` prompt.
PROVIDERS: dict[str, Callable[[ImageJob], Optional[str]]] = {
    "codex": codex_provider,
    "placeholder": placeholder_provider,
}
NEEDS_PROMPT = {"codex"}
