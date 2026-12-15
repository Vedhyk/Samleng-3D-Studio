# Samleng 3D Studio

Independent Blender 3D explainer-shorts studio, split out of Samleng AI Studio. It shares no ports, data or processes with the original app.

## Quick start

For Blender work, see the [Phase 1–7 pipeline guide](scripts/shorts_3d/BLENDER_PIPELINE.md). Run `npm run blender:check` after setup to check the reference scenes without generating a video. Use `npm run blender:check -- --exports` on the production machine to also verify five existing movies against their local timing and motion evidence.

```bash
npm install
npm run setup:py     # only if .venv is missing
npm run doctor       # checks Blender, ffmpeg, sidecars and assets
npm run dev          # http://127.0.0.1:5183
```

## Services (all local to this folder)

| Service | Where | Port | Notes |
|---|---|---|---|
| 9router-go (LLM router) | `bin/9router-go`, data in `runtime/9router/` | 20129 | Auto-started by the server on first AI request. Override with `S3D_NINEROUTER_PORT`, `S3D_NINEROUTER_HOME`, `S3D_NINEROUTER_BIN`. |
| Edge TTS Go sidecar | `server/go-edge-tts/` (binary `bin/edge-tts-sidecar`) | 18766 | Auto-started by `scripts/pipeline/edge_go_client.py`. Override with `EDGE_TTS_GO_URL`. |
| gemini-web2api-go (optional) | `bin/gemini-web2api-go` | 20131 | Only used if the gemini-web provider is selected. |

Ports differ from Samleng AI Studio (20128 / 18765 / 20130), so both apps can run side by side.

## Layout

- `scripts/shorts_3d/` Blender pipeline (scenes, products, audit, quality memory)
- `server/features/shorts-generator/` API routes; `server/studioApiPlugin.js` Vite plugin that mounts them
- `src/features/shorts-generator/` React UI
- `core/video/` episode scripts and blueprint
- `assets/lowpoly-library/`, `tmp/pbr_assets/`, `promo-video/assets-library/sfx/` inputs
- `promo-video/export/` finished videos
- `.agents/` skill and rules for the 3D workflow

## Secrets

`.env.local` and `runtime/9router/` hold copies of API keys and OAuth sessions from the original app. Both are gitignored. Re-authenticate or replace them here if you want separate accounts.

Requires: Node 22+, Python 3.12+, Blender 5.x (`blender` on PATH), ffmpeg with libass and libx264.
