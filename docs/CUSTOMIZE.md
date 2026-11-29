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
| Another language | `voice.name` (e.g. `es-MX-JorgeNeural`, `hi-IN-SwaraNeural`, `ja-JP-KeitaNeural`) + a font that supports the script |
| Mood of music | `music.style` `ambient` / `drone` / `none` / `off`, `music.rootHz` (key), `music.volume` |
| Consistent image look | `imageStyle` is appended to every prompt (e.g. "anime cel shading", "35mm film, Kodak Portra") |
| Camera feel | per scene `camera.from` / `to` (zoom), `panX` / `panY` (px), `origin` |
| Atmosphere | per scene `fx`: `fire`, `embers`, `dust`, `stars`, `sparkles`, `snow` |

## 2. Add a font

In `video/src/Root.tsx`:

```ts
import * as Bebas from "@remotion/google-fonts/BebasNeue";
// add to FONTS:
BebasNeue: () => Bebas.loadFont("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
```

Then add the name to the font `enum` in `story.schema.json`.

## 3. Add an overlay type

1. Add a variant to `Overlay` in `video/src/types.ts`, e.g. `{ type: "quote"; text: string; author?: string; atWord?: string }`.
2. Write a component in `Root.tsx`. Use `useCurrentFrame()`, `wordTime(sc, o.atWord)` for word sync, and `useTheme()` for fonts and colors.
3. Render it in `SceneText`, then add the type to the schema.

## 4. Add a particle / atmosphere effect

Add a case in `Fx` in `Root.tsx`. `<Particles seed n color rise />` covers most cases (negative `rise` makes particles fall). Add the name to the `Fx` type and the schema.

## 5. Transitions

`SceneLayer` handles the crossfade (`XF` seconds), the flash on cut, and the zoom-blur entrance in `SceneImage`. Replace them with slide, whip-pan, glitch and so on. Every scene `Sequence` overlaps the next by `XF`.

## 6. Music styles

Add a branch in `pipeline/music.py` → `build()`. You get helpers `pluck`, `boom`, `whoosh`, `bell`, `add(sig, at, pan, gain)` and the scene timeline. To use a licensed track instead, set `music.style: "off"` and add `<Audio src={staticFile("track.mp3")} />` in `Short`.

## 7. Other TTS engines

`_tts()` in `pipeline/studio.py` must write `vo/<key>.mp3` and return `[{w, s, e}]` word timings in seconds. You can plug in ElevenLabs (with timestamps), Azure Speech, OpenAI TTS + whisper alignment, Kokoro, Piper and others.

## 8. Other image generators

`_codex_image(prompt, out)` in `pipeline/studio.py` is the only place images are made. Replace it with any API (OpenAI Images, Replicate/Flux, Stability, local ComfyUI). It just has to write a portrait PNG to `out`.

## 9. Real motion (image-to-video)

The renderer animates stills. For actual character motion, run your scene PNGs through an image-to-video model and swap `<Img>` in `SceneImage` for `<Video>` from `@remotion/media`.
