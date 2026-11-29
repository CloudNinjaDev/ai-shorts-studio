#!/usr/bin/env python3
"""AI Shorts Studio — story.json -> vertical short (1080x1920 MP4).

Steps (run all, or one at a time):
  images  generate one photoreal still per scene with the Codex CLI image tool (skips existing files)
  voice   synthesize narration per scene with Microsoft neural TTS (edge-tts) + word timings
  music   synthesize an original music bed + SFX aligned to the scene timeline
  render  render the video with Remotion

Usage:
  python pipeline/studio.py all    stories/my-story.json
  python pipeline/studio.py images stories/my-story.json --force hook,cta
"""
from __future__ import annotations

import argparse
import asyncio
import concurrent.futures as cf
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEO = ROOT / "video"
GAP = 0.35        # silence after each scene's last word
LEAD = 0.25       # silence before the first scene
TAIL = 1.8        # hold on the final CTA after the last word


def load_story(path: str) -> dict:
    story = json.loads(Path(path).read_text(encoding="utf-8"))
    for k in ("slug", "voice", "scenes"):
        if k not in story:
            sys.exit(f"story is missing required field '{k}'")
    keys = [s["key"] for s in story["scenes"]]
    if len(keys) != len(set(keys)):
        sys.exit("scene keys must be unique")
    return story


def assets(story: dict) -> Path:
    d = VIDEO / "public" / story["slug"]
    (d / "img").mkdir(parents=True, exist_ok=True)
    (d / "vo").mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------- images
def _codex_image(prompt: str, out: Path) -> tuple[Path, bool, str]:
    msg = (
        "Use your image generation tool to create ONE photorealistic cinematic vertical image "
        f"(9:16 portrait, 1024x1536): {prompt} Save the final PNG to {out} "
        "(copy it from wherever the tool writes it). Reply with only the path."
    )
    cmd = ["codex", "exec", "--skip-git-repo-check", "-s", "workspace-write", "-C", str(out.parent), msg]
    p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return out, out.exists(), (p.stdout + p.stderr)[-600:]


def cmd_images(story: dict, force: set[str], workers: int) -> None:
    if not shutil.which("codex"):
        sys.exit("codex CLI not found. Install it (npm i -g @openai/codex) or drop your own PNGs into "
                 f"{assets(story) / 'img'}/<scene-key>.png")
    d = assets(story) / "img"
    style = story.get("imageStyle", "")
    jobs = []
    for s in story["scenes"]:
        out = d / f"{s['key']}.png"
        if out.exists() and s["key"] not in force:
            print(f"  skip  {s['key']} (exists)")
            continue
        jobs.append((f"{s['image']}. {style}", out))
    print(f"generating {len(jobs)} image(s) with {workers} parallel Codex agent(s)…")
    failed = []
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for out, ok, log in ex.map(lambda j: _codex_image(*j), jobs):
            print(f"  {'ok  ' if ok else 'FAIL'}  {out.name}")
            if not ok:
                failed.append((out.name, log))
    for name, log in failed:
        print(f"\n--- {name} ---\n{log}")
    if failed:
        sys.exit(f"{len(failed)} image(s) failed; rerun `images` (existing images are kept)")


# ---------------------------------------------------------------- voice
def _probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["npx", "remotion", "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        cwd=VIDEO, text=True)
    return float(out.strip().splitlines()[-1])


async def _tts(text: str, voice: dict, out: Path) -> list[dict]:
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
        raise RuntimeError(f"TTS returned no audio/word timings for: {text[:40]}…")
    out.write_bytes(audio)
    return words


def cmd_voice(story: dict) -> None:
    d = assets(story)
    scenes, t = [], LEAD
    for s in story["scenes"]:
        words = asyncio.run(_tts(s["text"], story["voice"], d / "vo" / f"{s['key']}.mp3"))
        speech = words[-1]["e"]
        scenes.append({"key": s["key"], "start": round(t, 3), "len": round(speech + GAP, 3), "words": words})
        print(f"  {s['key']:<12} {speech:5.2f}s  {len(words)} words")
        t += speech + GAP
    scenes[-1]["len"] = round(scenes[-1]["len"] + TAIL, 3)
    total = round(t + TAIL, 3)
    (d / "timeline.json").write_text(json.dumps({"total": total, "scenes": scenes}, ensure_ascii=False, indent=1),
                                     encoding="utf-8")
    print(f"timeline: {total:.2f}s total" + ("  (warning: > 60s, too long for Shorts)" if total > 60 else ""))


# ---------------------------------------------------------------- music
def cmd_music(story: dict) -> None:
    from music import build  # local module

    d = assets(story)
    tl = json.loads((d / "timeline.json").read_text(encoding="utf-8"))
    build(story, tl, d / "music.wav")
    print(f"  wrote {d / 'music.wav'}")


# ---------------------------------------------------------------- render
def cmd_render(story: dict, out: str | None, scale: float) -> Path:
    d = assets(story)
    missing = [s["key"] for s in story["scenes"] if not (d / "img" / f"{s['key']}.png").exists()]
    if missing:
        sys.exit(f"missing images for scenes: {', '.join(missing)} (run `images` or add PNGs)")
    if not (d / "timeline.json").exists():
        sys.exit("no timeline.json — run `voice` first")
    props = {"story": story, "timeline": json.loads((d / "timeline.json").read_text(encoding="utf-8"))}
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    pfile = build / f"{story['slug']}.props.json"
    pfile.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    target = Path(out) if out else ROOT / "out" / f"{story['slug']}.mp4"
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["npx", "remotion", "render", "src/index.ts", "Short", str(target.resolve()),
                    f"--props={pfile}", "--codec=h264", "--crf=18", "--audio-bitrate=192k",
                    f"--scale={scale}", "--log=error"], cwd=VIDEO, check=True)
    print(f"rendered {target}")
    return target


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["all", "images", "voice", "music", "render"])
    ap.add_argument("story")
    ap.add_argument("--force", default="", help="comma-separated scene keys to regenerate images for")
    ap.add_argument("--workers", type=int, default=6, help="parallel Codex image agents")
    ap.add_argument("--out", help="output mp4 path (default out/<slug>.mp4)")
    ap.add_argument("--scale", type=float, default=1.0, help="render scale, e.g. 0.5 for a fast preview")
    a = ap.parse_args()
    story = load_story(a.story)
    if a.step in ("all", "images"):
        cmd_images(story, set(filter(None, a.force.split(","))), a.workers)
    if a.step in ("all", "voice"):
        cmd_voice(story)
    if a.step in ("all", "music", "voice"):
        cmd_music(story)
    if a.step in ("all", "render"):
        cmd_render(story, a.out, a.scale)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
