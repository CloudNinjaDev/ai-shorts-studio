# Render shorts without installing Node/Python/Chrome on your machine.
#   docker build -t ai-shorts-studio .
#   docker run --rm -v "$PWD/stories:/app/stories" -v "$PWD/out:/app/out" ai-shorts-studio \
#     python3 pipeline/studio.py all stories/my-video.json --images placeholder
# (edge-tts needs outbound network; Codex image generation is not available inside the image, bring PNGs or use placeholder.)
FROM node:20-bookworm

# Chrome Headless Shell runtime libraries used by Remotion
RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-venv python3-pip ca-certificates \
      libnss3 libdbus-1-3 libatk1.0-0 libatk-bridge2.0-0 libgbm1 libasound2 libxrandr2 libxkbcommon0 \
      libxfixes3 libxcomposite1 libxdamage1 libcups2 libpango-1.0-0 libcairo2 libxshmfence1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY video/package.json video/package-lock.json video/
RUN npm ci --prefix video --no-fund --no-audit
COPY pipeline/requirements.txt pipeline/requirements.txt
RUN python3 -m venv .venv && .venv/bin/pip install --no-cache-dir -r pipeline/requirements.txt
COPY . .
# Download the headless browser at build time so renders work offline
RUN cd video && npx remotion browser ensure
ENV PATH="/app/.venv/bin:${PATH}"
CMD ["python", "pipeline/studio.py", "--help"]
