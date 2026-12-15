# Samleng 3D Studio agent notes

Independent project. Never import from or write into `Samleng AI Studio` (`../Khmer app`).

- Blender work: read `.agents/skills/samleng-3d-shorts/SKILL.md` and `.agents/rules/blender-shorts.md` first. New source files stay at 300 lines or fewer.
- Bug fixes: read `MEMORY.md`, `scripts/shorts_3d/quality_memory/known_failures.json`, and `scripts/shorts_3d/quality_memory/verified_fixes.json` before debugging, and record verified fixes afterward.
- New viral 3D videos: follow `.agents/skills/samleng-3d-shorts/references/START_HERE.md` (`video_run.py` tracking, `trend_research.py`, `creative_brief`, `audit_script.py --plan`), then run `scripts/shorts_3d/run_product.py` (`--draft` -> `--preview` -> `--review` -> `--critic` -> final).
- Services run locally: 9router-go on 20129 (`runtime/9router`), Edge TTS sidecar on 18766. See README.
- Scratch and renders go in `tmp/`; finished videos in `promo-video/export/`.
- Verify with `npm run doctor`, `npm test`, and `.venv/bin/python -m unittest discover -s scripts/shorts_3d -p 'test_*.py'`.
