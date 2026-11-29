export type Word = { w: string; s: number; e: number };
export type Scene = { key: string; start: number; len: number; words: Word[]; hash?: string; audio?: string };
export type Timeline = { total: number; scenes: Scene[] };

export type Overlay =
  | { type: "hook"; title: string; highlight?: string; badge?: string; subtitle?: string; subtitleAtWord?: string; size?: number }
  | { type: "glow"; text: string; sub?: string; atWord?: string; at?: number; size?: number; top?: number; flash?: boolean }
  | { type: "list"; items: string[]; size?: number }
  | { type: "counter"; to: number; label?: string; prefix?: string; suffix?: string; locale?: string }
  | { type: "cta"; button?: string; note?: string; symbol?: string; atWord?: string; top?: number };

export type Fx = "fire" | "embers" | "dust" | "stars" | "sparkles" | "snow";

export type StoryScene = {
  key: string;
  text: string;
  image?: string;
  camera?: { from?: number; to?: number; panX?: number; panY?: number; origin?: string };
  fx?: Fx[];
  captions?: boolean;
  impactWord?: string;
  overlay?: Overlay;
};

export type Story = {
  slug: string;
  title?: string;
  language?: string;
  voice: { name: string; rate?: string; pitch?: string };
  style?: {
    bodyFont?: string; displayFont?: string; accent?: string; accent2?: string;
    captionTop?: number; captionSize?: number; grain?: number; vignette?: number; lightLeak?: boolean;
    safeZoneGuide?: boolean;
  };
  music?: { style?: "ambient" | "drone" | "none" | "off"; rootHz?: number; volume?: number; duck?: boolean };
  imageStyle?: string;
  scenes: StoryScene[];
};

export type Props = { story: Story; timeline: Timeline };
