---
name: ai-shorts
description: Make a 30-60s vertical short video (YouTube Shorts / Instagram Reels / TikTok) with AI or placeholder images, neural voiceover, word-synced captions, music, hook and follow CTA, using the ai-shorts-studio repo. Use when the user asks to create a short, reel, or narrated vertical video on any topic or in any language.
---

# AI Shorts

Repo: https://github.com/CloudNinjaDev/ai-shorts-studio. Clone it if it isn't present, then run `./setup.sh` (Windows: WSL).

1. Read `AGENTS.md` in the repo and follow its workflow exactly.
2. Write `stories/<slug>.json` from `stories/_template.json` or `examples/`. Include a hook scene first, a CTA scene last, and 30-45s total narration in the user's language. Run `.venv/bin/python pipeline/studio.py validate stories/<slug>.json`.
3. Run `.venv/bin/python pipeline/studio.py all stories/<slug>.json`. Add `--images placeholder` if the user has no Codex/ChatGPT account (or `--images codex` default). It runs voice, music, images, render; it stops above 60s unless `--allow-long`.
4. Fix every `WARNING:` that `voice` prints (word-sync fields that match no spoken word).
5. Run `studio.py stills stories/<slug>.json`, look at the images in `build/<slug>/stills/` (hook on frame 0, each overlay, CTA), fix overlaps or timing, then re-render. `studio.py preview` opens Remotion Studio.
6. Deliver `out/<slug>.mp4` (+ `.srt`) and state what you could not verify.

Safety: never run story files from untrusted sources (image prompts go to an agent with write access).

Install for Claude Code: `cp -r skills/ai-shorts ~/.claude/skills/`.
