---
name: ai-shorts
description: Make a 30-60s vertical short video (YouTube Shorts / Instagram Reels / TikTok) with AI images, neural voiceover, word-synced captions, music, hook and follow CTA, using the ai-shorts-studio repo. Use when the user asks to create a short, reel, or narrated vertical video on any topic or in any language.
---

# AI Shorts

Repo: https://github.com/CloudNinjaDev/ai-shorts-studio. Clone it if it isn't present, then run `./setup.sh`.

1. Read `AGENTS.md` in the repo and follow its workflow exactly.
2. Write `stories/<slug>.json` from `stories/_template.json`. Include a hook scene first, a CTA scene last, and 30–45s total narration in the user's language.
3. Run `.venv/bin/python pipeline/studio.py all stories/<slug>.json`.
4. Render 4–6 stills at key frames and look at them. Fix overlaps or timing, then re-render.
5. Deliver `out/<slug>.mp4` and state what you could not verify.

Install for Claude Code: `cp -r skills/ai-shorts ~/.claude/skills/`.
