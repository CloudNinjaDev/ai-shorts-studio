# Customizing AI Shorts Studio

Change things in this order, from config to code. Most styles need no code at all.

## 1. Config only (`story.json`)

| Want | Field |
|---|---|
| Different colors | `style.accent`, `style.accent2` (any CSS color) |
| Different fonts | `style.bodyFont`, `style.displayFont` |
| Captions higher/lower/bigger | `style.captionTop` (px of 1920), `style.captionSize` |
| Cleaner / grittier look | `style.grain` 0–1, `style.vignette` 0–1, `style.lightLeak` |
| Slower / deeper voice | `voice.rate` (`-10%`), `voice.pitch` (`-8Hz`) |
| Another language | `language` + `voice.name` + a font that supports the script. Example for Japanese: `"language": "ja"`, `"voice": { "name": "ja-JP-KeitaNeural" }`, `"style": { "bodyFont": "NotoSansJP", "displayFont": "NotoSansJP" }`. Bundled fonts: `Inter`, `PlayfairDisplay`, `Cinzel`, `AnekDevanagari`, `TiroDevanagariSanskrit`, `NotoSansJP`, `NotoSansSC`, `NotoSansKR`, `NotoSansArabic`, `NotoSansHebrew`, `NotoSansThai`. `ja`/`zh`/`th` captions use no word gap; `ar`/`he`/`fa`/`ur` render right-to-left |
| Mood of music | `music.style` `ambient` / `drone` / `none` (SFX only) / `off` (no track, nothing synthesized), `music.rootHz` (key), `music.volume`, `music.duck` (lower the bed ~8 dB under the voice, default true) |
| Consistent image look | `imageStyle` is appended to every prompt (e.g. "anime cel shading", "35mm film, Kodak Portra") |
| Camera feel | per scene `camera.from` / `to` (zoom), `panX` / `panY` (px), `origin` |
| Platform UI guide | `style.safeZoneGuide: true` draws a translucent guide (previews only) |
| Atmosphere | per scene `fx`: `fire`, `embers`, `dust`, `stars`, `sparkles`, `snow` |

## 2. Add a font

In `video/src/Root.tsx`:

```ts
import * as Bebas from "@remotion/google-fonts/BebasNeue";
// add to FONTS:
BebasNeue: () => Bebas.loadFont("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
```

Then add the name to the font `enum` in `story.schema.json`. Check the family exists first: `ls video/node_modules/@remotion/google-fonts | grep -i <Name>`. For non-Latin scripts pass the matching subset, e.g. `subsets: ["thai", "latin"]`.

## 3. Add an overlay type

1. Add a variant to `Overlay` in `video/src/types.ts`, e.g. `{ type: "quote"; text: string; author?: string; atWord?: string }`.
2. Write a component in `Root.tsx`. Use `useCurrentFrame()`, `wordTime(sc, o.atWord)` for word sync, and `useTheme()` for fonts and colors.
3. Render it in `SceneText`, then add a branch to the overlay `oneOf` in `story.schema.json` (with `additionalProperties: false`). `studio.py validate` then checks it.
4. Word-synced fields must be added to `sync_fields()` in `pipeline/words.py` so `voice` can warn when they match no spoken word.

## 4. Add a particle / atmosphere effect

Add a case in `Fx` in `Root.tsx`. `<Particles seed n color rise />` covers most cases (negative `rise` makes particles fall). Add the name to the `Fx` type and the schema.

## 5. Transitions

`SceneLayer` handles the crossfade (`XF` seconds), the flash on cut, and the zoom-blur entrance in `SceneImage`. Replace them with slide, whip-pan, glitch and so on. Every scene `Sequence` overlaps the next by `XF`.

## 6. Music styles

Add a branch in `pipeline/music.py` → `build()`. You get helpers `pluck`, `boom`, `whoosh`, `bell`, `add(sig, at, pan, gain)` and the scene timeline. To use a licensed track instead, set `music.style: "off"` and add `<Audio src={staticFile("track.mp3")} />` in `Short`.

## 7. Other TTS engines

`synth()` in `pipeline/tts.py` must write `vo/<key>.<ext>` and return `(file name, [{w, s, e}])` word timings in seconds; the extension is recorded in `timeline.json` (`audio`) and the renderer uses it. Set `AI_SHORTS_FAKE_TTS=1` for silent audio with synthetic timings (no network). You can plug in ElevenLabs (with timestamps), Azure Speech, OpenAI TTS + whisper alignment, Kokoro, Piper and others.

## 8. Other image generators

Providers live in `pipeline/images.py`. Write one function `(ImageJob) -> str | None` that writes a portrait PNG to `job.out` (return an error string on failure), add it to the `PROVIDERS` dict, and select it with `--images <name>`. Add the name to `NEEDS_PROMPT` if it requires the scene's `image` prompt. Built in: `codex` (default) and `placeholder` (gradient PNGs from `style.accent`/`accent2`). Output is checked for real PNG/JPEG data and a portrait aspect.

## 9. Real motion (image-to-video)

The renderer animates stills. For actual character motion, run your scene PNGs through an image-to-video model and swap `<Img>` in `SceneImage` for `<Video>` from `@remotion/media`.

## Safe zones

Phones overlay UI on shorts. Keep text and the CTA inside these zones (frame 1080x1920):

| Zone | Avoid | Why |
|---|---|---|
| Bottom ~20% | `y > 1536` | username, caption, music ticker |
| Right edge | `x > 930` (about 150 px) | like / comment / share buttons |
| Top ~220 px | `y < 220` | search / tab bar on some apps |

The CTA defaults to `top: 1280` (button + note end near y 1480) and is inset from the right edge; override with `overlay.top`. Captions default to `captionTop: 1180`. Turn on `style.safeZoneGuide: true` and run `studio.py stills` or `preview` to see the zones, then turn it off for the final render.

## Word sync

`atWord`, `subtitleAtWord`, `impactWord` and `list.items` are matched against the spoken words: case-insensitive, punctuation ignored (`! ? . , । ॥ … — – : ; " ' " " ' '`), multi-word phrases allowed (the first word's start time is used). The same rules are implemented in `pipeline/words.py` and `video/src/words.ts`; change both together.
