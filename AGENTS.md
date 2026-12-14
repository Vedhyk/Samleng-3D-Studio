# Samleng 3D Studio agent notes

Independent project. Never import from or write into `Samleng AI Studio` (`../Khmer app`).

- Blender work: read `.agents/skills/samleng-3d-shorts/SKILL.md` and `.agents/rules/blender-shorts.md` first. New source files stay at 300 lines or fewer.
- Run products with `scripts/shorts_3d/run_product.py` (own manifest). Inspect a moving preview and contact sheets before a final render.
- Services run locally: 9router-go on 20129 (`runtime/9router`), Edge TTS sidecar on 18766. See README.
- Scratch and renders go in `tmp/`; finished videos in `promo-video/export/`.
- Verify with `npm run doctor` and `npm test`.
