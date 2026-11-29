# Changelog

All notable changes. Format based on Keep a Changelog.

## 0.2.0 (unreleased)

### Fixed
- Hook headline is fully visible on frame 0 (it is the cover); no cream flash on scene 0 frame 0. Word-timed hook parts (subtitle, fade-out) are offset by the narration start, and scene 0 captions still sync to the voice.
- Counter overlay glow now renders (template literal + missing `accent2`).
- Stale `timeline.json`: each scene stores a hash of its text and voice settings; `render`, `music`, `stills` and `preview` fail with "story changed since last `voice`; rerun voice" and list offending scenes (also missing audio files). No more crash on renamed scenes or silently missing scenes.
- Word sync no longer misses silently: case-insensitive matching with multi-word phrases and one punctuation set (including `…`, dashes, curly quotes, `।` `॥`) in Python and TypeScript, used by `impactWord` in the music step too. `voice` warns for every field that matches no spoken word.
- `codex exec` has a timeout (`--image-timeout`, default 300s); edge-tts retries 3 times with backoff; generated and provided images are checked for real PNG/JPEG data and portrait aspect.
- A scene without `image` prompt and without a PNG gives a clear error naming the scene.
- Slug and scene keys are validated in Python (path traversal); `--force` keys must exist.

### Added
- Pipeline order `all` = voice, music, images, render; stops above 60s unless `--allow-long`.
- `--images placeholder` provider (pure-Python gradient PNGs) and a provider registry; zero-account quick start.
- `studio.py validate`, `stills` (with contact sheet), `preview`.
- `story.schema.json`: discriminated overlay `oneOf`, `additionalProperties: false`, new fonts; validated with `jsonschema` (built-in fallback).
- Fonts: Noto Sans JP, SC, KR, Arabic, Hebrew, Thai; no-gap captions for ja/zh/th, right-to-left for ar/he/fa/ur.
- `style.safeZoneGuide`, CTA moved above the platform UI zone (default `top` 1280, `overlay.top` to override); safe-zone docs.
- `music.style: "off"` skips synthesis; music ducks ~8 dB under the voice (`music.duck`).
- SRT export next to the rendered video; per-scene TTS cache and concurrent TTS.
- `AI_SHORTS_FAKE_TTS=1` (silent audio, synthetic timings; audio extension recorded in the timeline).
- Examples (`examples/`), GIF preview and posters (`docs/media/`), CI workflow, Dockerfile, CONTRIBUTING, issue templates, ruff config.

### Changed
- Python dependencies pinned; `jsonschema` added. `npx` resolved via `shutil.which` (Windows). README: accurate language claim, license note (Remotion has its own license), TTS/Codex account notes, security note.

### Removed
- Dead `_probe_duration`.
