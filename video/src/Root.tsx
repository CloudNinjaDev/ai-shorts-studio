import React from "react";
import {
  AbsoluteFill, CalculateMetadataFunction, Composition, Easing, Img, Sequence, interpolate, random, staticFile, useCurrentFrame,
} from "remotion";
import { Audio } from "@remotion/media";
import * as Anek from "@remotion/google-fonts/AnekDevanagari";
import * as Tiro from "@remotion/google-fonts/TiroDevanagariSanskrit";
import * as Inter from "@remotion/google-fonts/Inter";
import * as Playfair from "@remotion/google-fonts/PlayfairDisplay";
import * as Cinzel from "@remotion/google-fonts/Cinzel";
import * as NotoJP from "@remotion/google-fonts/NotoSansJP";
import * as NotoSC from "@remotion/google-fonts/NotoSansSC";
import * as NotoKR from "@remotion/google-fonts/NotoSansKR";
import * as NotoAR from "@remotion/google-fonts/NotoSansArabic";
import * as NotoHE from "@remotion/google-fonts/NotoSansHebrew";
import * as NotoTH from "@remotion/google-fonts/NotoSansThai";
import type { Overlay, Props, Scene, StoryScene, Word } from "./types";
import { wordTime } from "./words";

export const FPS = 30, W = 1080, H = 1920;
const XF = 0.45; // crossfade seconds between scenes
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ez = Easing.bezier(0.22, 1, 0.36, 1);

const FONTS: Record<string, () => string> = {
  AnekDevanagari: () => Anek.loadFont("normal", { weights: ["600", "800"], subsets: ["devanagari", "latin"] }).fontFamily,
  TiroDevanagariSanskrit: () => Tiro.loadFont("normal", { weights: ["400"], subsets: ["devanagari", "latin"] }).fontFamily,
  Inter: () => Inter.loadFont("normal", { weights: ["600", "800"], subsets: ["latin"] }).fontFamily,
  PlayfairDisplay: () => Playfair.loadFont("normal", { weights: ["700"], subsets: ["latin"] }).fontFamily,
  Cinzel: () => Cinzel.loadFont("normal", { weights: ["700"], subsets: ["latin"] }).fontFamily,
  NotoSansJP: () => NotoJP.loadFont("normal", { weights: ["600", "800"], subsets: ["japanese", "latin"] }).fontFamily,
  NotoSansSC: () => NotoSC.loadFont("normal", { weights: ["600", "800"], subsets: ["chinese-simplified", "latin"] }).fontFamily,
  NotoSansKR: () => NotoKR.loadFont("normal", { weights: ["600", "800"], subsets: ["korean", "latin"] }).fontFamily,
  NotoSansArabic: () => NotoAR.loadFont("normal", { weights: ["600", "800"], subsets: ["arabic", "latin"] }).fontFamily,
  NotoSansHebrew: () => NotoHE.loadFont("normal", { weights: ["600", "800"], subsets: ["hebrew", "latin"] }).fontFamily,
  NotoSansThai: () => NotoTH.loadFont("normal", { weights: ["600", "800"], subsets: ["thai", "latin"] }).fontFamily,
};
const font = (name: string | undefined, fallback: string) => (FONTS[name ?? fallback] ?? FONTS[fallback])();

type Theme = { body: string; display: string; accent: string; accent2: string; slug: string; capTop: number; capSize: number; grain: number; vignette: number; leak: boolean;
  capGap: number; rtl: boolean; safeGuide: boolean };
const ThemeCtx = React.createContext<Theme>(null as unknown as Theme);
const useTheme = () => React.useContext(ThemeCtx);


// ------------------------------------------------------------------ particles
const Particles: React.FC<{ seed: string; n: number; color: string; rise: number }> = ({ seed, n, color, rise }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none", mixBlendMode: "screen" }}>
      {Array.from({ length: n }).map((_, i) => {
        const r = (k: string) => random(`${seed}-${i}-${k}`);
        const life = 160 / ((0.6 + r("v") * 1.6) * rise);
        const t = ((f + r("o") * life) % life) / life;
        const x = r("x") * W + Math.sin((f + r("p") * 100) / (18 + r("w") * 30)) * 40;
        const size = 2 + r("s") * 6;
        return <div key={i} style={{ position: "absolute", left: x, top: H * (1.05 - t * 1.1), width: size, height: size,
          borderRadius: 99, background: color, opacity: Math.sin(t * Math.PI) * (0.4 + r("a") * 0.6),
          boxShadow: `0 0 ${size * 3}px ${size}px ${color}` }} />;
      })}
    </AbsoluteFill>
  );
};

const Stars: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ mixBlendMode: "screen" }}>
      {Array.from({ length: 70 }).map((_, i) => {
        const r = (k: string) => random(`star-${i}-${k}`);
        const s = 1 + r("s") * 3;
        return <div key={i} style={{ position: "absolute", left: r("x") * W, top: r("y") * H * 0.6, width: s, height: s, borderRadius: 9,
          background: "#fff", opacity: 0.3 + 0.7 * Math.abs(Math.sin(f / (8 + r("t") * 20) + r("p") * 6)), boxShadow: `0 0 ${s * 4}px #bcd4ff` }} />;
      })}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ image + camera
const SceneImage: React.FC<{ s: StoryScene; sc: Scene }> = ({ s, sc }) => {
  const f = useCurrentFrame();
  const { slug } = useTheme();
  const cam = { from: 1.1, to: 1.2, panX: 0, panY: 0, origin: "50% 50%", ...s.camera };
  const pe = Easing.inOut(Easing.sin)(interpolate(f, [0, (sc.len + XF) * FPS], [0, 1], clamp));
  const scale = cam.from + (cam.to - cam.from) * pe;
  const sx = Math.sin(f / 23) * 4 + Math.sin(f / 7.3) * 1.2; // handheld micro-shake
  const sy = Math.cos(f / 29) * 4 + Math.cos(f / 9.1) * 1.2;
  const breathe = 1 + Math.sin(f / 22) * 0.006;
  const fire = s.fx?.includes("fire");
  const flick = fire ? 0.93 + 0.07 * (Math.sin(f * 0.9) * 0.5 + Math.sin(f * 2.3 + 1) * 0.3 + random(`fl${f}`) * 0.4) : 1;
  const inP = interpolate(f, [0, XF * FPS], [0, 1], { ...clamp, easing: ez }); // zoom-blur punch in
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      <Img src={staticFile(`${slug}/img/${s.key}.png`)} style={{
        width: "100%", height: "100%", objectFit: "cover", transformOrigin: cam.origin,
        transform: `translate(${cam.panX * pe + sx}px, ${cam.panY * pe + sy}px) scale(${scale * breathe * (1 + (1 - inP) * 0.12)})`,
        filter: `brightness(${flick}) contrast(1.06) saturate(1.08) blur(${(1 - inP) * 14}px)`,
      }} />
    </AbsoluteFill>
  );
};

const Fx: React.FC<{ s: StoryScene }> = ({ s }) => {
  const f = useCurrentFrame();
  const fx = new Set(s.fx ?? []);
  const { leak: showLeak, accent2 } = useTheme();
  const leak = interpolate(f % 240, [0, 240], [-0.6, 1.6]);
  return (
    <>
      {fx.has("stars") && <Stars />}
      {fx.has("embers") && <Particles seed={s.key} n={45} color="#ffb347" rise={1} />}
      {fx.has("dust") && <Particles seed={s.key} n={22} color="#fff2c4" rise={0.35} />}
      {fx.has("sparkles") && <Particles seed={s.key} n={30} color="#9fc3ff" rise={0.5} />}
      {fx.has("snow") && <Particles seed={s.key} n={60} color="#ffffff" rise={-0.4} />}
      {showLeak && <AbsoluteFill style={{ mixBlendMode: "screen", opacity: 0.35,
        background: `radial-gradient(ellipse 60% 40% at ${leak * 100}% 20%, color-mix(in srgb, ${accent2} 55%, transparent), transparent 70%)` }} />}
    </>
  );
};

const Grade: React.FC = () => {
  const f = useCurrentFrame();
  const { grain, vignette } = useTheme();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <AbsoluteFill style={{ background: `radial-gradient(ellipse 85% 70% at 50% 45%, transparent 55%, rgba(0,0,0,${vignette}) 100%)` }} />
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.55) 0%, transparent 22%, transparent 48%, rgba(0,0,0,.72) 78%, rgba(0,0,0,.85) 100%)" }} />
      <svg width={W} height={H} style={{ position: "absolute", opacity: grain, mixBlendMode: "overlay" }}>
        <filter id="g"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={f % 12} /></filter>
        <rect width="100%" height="100%" filter="url(#g)" />
      </svg>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ text
const Captions: React.FC<{ sc: Scene }> = ({ sc }) => {
  const t = useCurrentFrame() / FPS;
  const { body, accent, capTop, capSize, capGap, rtl } = useTheme();
  const groups: Word[][] = [];
  let cur: Word[] = [];
  sc.words.forEach((w, i) => {
    cur.push(w);
    const next = sc.words[i + 1];
    const pause = next && next.s - w.e > 0.35;
    if (cur.length === 4 || (pause && cur.length > 1) || !next) { groups.push(cur); cur = []; }
  });
  const gi = groups.findIndex((g, i) => t >= g[0].s - 0.05 && (i === groups.length - 1 || t < groups[i + 1][0].s - 0.05));
  if (gi < 0) return null;
  const g = groups[gi];
  const gIn = interpolate(t, [g[0].s - 0.05, g[0].s + 0.15], [0, 1], { ...clamp, easing: ez });
  return (
    <div style={{ position: "absolute", left: 70, right: 70, top: capTop, display: "flex", flexWrap: "wrap", justifyContent: "center",
      gap: `0 ${capGap}px`, direction: rtl ? "rtl" : "ltr", fontFamily: body, fontWeight: 800, fontSize: capSize, lineHeight: 1.25,
      transform: `translateY(${(1 - gIn) * 30}px) scale(${0.9 + gIn * 0.1})`, opacity: gIn }}>
      {g.map((w, i) => {
        const pop = interpolate(t, [w.s - 0.03, w.s + 0.12, w.s + 0.3], [0, 1, 0], clamp);
        return <span key={i} style={{ display: "inline-block", color: t >= w.s - 0.03 ? accent : "rgba(255,255,255,.92)",
          transform: `scale(${1 + pop * 0.08})`, textShadow: "0 6px 0 rgba(0,0,0,.55), 0 0 30px rgba(0,0,0,.9), 0 0 4px #000",
          WebkitTextStroke: "3px rgba(0,0,0,.6)", paintOrder: "stroke fill" }}>{w.w}</span>;
      })}
    </div>
  );
};

// `offset` = seconds between the start of this layer and the start of the narration.
// The hook is rendered from frame 0 (cover), so word-timed parts are shifted by it.
const Hook: React.FC<{ o: Extract<Overlay, { type: "hook" }>; sc: Scene; offset?: number }> = ({ o, sc, offset = 0 }) => {
  const f = useCurrentFrame();
  const t = f / FPS - offset; // narration-relative time (negative before the voice starts)
  const { body, accent, accent2 } = useTheme();
  const subAt = wordTime(sc, o.subtitleAtWord, 1.5);
  const end = sc.words[sc.words.length - 1].e;
  const shake = f / FPS < 0.3 ? Math.sin(f * 3) * (0.3 - f / FPS) * 30 : 0;
  const [pre, post] = o.highlight && o.title.includes(o.highlight) ? o.title.split(o.highlight) : [o.title, ""];
  return (
    <div style={{ position: "absolute", top: 250, left: 50, right: 50, textAlign: "center",
      opacity: interpolate(t, [end, end + 0.4], [1, 0], clamp), transform: `translateX(${shake}px)` }}>
      {o.badge && <div style={{ display: "inline-block", fontFamily: body, fontWeight: 800, fontSize: 40, color: "#000", background: accent,
        padding: "6px 26px", borderRadius: 10, letterSpacing: 2, marginBottom: 26 }}>{o.badge}</div>}
      <div style={{ fontFamily: body, fontWeight: 800, fontSize: o.size ?? 118, lineHeight: 1.08, color: "#fff",
        textShadow: "0 0 40px rgba(0,0,0,.9), 0 8px 0 rgba(0,0,0,.5)" }}>
        {pre}{o.highlight && post !== undefined && o.title.includes(o.highlight) && <span style={{ color: accent }}>{o.highlight}</span>}{post}
      </div>
      {o.subtitle && <div style={{ fontFamily: body, fontWeight: 800, fontSize: 70, color: accent2, marginTop: 14,
        opacity: interpolate(t, [subAt - 0.2, subAt + 0.2], [0, 1], clamp), textShadow: "0 0 30px #000" }}>{o.subtitle}</div>}
    </div>
  );
};

const Glow: React.FC<{ o: Extract<Overlay, { type: "glow" }>; sc: Scene }> = ({ o, sc }) => {
  const t = useCurrentFrame() / FPS;
  const { body, display, accent, accent2 } = useTheme();
  const at = o.at ?? wordTime(sc, o.atWord, 0.5);
  const p = interpolate(t, [at, at + 0.7], [0, 1], { ...clamp, easing: ez });
  const pulse = 0.75 + 0.25 * Math.sin(t * 4);
  return (
    <>
      {o.flash && <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 40%, color-mix(in srgb, ${accent} 50%, transparent), transparent 60%)`,
        opacity: interpolate(t, [at, at + 0.15, at + 1], [0, 1, 0], clamp), mixBlendMode: "screen" }} />}
      {p > 0 && <div style={{ position: "absolute", left: 0, right: 0, top: o.top ?? 300, textAlign: "center", opacity: p,
        transform: `scale(${1.25 - p * 0.25})`, filter: `blur(${(1 - p) * 10}px)` }}>
        <div style={{ fontFamily: display, fontSize: o.size ?? 130, color: accent, lineHeight: 1.15,
          textShadow: `0 0 ${30 * pulse}px color-mix(in srgb, ${accent} 90%, transparent), 0 0 80px color-mix(in srgb, ${accent2} 60%, transparent), 0 6px 0 rgba(0,0,0,.4)` }}>{o.text}</div>
        {o.sub && <div style={{ fontFamily: body, fontWeight: 600, fontSize: 52, color: "#fff", marginTop: 10,
          textShadow: "0 0 20px #000, 0 3px 0 rgba(0,0,0,.6)" }}>{o.sub}</div>}
      </div>}
    </>
  );
};

const List: React.FC<{ o: Extract<Overlay, { type: "list" }>; sc: Scene }> = ({ o, sc }) => {
  const t = useCurrentFrame() / FPS;
  const { display, accent } = useTheme();
  return (
    <div style={{ position: "absolute", top: 240, left: 60, right: 60, display: "grid",
      gridTemplateColumns: o.items.length > 3 ? "1fr 1fr" : "1fr", gap: 26 }}>
      {o.items.map((n, i) => {
        const at = wordTime(sc, n, 0.3 + i * 0.5);
        const p = interpolate(t, [at - 0.05, at + 0.35], [0, 1], { ...clamp, easing: ez });
        return <div key={n} style={{ opacity: p, transform: `translateY(${(1 - p) * 40}px) scale(${0.85 + p * 0.15})`,
          fontFamily: display, fontSize: o.size ?? 84, color: accent, textAlign: "center", padding: "18px 0",
          border: `2px solid color-mix(in srgb, ${accent} ${60 * p}%, transparent)`, borderRadius: 20, background: "rgba(0,0,0,.45)",
          textShadow: `0 0 24px color-mix(in srgb, ${accent} 80%, transparent)` }}>{n}</div>;
      })}
    </div>
  );
};

const Counter: React.FC<{ o: Extract<Overlay, { type: "counter" }> }> = ({ o }) => {
  const t = useCurrentFrame() / FPS;
  const { body, accent, accent2 } = useTheme();
  const p = interpolate(t, [0.1, 1.4], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  return (
    <div style={{ position: "absolute", top: 250, left: 0, right: 0, textAlign: "center", opacity: interpolate(t, [0, 0.3], [0, 1], clamp) }}>
      <div style={{ fontFamily: body, fontWeight: 800, fontSize: 170, color: accent, lineHeight: 1,
        textShadow: `0 0 40px color-mix(in srgb, ${accent2} 80%, transparent), 0 8px 0 rgba(0,0,0,.5)` }}>
        {o.prefix ?? ""}{Math.round(o.to * p).toLocaleString(o.locale ?? "en-US")}{o.suffix ?? ""}</div>
      {o.label && <div style={{ fontFamily: body, fontWeight: 600, fontSize: 50, color: "#fff", textShadow: "0 0 20px #000" }}>{o.label}</div>}
    </div>
  );
};

const CTA: React.FC<{ o: Extract<Overlay, { type: "cta" }>; sc: Scene }> = ({ o, sc }) => {
  const t = useCurrentFrame() / FPS;
  const { body, display, accent, accent2 } = useTheme();
  const at = wordTime(sc, o.atWord, Math.max(0, sc.words[sc.words.length - 1].s - 0.6));
  const b = interpolate(t, [at - 0.1, at + 0.4], [0, 1], { ...clamp, easing: Easing.out(Easing.back(2)) });
  const pulse = 1 + (t > at + 0.5 ? Math.max(0, Math.sin((t - at) * 6)) * 0.05 : 0);
  const sym = interpolate(t, [0, 1.2], [0, 1], { ...clamp, easing: ez });
  const ring = "radial-gradient(circle, transparent 58%, #000 60%, #000 64%, transparent 66%)";
  return (
    <>
      {o.symbol && <div style={{ position: "absolute", top: 230, left: 0, right: 0, display: "flex", justifyContent: "center", opacity: sym }}>
        <div style={{ position: "relative", width: 380, height: 380, display: "grid", placeItems: "center" }}>
          <div style={{ position: "absolute", inset: 0, borderRadius: "50%", transform: `rotate(${t * 8}deg)`, maskImage: ring, WebkitMaskImage: ring,
            background: `conic-gradient(from 0deg, transparent, ${accent}, transparent 30%, ${accent} 60%, transparent 80%)` }} />
          <div style={{ fontFamily: display, fontSize: 250, color: accent, transform: `scale(${0.8 + sym * 0.2})`,
            textShadow: `0 0 40px ${accent}, 0 0 120px color-mix(in srgb, ${accent2} 80%, transparent)` }}>{o.symbol}</div>
        </div>
      </div>}
      {/* default top 1280: the button + note end ~1480, clear of the bottom ~20% (y > 1536) where platform UI sits */}
      <div style={{ position: "absolute", top: o.top ?? 1280, left: 90, right: 150, display: "flex", flexDirection: "column", alignItems: "center", gap: 18 }}>
        <div style={{ transform: `scale(${b * pulse})`, opacity: b, display: "flex", alignItems: "center", gap: 18,
          background: `linear-gradient(135deg, ${accent2}, color-mix(in srgb, ${accent2} 70%, #000))`, color: "#fff", fontFamily: body, fontWeight: 800, fontSize: 66,
          padding: "18px 56px", borderRadius: 999, boxShadow: `0 0 50px color-mix(in srgb, ${accent2} 75%, transparent), 0 10px 0 rgba(0,0,0,.35)` }}>
          <span style={{ fontSize: 60 }}>＋</span> {o.button ?? "Follow"}
        </div>
        {o.note && <div style={{ opacity: b, fontFamily: body, fontWeight: 600, fontSize: 44, color: "#fff", textShadow: "0 0 18px #000" }}>{o.note}</div>}
      </div>
    </>
  );
};

const SceneText: React.FC<{ s: StoryScene; sc: Scene; skipHook?: boolean }> = ({ s, sc, skipHook }) => {
  const t = useCurrentFrame() / FPS;
  const o = s.overlay;
  const ctaAt = o?.type === "cta" ? wordTime(sc, o.atWord, Infinity) - 0.1 : Infinity;
  const showCaptions = s.captions !== false && t < ctaAt;
  return (
    <>
      {o?.type === "hook" && !skipHook && <Hook o={o} sc={sc} />}
      {o?.type === "glow" && <Glow o={o} sc={sc} />}
      {o?.type === "list" && <List o={o} sc={sc} />}
      {o?.type === "counter" && <Counter o={o} />}
      {o?.type === "cta" && <CTA o={o} sc={sc} />}
      {showCaptions && <Captions sc={sc} />}
    </>
  );
};

const SceneLayer: React.FC<{ s: StoryScene; sc: Scene; idx: number }> = ({ s, sc, idx }) => {
  const f = useCurrentFrame();
  const fadeIn = idx === 0 ? 1 : interpolate(f, [0, XF * FPS], [0, 1], clamp);
  // no flash on scene 0 so frame 0 is a clean cover; later cuts get a soft flash
  const flash = idx === 0 ? 0 : interpolate(f, [0, 3, 10], [0, 0.35, 0], clamp);
  return (
    <AbsoluteFill style={{ opacity: fadeIn }}>
      <SceneImage s={s} sc={sc} />
      <Fx s={s} />
      <Grade />
      {/* scene 0: the hook headline is visible from frame 0 (cover); its word timing is shifted by sc.start.
          Everything else (captions, other overlays) starts with the narration. */}
      {idx === 0 && s.overlay?.type === "hook" && <Hook o={s.overlay} sc={sc} offset={sc.start} />}
      <Sequence from={idx === 0 ? Math.round(sc.start * FPS) : 0} layout="none">
        <SceneText s={s} sc={sc} skipHook={idx === 0} />
      </Sequence>
      <AbsoluteFill style={{ background: "#fff8e0", opacity: flash, mixBlendMode: "screen" }} />
    </AbsoluteFill>
  );
};

const Progress: React.FC<{ total: number }> = ({ total }) => {
  const f = useCurrentFrame();
  const { accent, accent2 } = useTheme();
  return <div style={{ position: "absolute", top: 0, left: 0, height: 8, width: (f / total) * W,
    background: `linear-gradient(90deg, ${accent2}, ${accent})`, boxShadow: `0 0 14px ${accent2}` }} />;
};

// Languages whose scripts do not put spaces between words (caption chunks are joined with no gap) / run right-to-left.
const lang = (story: Props["story"]) => (story.language ?? "").toLowerCase().split(/[-_]/)[0];
const NO_SPACE = new Set(["ja", "zh", "th"]);
const RTL = new Set(["ar", "he", "fa", "ur"]);

// Translucent guide for platform UI: bottom ~20% (username/caption), right-edge buttons, top bar.
const SafeZoneGuide: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: H * 0.2, background: "rgba(255,0,60,.28)", borderTop: "3px dashed #ff3b6b" }} />
    <div style={{ position: "absolute", top: 0, right: 0, width: 150, bottom: H * 0.2, background: "rgba(255,200,0,.22)", borderLeft: "3px dashed #ffc800" }} />
    <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: 220, background: "rgba(0,160,255,.18)", borderBottom: "3px dashed #00a0ff" }} />
  </AbsoluteFill>
);

const Short: React.FC<Props> = ({ story, timeline }) => {
  const theme: Theme = {
    body: font(story.style?.bodyFont, "Inter"),
    display: font(story.style?.displayFont, "PlayfairDisplay"),
    accent: story.style?.accent ?? "#FFD166",
    accent2: story.style?.accent2 ?? "#EF476F",
    slug: story.slug,
    capTop: story.style?.captionTop ?? 1180,
    capSize: story.style?.captionSize ?? 96,
    grain: story.style?.grain ?? 0.11,
    vignette: story.style?.vignette ?? 0.75,
    leak: story.style?.lightLeak ?? true,
    capGap: NO_SPACE.has(lang(story)) ? 0 : 22,
    rtl: RTL.has(lang(story)),
    safeGuide: story.style?.safeZoneGuide ?? false,
  };
  const total = Math.ceil(timeline.total * FPS);
  const byKey = new Map(story.scenes.map((s) => [s.key, s]));
  const sceneFor = (key: string): StoryScene => {
    const s = byKey.get(key);
    if (!s) throw new Error(`timeline scene "${key}" is not in the story; story changed since last \`voice\`, rerun voice`);
    return s;
  };
  return (
    <ThemeCtx.Provider value={theme}>
      <AbsoluteFill style={{ background: "#000", direction: theme.rtl ? "rtl" : "ltr" }}>
        {timeline.scenes.map((sc, i) => {
          const from = i === 0 ? 0 : Math.round(sc.start * FPS);
          const dur = Math.round((sc.len + (i === 0 ? sc.start : 0) + XF) * FPS);
          return <Sequence key={sc.key} from={from} durationInFrames={Math.max(1, Math.min(dur, total - from))}>
            <SceneLayer s={sceneFor(sc.key)} sc={sc} idx={i} />
          </Sequence>;
        })}
        {timeline.scenes.map((sc) => (
          <Sequence key={`vo-${sc.key}`} from={Math.round(sc.start * FPS)}>
            <Audio src={staticFile(`${story.slug}/${sc.audio ?? `vo/${sc.key}.mp3`}`)} />
          </Sequence>
        ))}
        {story.music?.style !== "off" && <Audio src={staticFile(`${story.slug}/music.wav`)} volume={story.music?.volume ?? 0.42} />}
        <Progress total={total} />
        {theme.safeGuide && <SafeZoneGuide />}
      </AbsoluteFill>
    </ThemeCtx.Provider>
  );
};

const calc: CalculateMetadataFunction<Props> = ({ props }) => ({
  durationInFrames: Math.max(1, Math.ceil(props.timeline.total * FPS)),
});

export const Root: React.FC = () => (
  <Composition id="Short" component={Short} fps={FPS} width={W} height={H} durationInFrames={300}
    defaultProps={{ story: { slug: "", voice: { name: "" }, scenes: [] }, timeline: { total: 10, scenes: [] } } as Props}
    calculateMetadata={calc} />
);
