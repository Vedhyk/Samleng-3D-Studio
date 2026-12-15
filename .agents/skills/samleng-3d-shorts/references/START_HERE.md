# Start Here — New Viral 3D Video Checklist

Follow this exact sequence before writing any Blender Python or episode JSON for a new video.

1. **Start per-video tracking (`ADAPTIVE.md`):**
   Initialize tracking and adaptive effort via `video_run.py` before planning (skip only for advice, pitches alone, or skill maintenance).
2. **Research demand & competitor gap (`trend_research.py`):**
   Run `.venv/bin/python scripts/shorts_3d/trend_research.py --geo US --query "how <topic> works"` to check Google Trends RSS and YouTube search phrasing. Pick a topic with real demand, a clear 3D cutaway gap, and credible sources (`ENGINEERING_STORIES.md`).
3. **Complete Creative Director brief (`CREATIVE_DIRECTOR.md`):**
   Compare 3+ concepts and answer all 7 required questions (`curiosity`, `visual_hook`, `hidden_mechanism`, `visual_proof`, `creative_differentiation`, `payoff`, `weakest_shot`), plus `trend_signal` and `sources`, under top-level `creative_brief`.
4. **Reuse existing modules (`COMPONENT_LIBRARY.md`):**
   Import existing `cinematography/`, `materials/`, `environments/`, `geometry/`, `review/`, `episode_audio.py`, `episode_finish.py`, `platform_safe_zones.py`, and `characters.py` helpers instead of duplicating code. Keep every new source file at 300 lines or fewer.
5. **Audit the script before rendering (`audit_script.py`):**
   Run `.venv/bin/python scripts/shorts_3d/audit_script.py --plan <plan.json>` to verify the opening hook (`<= 3s`), pivot cadence, concrete numbers, WPM (`120–185`), and zero AI tells.
6. **Iterate, review, and export (`RUN_PRODUCT.md` & `SHOT_CHECKS.md`):**
   Run `run_product.py <plan.json> --draft` -> `--preview --brief` -> visibility check (`check_visibility.py`) -> inspect sheets & audio -> `--review` -> `--critic --brief` -> final `run_product.py <plan.json> --brief`.
