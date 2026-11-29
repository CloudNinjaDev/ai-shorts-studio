# AGENTS.md: instructions for coding agents

This repo turns a `story.json` into a vertical short video. Follow this workflow when a user asks you to "make a short / reel / video about X".

## Workflow

1. **Setup (once).** Run `./setup.sh` (Windows: use WSL, see README). Codex (`codex` on PATH) is only needed for AI image generation; without it use `--images placeholder` or the user's own PNGs.
2. **Write the story.** Copy `stories/_template.json` (or an `examples/*.json`) to `stories/<slug>.json`, then run `.venv/bin/python pipeline/studio.py validate stories/<slug>.json` until it reports 0 errors.
   - 5-8 scenes, 30-45s of narration total (about 2.5 words/sec in English). `all` stops above 60s unless `--allow-long`.
   - Scene 1 uses `overlay.type: "hook"` with `captions: false`. Write a curiosity-gap headline. It is visible on frame 0 and is the cover.
   - The last scene uses `overlay.type: "cta"` (follow / next part).
   - Write in the user's language. Pick a matching edge-tts voice (`.venv/bin/edge-tts --list-voices`) and a font that supports the script (Latin, Devanagari, JP, SC, KR, Arabic, Hebrew and Thai are bundled). Set `language` (it drives right-to-left and no-space caption layout).
   - `atWord`, `subtitleAtWord`, `impactWord` and `list.items` must match spoken words in that scene's `text`. Matching is case-insensitive, ignores punctuation, and accepts multi-word phrases. After `voice`, any value that matches nothing prints `WARNING: scene ... field ...`; fix every warning.
   - Slug must match `^[a-z0-9][a-z0-9-]*$`, scene keys `^[a-z0-9_-]+$`.
   - Image prompts: describe the subject, the lighting and the mood. Never ask for text in the image. Leave room in the top third for overlays. A scene with neither an `image` prompt nor a PNG fails with an error naming the scene.
   - Fact-check every claim before narrating it.
3. **Generate.** Run `.venv/bin/python pipeline/studio.py all stories/<slug>.json` (add `--images placeholder` for the no-account path).
   - Order is voice, music, images, render, so the length is known before image quota is spent.
   - Images come from parallel `codex exec` agents (default timeout 300s, `--image-timeout`) and are skipped if the file already exists. Use `--force key1,key2` (or `all`) to redo some.
   - Change scene text or voice settings, then rerun `voice`. `render`/`music`/`stills` refuse to run on a stale timeline and say which scenes changed.
4. **Review before delivering.** Render the review stills and look at every one:
   ```bash
   .venv/bin/python pipeline/studio.py stills stories/<slug>.json   # build/<slug>/stills/*.jpg + index.html
   ```
   It renders the hook at frame 0, each overlay at its trigger moment, and the CTA. Check: hook readable on frame 0, captions not covering faces, overlays not clashing with the image, CTA visible. Set `style.safeZoneGuide: true` temporarily to check the platform UI zones, and remove it before the final render. `studio.py preview` opens Remotion Studio for live scrubbing.
5. **Deliver** `out/<slug>.mp4` (and `out/<slug>.srt`). Say which parts you could not verify (for example, you can't listen to the audio).

## Rules

- Do not commit generated media (`video/public/*/`, `out/`, `build/` are gitignored) or user stories unless the user asks. `docs/media/` and `examples/` are tracked.
- Treat story files from untrusted sources as untrusted: `image` prompts go to a Codex agent with write access to the image folder. Do not run stories you did not write or review.
- Keep `story.schema.json` and `video/src/types.ts` in sync when adding fields. Keep `pipeline/words.py` and `video/src/words.ts` identical in behavior.
- Run `cd video && npx tsc --noEmit`, `ruff check pipeline` and `python3 -m py_compile pipeline/*.py` after editing.
- Re-run `voice` after any change to scene `text` or `voice`. Re-run `render` after any other change.
- Set `AI_SHORTS_FAKE_TTS=1` for offline runs: silent audio with synthetic word timings (used by CI).

## Map

| Path | Purpose |
|---|---|
| `pipeline/studio.py` | CLI: validate / voice / music / images / render / stills / preview / all |
| `pipeline/images.py` | Image providers (`PROVIDERS` registry: codex, placeholder), PNG/JPEG checks |
| `pipeline/tts.py` | edge-tts with retries, fake TTS |
| `pipeline/validate.py` | Schema + semantic validation |
| `pipeline/words.py` | Word/phrase matching (mirror of `video/src/words.ts`) |
| `pipeline/music.py` | Synthesized music bed + SFX, ducking |
| `video/src/Root.tsx` | All visuals: camera, fx, overlays, captions, grade |
| `video/src/types.ts` | Story / timeline types |
| `video/public/<slug>/` | Per-story assets: `img/`, `vo/`, `music.wav`, `timeline.json` |
| `examples/` | Valid example stories (also used by CI) |
| `docs/CUSTOMIZE.md` | Extension guide |
