// Word matching shared in spirit with pipeline/words.py. Keep the two in sync:
// same punctuation set, same case folding, same phrase algorithm.
import type { Scene } from "./types";

const PUNCT = /[!?.,।॥…—–:;"'“”‘’]/g;

export const normWord = (s: string): string => s.replace(PUNCT, "").trim().toLowerCase();

const tokens = (phrase: string): string[] =>
  phrase.split(/\s+/).map(normWord).filter((t) => t.length > 0);

/**
 * Index of the first spoken word where `phrase` starts, or -1.
 * Matches a consecutive run of words whose normalized concatenation equals the
 * normalized phrase (spaces ignored, so it also works for ja/zh/th where the
 * TTS word chunks do not map 1:1 to spaces).
 */
export const findPhraseIndex = (scene: Scene, phrase: string): number => {
  const target = tokens(phrase).join("");
  if (!target) return -1;
  const norm = scene.words.map((w) => normWord(w.w));
  for (let i = 0; i < norm.length; i++) {
    if (!norm[i]) continue; // punctuation-only chunk (e.g. a dash) is never a phrase start
    let acc = "";
    for (let j = i; j < norm.length; j++) {
      acc += norm[j];
      if (acc === target) return i;
      if (!target.startsWith(acc)) break;
    }
  }
  return -1;
};

/** Start time (s, relative to scene narration start) of the phrase, else `fallback`. */
export const wordTime = (sc: Scene, phrase: string | undefined, fallback = 0): number => {
  if (!phrase) return fallback;
  const i = findPhraseIndex(sc, phrase);
  return i < 0 ? fallback : sc.words[i].s;
};
