#!/usr/bin/env python3
"""AI Shorts Studio: story.json -> vertical short (1080x1920 MP4).

Steps (run `all`, or one at a time):
  validate  check the story against story.schema.json (+ word-sync check once `voice` has run)
  voice     narration per scene (edge-tts) + word timings -> timeline.json
  music     original music bed + SFX aligned to the timeline
  images    one still per scene (--images codex|placeholder)
  render    render the video with Remotion
  stills    render review stills (hook frame 0, every overlay, CTA) + contact sheet
  preview   open Remotion Studio with this story's props
  all       voice -> music -> images -> render (voice first, so the length is known before image quota is spent)

Usage:
  python pipeline/studio.py all    stories/my-story.json
  python pipeline/studio.py all    stories/my-story.json --images placeholder   # no accounts needed
  python pipeline/studio.py images stories/my-story.json --force hook,cta
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

import images as imgs  # noqa: E402
import tts  # noqa: E402
import validate as val  # noqa: E402
from words import check_word_sync, find_phrase_start  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VIDEO = ROOT / "video"
FPS = 30
GAP = 0.35        # silence after each scene's last word
LEAD = 0.25       # silence before the first scene
TAIL = 1.8        # hold on the final CTA after the last word
MAX_SECONDS = 60.0
TTS_CONCURRENCY = 4
NO_SPACE_LANGS = ("ja", "zh", "th")


# ---------------------------------------------------------------- story + paths
def load_story(path: str) -> dict:
    p = Path(path)
    if not p.is_file():
        sys.exit(f"story file not found: {path}")
    try:
        story = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"{path} is not valid JSON: {e}")
    if not isinstance(story, dict):
        sys.exit("story must be a JSON object")
    for k in ("slug", "voice", "scenes"):
        if k not in story:
            sys.exit(f"story is missing required field '{k}'")
    errs = val.check_ids(story)
    if errs:
        sys.exit("invalid story:\n  - " + "\n  - ".join(errs))
    for i, s in enumerate(story["scenes"]):
        if not isinstance(s.get("text"), str) or not s["text"].strip():
            sys.exit(f"scene '{s['key']}' (scenes[{i}]) needs non-empty `text`")
    if not isinstance(story["voice"], dict) or "name" not in story["voice"]:
        sys.exit("voice.name is required")
    return story


def assets(story: dict) -> Path:
    d = VIDEO / "public" / story["slug"]
    (d / "img").mkdir(parents=True, exist_ok=True)
    (d / "vo").mkdir(parents=True, exist_ok=True)
    return d


def scene_hash(story: dict, scene: dict) -> str:
    """Identifies everything that changes a scene's narration audio and word timings."""
    v = story["voice"]
    payload = {"text": scene["text"], "name": v["name"], "rate": v.get("rate", "+0%"),
               "pitch": v.get("pitch", "+0Hz"), "fake": tts.fake_enabled()}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def load_timeline(d: Path) -> Optional[dict]:
    f = d / "timeline.json"
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        sys.exit(f"{f} is corrupt; rerun `voice`")


def require_fresh_timeline(story: dict, d: Path, check_audio: bool) -> dict:
    """Return timeline.json, or exit if it no longer matches the story (or its audio is gone)."""
    tl = load_timeline(d)
    if tl is None:
        sys.exit("no timeline.json; run `voice` first")
    problems: list[str] = []
    by_key = {sc["key"]: sc for sc in tl["scenes"]}
    story_keys = [s["key"] for s in story["scenes"]]
    for s in story["scenes"]:
        sc = by_key.get(s["key"])
        if sc is None:
            problems.append(f"scene '{s['key']}': added since last voice")
        elif sc.get("hash") != scene_hash(story, s):
            problems.append(f"scene '{s['key']}': text or voice settings changed")
        elif check_audio and not (d / sc.get("audio", f"vo/{s['key']}.mp3")).exists():
            problems.append(f"scene '{s['key']}': audio file missing")
    for k in by_key:
        if k not in story_keys:
            problems.append(f"scene '{k}': removed or renamed since last voice")
    if not problems and [sc["key"] for sc in tl["scenes"]] != story_keys:
        problems.append("scene order changed")
    if problems:
        sys.exit("story changed since last `voice`; rerun voice. Offending scenes:\n  - " + "\n  - ".join(problems))
    return tl


# ---------------------------------------------------------------- images
def cmd_images(story: dict, force: set[str], workers: int, provider: str, timeout: float) -> None:
    fn = imgs.PROVIDERS[provider]
    d = assets(story) / "img"
    style = story.get("imageStyle", "")
    st = story.get("style", {})
    count = len(story["scenes"])
    jobs: list[imgs.ImageJob] = []
    for i, s in enumerate(story["scenes"]):
        out = d / f"{s['key']}.png"
        if out.exists() and "all" not in force and s["key"] not in force:
            try:
                for w in imgs.validate_image(out):
                    print(f"  warn  {w}")
                print(f"  skip  {s['key']} (exists)")
                continue
            except ValueError as e:
                print(f"  note  {s['key']}: existing file is invalid ({e}); regenerating")
        prompt = s.get("image", "")
        if provider in imgs.NEEDS_PROMPT and not prompt.strip():
            sys.exit(f"scene '{s['key']}' has no `image` prompt and no {out}; add an `image` prompt, "
                     f"drop your own PNG there, or use `--images placeholder`")
        full = f"{prompt}. {style}".strip() if style else prompt
        jobs.append(imgs.ImageJob(s["key"], full, out, i, count, st.get("accent", ""), st.get("accent2", ""), timeout))
    if not jobs:
        return
    par = f" ({workers} parallel)" if provider == "codex" else ""
    print(f"generating {len(jobs)} image(s) with provider '{provider}'{par}")

    def run(job: imgs.ImageJob) -> tuple[imgs.ImageJob, Optional[str], list[str]]:
        err = fn(job)
        warns: list[str] = []
        if err is None:
            try:
                warns = imgs.validate_image(job.out)
            except (ValueError, OSError) as e:
                job.out.unlink(missing_ok=True)
                err = f"generated file is not a valid image: {e}"
        return job, err, warns

    failed = []
    with cf.ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        for job, err, warns in ex.map(run, jobs):
            print(f"  {'ok  ' if err is None else 'FAIL'}  {job.out.name}")
            for w in warns:
                print(f"  warn  {w}")
            if err is not None:
                failed.append((job.out.name, err))
    for name, err in failed:
        print(f"\n--- {name} ---\n{err}")
    if failed:
        sys.exit(f"{len(failed)} image(s) failed; rerun `images` (existing images are kept)")


# ---------------------------------------------------------------- voice
def cmd_voice(story: dict, use_cache: bool = True) -> dict:
    import asyncio

    d = assets(story)
    old = load_timeline(d) if use_cache else None
    cache = {sc["key"]: sc for sc in (old or {}).get("scenes", []) if "hash" in sc}

    async def run() -> list[tuple[str, list[dict], bool]]:
        sem = asyncio.Semaphore(TTS_CONCURRENCY)

        async def one(s: dict) -> tuple[str, list[dict], bool]:
            h = scene_hash(story, s)
            c = cache.get(s["key"])
            if c and c["hash"] == h and (d / c.get("audio", "")).is_file():
                return c["audio"], c["words"], True
            async with sem:
                audio, words = await tts.synth(s["text"], story["voice"], d / "vo" / s["key"])
            return f"vo/{audio}", words, False

        return await asyncio.gather(*(one(s) for s in story["scenes"]))

    try:
        results = asyncio.run(run())
    except RuntimeError as e:
        sys.exit(f"voice failed: {e}")
    scenes, t = [], LEAD
    for s, (audio, words, cached) in zip(story["scenes"], results):
        speech = words[-1]["e"]
        scenes.append({"key": s["key"], "start": round(t, 3), "len": round(speech + GAP, 3), "words": words,
                       "hash": scene_hash(story, s), "audio": audio})
        print(f"  {s['key']:<12} {speech:5.2f}s  {len(words)} words" + ("  (cached)" if cached else ""))
        t += speech + GAP
    scenes[-1]["len"] = round(scenes[-1]["len"] + TAIL, 3)
    total = round(t + TAIL, 3)
    tl = {"total": total, "scenes": scenes}
    (d / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    warn = f"  (warning: > {MAX_SECONDS:.0f}s, too long for Shorts)" if total > MAX_SECONDS else ""
    print(f"timeline: {total:.2f}s total{warn}")
    for w in check_word_sync(story, tl):
        print(f"WARNING: {w}")
    return tl


# ---------------------------------------------------------------- music
def cmd_music(story: dict) -> None:
    d = assets(story)
    if story.get("music", {}).get("style") == "off":
        print("  music.style is 'off'; skipping music.wav")
        return
    from music import build  # needs numpy + soundfile

    tl = require_fresh_timeline(story, d, check_audio=False)
    build(story, tl, d / "music.wav")
    print(f"  wrote {d / 'music.wav'}")


# ---------------------------------------------------------------- node helpers
def run_node(args: list[str], what: str) -> None:
    npx = shutil.which("npx")
    if not npx:
        sys.exit("npx not found; install Node 18+ (https://nodejs.org)")
    if not (VIDEO / "node_modules").exists():
        sys.exit("video/node_modules missing; run ./setup.sh (or `cd video && npm install`)")
    try:
        subprocess.run([npx, *args], cwd=VIDEO, check=True)
    except subprocess.CalledProcessError as e:
        sys.exit(f"{what} failed (exit {e.returncode})")


def write_props(story: dict, tl: dict) -> Path:
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    pfile = build / f"{story['slug']}.props.json"
    pfile.write_text(json.dumps({"story": story, "timeline": tl}, ensure_ascii=False), encoding="utf-8")
    return pfile


def prepare(story: dict, need_music: bool = True) -> tuple[Path, dict, Path]:
    """Check everything a render needs; return (assets dir, timeline, props file)."""
    d = assets(story)
    tl = require_fresh_timeline(story, d, check_audio=True)
    bad = []
    for s in story["scenes"]:
        f = d / "img" / f"{s['key']}.png"
        if not f.exists():
            bad.append(f"scene '{s['key']}': missing image (run `images`, or add {f})")
            continue
        try:
            imgs.validate_image(f)
        except ValueError as e:
            bad.append(f"scene '{s['key']}': {f.name} is invalid ({e})")
    if bad:
        sys.exit("\n".join(bad))
    if need_music and story.get("music", {}).get("style") != "off" and not (d / "music.wav").exists():
        sys.exit("missing music.wav; run `music` (or set music.style to 'off')")
    return d, tl, write_props(story, tl)


# ---------------------------------------------------------------- render
def _caption_groups(sc: dict) -> list[list[dict]]:
    groups, cur = [], []
    words = sc["words"]
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if len(cur) == 4 or (nxt and nxt["s"] - w["e"] > 0.35 and len(cur) > 1) or not nxt:
            groups.append(cur)
            cur = []
    return groups


def write_srt(story: dict, tl: dict, path: Path) -> None:
    def ts(x: float) -> str:
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    joiner = "" if str(story.get("language", "")).lower().startswith(NO_SPACE_LANGS) else " "
    by_key = {s["key"]: s for s in story["scenes"]}
    n, lines = 0, []
    for sc in tl["scenes"]:
        if by_key[sc["key"]].get("captions") is False:
            continue
        for g in _caption_groups(sc):
            n += 1
            end = max(g[-1]["e"], g[0]["s"] + 0.3)
            lines.append(f"{n}\n{ts(sc['start'] + g[0]['s'])} --> {ts(sc['start'] + end)}\n"
                         f"{joiner.join(w['w'] for w in g)}\n")
    path.write_text("\n".join(lines), encoding="utf-8")


def cmd_render(story: dict, out: Optional[str], scale: float) -> Path:
    _, tl, pfile = prepare(story)
    target = Path(out) if out else ROOT / "out" / f"{story['slug']}.mp4"
    target.parent.mkdir(parents=True, exist_ok=True)
    run_node(["remotion", "render", "src/index.ts", "Short", str(target.resolve()), f"--props={pfile}",
              "--codec=h264", "--crf=18", "--audio-bitrate=192k", f"--scale={scale}", "--log=error"], "render")
    write_srt(story, tl, target.with_suffix(".srt"))
    print(f"rendered {target} (+ {target.with_suffix('.srt').name})")
    return target


# ---------------------------------------------------------------- stills / preview
def trigger_times(s: dict, sc: dict) -> list[tuple[str, float]]:
    """Moments (seconds after the narration starts) at which this scene's overlay is fully visible."""
    o = s.get("overlay")
    if not o:
        return []
    w = sc["words"]

    def at(phrase: Optional[str], dflt: float) -> float:
        found = find_phrase_start(w, phrase) if phrase else None
        return dflt if found is None else found

    t = o["type"]
    if t == "hook":
        return [("sub", at(o.get("subtitleAtWord"), 1.5) + 0.4)] if o.get("subtitle") else []
    if t == "glow":
        return [("glow", o["at"] + 0.8 if "at" in o else at(o.get("atWord"), 0.5) + 0.8)]
    if t == "list":
        last = max((at(it, 0.3 + i * 0.5) for i, it in enumerate(o["items"])), default=0.3)
        return [("list", last + 0.5)]
    if t == "counter":
        return [("counter", 1.6)]
    if t == "cta":
        return [("cta", at(o.get("atWord"), max(0.0, w[-1]["s"] - 0.6)) + 0.8)]
    return []


def cmd_stills(story: dict, scale: float) -> None:
    _, tl, pfile = prepare(story)
    total = int(tl["total"] * FPS + 0.999)
    by_key = {s["key"]: s for s in story["scenes"]}
    frames: list[tuple[str, int]] = [("00-hook-frame0", 0)]
    for i, sc in enumerate(tl["scenes"]):
        for label, t in trigger_times(by_key[sc["key"]], sc):
            frames.append((f"{i + 1:02d}-{sc['key']}-{label}", min(total - 1, round((sc["start"] + t) * FPS))))
    out = ROOT / "build" / story["slug"] / "stills"
    out.mkdir(parents=True, exist_ok=True)
    for name, fr in frames:
        run_node(["remotion", "still", "src/index.ts", "Short", str((out / f"{name}.jpg").resolve()),
                  f"--frame={fr}", f"--props={pfile}", f"--scale={scale}", "--log=error"], f"still {name}")
        print(f"  {name}  (frame {fr})")
    cells = "".join(f'<figure><img src="{html.escape(n)}.jpg"><figcaption>{html.escape(n)} · f{fr}</figcaption></figure>'
                    for n, fr in frames)
    (out / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>stills</title><style>body{background:#111;color:#ccc;font:13px sans-serif;"
        "display:flex;flex-wrap:wrap;gap:12px;padding:12px}figure{margin:0;width:240px}img{width:100%;display:block}</style>"
        + cells, encoding="utf-8")
    print(f"stills in {out} (open index.html for a contact sheet)")


def cmd_preview(story: dict) -> None:
    _, _, pfile = prepare(story)
    run_node(["remotion", "studio", "src/index.ts", f"--props={pfile}"], "remotion studio")


def cmd_validate(story: dict) -> bool:
    d = VIDEO / "public" / story["slug"]
    tl = load_timeline(d) if d.exists() else None
    errors, warnings = val.validate_story(story, tl)
    if tl is not None:
        try:
            require_fresh_timeline(story, d, check_audio=False)
        except SystemExit as e:
            warnings.append(f"timeline is stale: {e}".replace("\n", " "))
            warnings = [w for w in warnings if "does not match any spoken word" not in w]
    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    print(f"{story['slug']}: {len(errors)} error(s), {len(warnings)} warning(s)"
          + ("" if tl is not None else " (word-sync check needs `voice` first)"))
    return not errors


# ---------------------------------------------------------------- main
def check_force(story: dict, force: set[str]) -> None:
    keys = {s["key"] for s in story["scenes"]}
    unknown = sorted(force - keys - {"all"})
    if unknown:
        sys.exit(f"--force: unknown scene key(s): {', '.join(unknown)} (valid: {', '.join(sorted(keys))}, or 'all')")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["all", "validate", "images", "voice", "music", "render", "stills", "preview"])
    ap.add_argument("story")
    ap.add_argument("--force", default="", help="comma-separated scene keys (or 'all') to regenerate images for")
    ap.add_argument("--workers", type=int, default=6, help="parallel image jobs")
    ap.add_argument("--images", "--provider", dest="provider", choices=sorted(imgs.PROVIDERS), default="codex",
                    help="image provider (default codex; 'placeholder' needs no account)")
    ap.add_argument("--image-timeout", type=float, default=300.0, help="seconds per image before giving up (codex)")
    ap.add_argument("--no-cache", action="store_true", help="voice: re-synthesize every scene")
    ap.add_argument("--allow-long", action="store_true", help="`all`: continue even if the video exceeds 60s")
    ap.add_argument("--out", help="output mp4 path (default out/<slug>.mp4)")
    ap.add_argument("--scale", type=float, default=None, help="render scale (render default 1.0, stills default 0.5)")
    a = ap.parse_args()
    story = load_story(a.story)
    force = set(filter(None, a.force.split(",")))
    check_force(story, force)

    if a.step == "validate":
        sys.exit(0 if cmd_validate(story) else 1)
    if a.step in ("all", "images", "voice", "music", "render"):
        errors, _ = val.validate_story(story)
        if errors:
            sys.exit("story failed validation (run `validate` for details):\n  - " + "\n  - ".join(errors))

    if a.step in ("all", "voice"):
        tl = cmd_voice(story, use_cache=not a.no_cache)
        if a.step == "all" and tl["total"] > MAX_SECONDS and not a.allow_long:
            sys.exit(f"total {tl['total']:.1f}s exceeds {MAX_SECONDS:.0f}s. Shorten the text, or rerun with --allow-long "
                     "(nothing has been spent on images yet).")
    if a.step in ("all", "music", "voice"):
        cmd_music(story)
    if a.step in ("all", "images"):
        cmd_images(story, force, a.workers, a.provider, a.image_timeout)
    if a.step in ("all", "render"):
        cmd_render(story, a.out, a.scale if a.scale is not None else 1.0)
    if a.step == "stills":
        cmd_stills(story, a.scale if a.scale is not None else 0.5)
    if a.step == "preview":
        cmd_preview(story)


if __name__ == "__main__":
    main()
