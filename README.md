# AI Shorts Studio

![Example output: a deep-ocean short rendered from stories/_template.json](docs/media/example-ocean.gif)

Turn one JSON file into a 30-60s vertical video (1080x1920) for **YouTube Shorts, Instagram Reels and TikTok**. You get AI scenes with cinematic camera motion, natural neural narration, word-synced captions, an original music bed with SFX, and a hook + follow CTA.

Built for people **and their coding agents** (Claude Code, Codex, Cursor...). An agent can write the story JSON, run one command, check the frames and iterate.

```
story.json ──► voice (edge-tts + word timings) ──► music (numpy synth, ducked under the voice)
           ──► images (Codex image gen, or placeholder, or your own) ──► render (Remotion) ──► out/<slug>.mp4 (+ .srt)
```

## Demo

| Sample output (`stories/_template.json`) | How-to promo short |
|---|---|
| [![Deep ocean example](docs/media/example-ocean-poster.jpg)](docs/media/example-ocean.gif) | ![How-to short poster](docs/media/howto-poster.jpg) |

<!-- TODO(maintainer): GitHub READMEs only embed video from github.com/user-attachments URLs.
     Drag-drop example-ocean.mp4 and ai-shorts-studio-howto-v2.mp4 into a GitHub issue or release draft,
     copy the generated https://github.com/user-attachments/assets/... URLs, and paste each on its own line here
     (or link a YouTube URL around the poster images above). The raw mp4s are gitignored on purpose. -->

## Features

- **Config-driven.** Script, image prompts, camera moves, effects, overlays, fonts, colors, voice and music all live in one `story.json`, with a JSON Schema for editor autocomplete and `studio.py validate`.
- **Visuals.** One still per scene from parallel [Codex CLI](https://github.com/openai/codex) agents, free gradient placeholders, or your own images.
- **Motion.** Ken Burns push/pull, handheld micro-shake, breathing, fire flicker, zoom-blur transitions, flash cuts, film grain, vignette, light leaks, and particles (embers, dust, stars, sparkles, snow).
- **Voice.** Microsoft neural voices via [edge-tts](https://github.com/rany2/edge-tts), with no API key. Word-boundary timings drive the captions and on-screen text.
- **Overlays.** `hook` (frame-0 headline that doubles as the cover), `glow` (big reveal word), `list` (items appear as they're spoken), `counter` (animated number), `cta` (pulsing follow button, placed above the platform UI zone).
- **Music.** Synthesized locally, so it's royalty-free with no samples. Styles: `ambient`, `drone`, `none` (SFX only), `off` (no track). Booms and whooshes land on scene cuts and on your `impactWord`, and the bed ducks under the voice.
- **Languages.** Any language that edge-tts has a voice for (it offers 300+ voices across 70+ languages). Bundled caption fonts cover Latin, Devanagari, Japanese, Simplified Chinese, Korean, Arabic, Hebrew and Thai. Other scripts (Cyrillic, Greek, Bengali, Tamil, ...) need one extra font import, see [docs/CUSTOMIZE.md](docs/CUSTOMIZE.md). Japanese/Chinese/Thai captions are joined without gaps; Arabic/Hebrew render right-to-left.

## Quick start

Requirements: Node 18+ (20 recommended), Python 3.9+. macOS and Linux work out of the box; on Windows use **WSL**, or see [Windows](#windows). The [Codex CLI](https://github.com/openai/codex) is optional and only needed for AI image generation.

### Zero-account path (placeholder images)

```bash
git clone https://github.com/CloudNinjaDev/ai-shorts-studio && cd ai-shorts-studio
./setup.sh                                    # npm install + python venv
.venv/bin/python pipeline/studio.py all examples/minimal.json --images placeholder
open out/example-minimal.mp4                  # xdg-open on Linux
```

This uses Microsoft's free read-aloud voices and portrait gradient images tinted with your `style.accent`/`accent2`. No API keys, no logins.

### With AI images

```bash
npm i -g @openai/codex && codex login         # needs a ChatGPT/OpenAI account; image generation uses your quota
cp stories/_template.json stories/my-video.json   # edit text, prompts, style
.venv/bin/python pipeline/studio.py all stories/my-video.json
```

`all` runs **voice, music, images, render** in that order, so the length is known before any image quota is spent. If the total exceeds 60s it stops (use `--allow-long` to continue).

Run steps individually while iterating:

| Command | What it does |
|---|---|
| `studio.py validate <story>` | Check the story against `story.schema.json`; after `voice`, also warns about word-sync fields (`atWord`, `subtitleAtWord`, `impactWord`, `list.items`) that match no spoken word |
| `studio.py voice <story>` | Narration + `timeline.json` + music. Unchanged scenes are cached by hash (`--no-cache` to redo) and scenes run concurrently |
| `studio.py music <story>` | Rebuild only the music bed (skipped when `music.style` is `off`) |
| `studio.py images <story>` | Generate missing scene images. `--images codex\|placeholder`, `--force hook,cta` (or `all`), `--workers 3`, `--image-timeout 300` |
| `studio.py render <story>` | Render the MP4 and an `.srt` (`--scale 0.5` for a fast preview, `--out path.mp4`) |
| `studio.py stills <story>` | Stills at the hook (frame 0), each overlay and the CTA into `build/<slug>/stills/`, with an `index.html` contact sheet |
| `studio.py preview <story>` | Live preview in Remotion Studio with this story's props |

`render`, `music`, `stills` and `preview` refuse to run if the story changed since the last `voice` (renamed/added/removed scenes, edited text or voice settings) and list the offending scenes. Rerun `voice`.

### Bring your own images

Put `video/public/<slug>/img/<scene-key>.png` (portrait, ideally 1024x1536 or larger; PNG or JPEG data) in place before rendering. Scenes with a file never call an image generator, and a scene may omit its `image` prompt. See [`examples/bring-your-own-images.json`](examples/bring-your-own-images.json). Files are checked for real PNG/JPEG content and a portrait aspect.

To replace placeholders with AI images later: `studio.py images <story> --force all` (or list scene keys).

## Story format

See [`stories/_template.json`](stories/_template.json) for a complete example, [`examples/`](examples) for Hindi, English explainer and minimal stories, and [`story.schema.json`](story.schema.json) for every field (unknown fields are rejected, so typos surface). Minimal scene:

```json
{
  "key": "reveal",
  "text": "The narration for this scene.",
  "image": "photoreal prompt for this scene",
  "camera": { "from": 1.2, "to": 1.05, "panX": 40 },
  "fx": ["dust"],
  "overlay": { "type": "glow", "text": "BIG WORD", "sub": "small line", "atWord": "narration" }
}
```

Tips for retention:
- **Hook in the first 2 seconds.** The `hook` overlay is visible on frame 0, so it becomes the thumbnail.
- Keep the total around **30-45 seconds**. `voice` prints the total and warns above 60s.
- Sync reveals to words with `atWord` and `impactWord`. Matching is case-insensitive, ignores punctuation, and accepts multi-word phrases (`"New York"`). `voice` warns about any value that never gets spoken.
- Keep important text out of the platform UI zones (see [docs/CUSTOMIZE.md](docs/CUSTOMIZE.md#safe-zones)); set `style.safeZoneGuide: true` to see them in previews.
- End with a `cta` scene that teases the next part.

## Customize the look

Everything visual is in `video/src/Root.tsx` (one component per effect or overlay). [docs/CUSTOMIZE.md](docs/CUSTOMIZE.md) covers adding fonts, overlay types, particle effects, music styles, other TTS engines, and other image generators. [CONTRIBUTING.md](CONTRIBUTING.md) lists the checks to run.

## Windows

The shell scripts target macOS/Linux. Easiest: install [WSL](https://learn.microsoft.com/windows/wsl/) and follow the Linux steps inside it. Native Windows also works with Node and Python installed:

```powershell
cd video; npm install; cd ..
python -m venv .venv
.venv\Scripts\pip install -r pipeline\requirements.txt
.venv\Scripts\python pipeline\studio.py all examples\minimal.json --images placeholder
```

`npx` is resolved with `shutil.which`, so it finds `npx.cmd` on Windows.

## Docker

```bash
docker build -t ai-shorts-studio .
docker run --rm -v "$PWD/out:/app/out" ai-shorts-studio \
  python pipeline/studio.py all examples/minimal.json --images placeholder
```

The image bundles Node, Python and the headless Chrome libraries Remotion needs. It does not include the Codex CLI; use `--images placeholder` or mount your own PNGs. Mount `stories/` to render your own stories.

## For AI agents

See [AGENTS.md](AGENTS.md). Claude Code users can also install the skill in [`skills/ai-shorts/`](skills/ai-shorts/SKILL.md).

## Security

Story files are instructions: `image` prompts are passed to a Codex agent that has **write access to the scene image folder** (`-s workspace-write`). Do **not** run story files from sources you do not trust, and review prompts an agent wrote for you. Slugs and scene keys are validated so they cannot escape their folders.

## Notes

- Generated media is your responsibility. Check facts, respect likeness and copyright, and label AI content where platforms require it.
- **edge-tts uses Microsoft's online read-aloud service** (network required). Review its terms for your use case, or swap in another TTS engine (see the customize guide).
- **Codex image generation needs a ChatGPT/OpenAI account** and consumes your usage quota. Use `--images placeholder` or your own images to avoid it.

## License

The code in this repository is released under the **MIT** license (see [LICENSE](LICENSE)).

[Remotion](https://www.remotion.dev) has its **own license**: it is free for individuals and small companies, while larger companies need a Remotion company license. Read it before using this project commercially: https://www.remotion.dev/license. Fonts come from Google Fonts under their own open licenses.
