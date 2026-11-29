# Contributing

## Setup

```bash
./setup.sh            # npm install in video/, python venv in .venv/
.venv/bin/pip install -r pipeline/requirements-dev.txt   # ruff
```

Windows: use WSL (see README).

## Checks to run before a PR

CI runs the same:

```bash
cd video && npx tsc --noEmit                       # TypeScript, strict
ruff check pipeline                                 # lint
python3 -m py_compile pipeline/*.py
for f in stories/_template.json examples/*.json; do .venv/bin/python pipeline/studio.py validate "$f"; done
# smoke render, no network or accounts needed:
AI_SHORTS_FAKE_TTS=1 .venv/bin/python pipeline/studio.py all examples/minimal.json --images placeholder --scale 0.25
```

For visual changes, also run `studio.py stills` on an example and look at the images (hook on frame 0, overlays, CTA).

Do not commit generated media (`video/public/*/`, `out/`, `build/`, `*.mp4`, `*.wav`). `docs/media/` and `examples/` are tracked. Conventional commits (`fix:`, `feat:`, `docs:`, `ci:`, `chore:`).

## How to add...

- **An overlay type.** `video/src/types.ts` (`Overlay` union), a component in `video/src/Root.tsx` rendered from `SceneText`, a new branch in the overlay `oneOf` of `story.schema.json` (same fields, `additionalProperties: false`), and word-synced fields in `sync_fields()` in `pipeline/words.py`. Add it to an example.
- **A font.** Import the family from `@remotion/google-fonts` in `Root.tsx`, add it to `FONTS` (pass the right `subsets` for non-Latin scripts), and add the name to both font enums in `story.schema.json`.
- **An fx (particle effect).** Add a case to `Fx` in `Root.tsx`, the name to the `Fx` type in `types.ts` and the `fx` enum in the schema.
- **An image provider.** One function `(ImageJob) -> str | None` in `pipeline/images.py` plus an entry in `PROVIDERS` (and `NEEDS_PROMPT` if it needs the scene prompt). It must write a portrait image to `job.out`; output is validated automatically.
- **A TTS engine.** Extend `synth()` in `pipeline/tts.py`: write the audio file, return `(filename, [{w, s, e}])`.

Keep `story.schema.json` and `types.ts` in sync, and `pipeline/words.py` and `video/src/words.ts` identical in behavior.
