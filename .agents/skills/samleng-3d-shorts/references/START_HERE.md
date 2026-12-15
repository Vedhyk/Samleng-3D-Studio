# Start Here — New Viral 3D Video Checklist

Follow this exact sequence before writing any Blender Python or episode JSON for a new video.

1. **Start per-video tracking (`ADAPTIVE.md`):**
   Initialize tracking and adaptive effort via `video_run.py` before planning (skip only for advice, pitches alone, or skill maintenance).
2. **Research demand & competitor gap (`trend_research.py`):**
   For new engineering and product shorts, choose one viewer from `core/video/audiences.json` before choosing a topic. Name the familiar action, surprising question, likely belief and visible proof. Treat these as hypotheses until audience data exists.
   Run `.venv/bin/python scripts/shorts_3d/trend_research.py --geo US --query "how <topic> works"` to check Google Trends RSS and YouTube search phrasing. Pick a topic with real demand, a clear 3D cutaway gap, and credible sources (`ENGINEERING_STORIES.md`).
3. **Complete Creative Director brief (`CREATIVE_DIRECTOR.md`):**
   Include a top-level `audience` object using `scripts/shorts_3d/volt.audience.json` as the example. Compare five opening lines with five distinct silent actions. Set `selected` from 0 to 4. The planner uses this line and picture before measuring speech. For longer lines supply optional `cards` as a list of strings in the selected hook. Build the selected action in Blender and verify it in the muted preview. Review the generated kit’s `audience.md` against the actual proof frame.
   Compare 3+ concepts and answer all 7 required questions (`curiosity`, `visual_hook`, `hidden_mechanism`, `visual_proof`, `creative_differentiation`, `payoff`, `weakest_shot`), plus `trend_signal` and `sources`, under top-level `creative_brief`.
4. **Reuse existing modules (`COMPONENT_LIBRARY.md`):**
   Select relevant features from the [Phase 1–7 guide](../../../../scripts/shorts_3d/BLENDER_PIPELINE.md#phase-17-integration). For character dialogue use `voices.story.json` as a reference for cast, per-shot speaker, rates and personality. Preserve one speaker per take and compile with speech planning. Use the matching visibility, stereo and character checks for supported scenes.
   Import existing `cinematography/`, `materials/`, `environments/`, `geometry/`, `review/`, `episode_audio.py`, `episode_finish.py`, `platform_safe_zones.py`, and `characters.py` helpers instead of duplicating code. Keep every new source file at 300 lines or fewer.
   For Blender opening comparisons, use the [three-shot review workflow](../../../../scripts/shorts_3d/BLENDER_PIPELINE.md#compare-three-opening-shots). Adapt the shot builder to the subject and review all three clips muted. Carry the chosen hook into speech planning. Keep the opening study separate from the full episode.
5. **Measure speech and audit the script before rendering:**
   For new engineering and product episodes use [Speech-first planning](SPEECH_FIRST.md). Write protected story segments, schedule the animated outro and run `run_product.py SOURCE.story.json --plan-speech PLAN.json`. Use the compiled plan in all subsequent commands.
   Run `.venv/bin/python scripts/shorts_3d/audit_script.py --plan <plan.json>` to verify the opening hook (`<= 3s`), pivot cadence, concrete numbers, WPM (`120–185`), and zero AI tells.
6. **Iterate, review, and export (`RUN_PRODUCT.md` & `SHOT_CHECKS.md`):**
   Run `run_product.py <plan.json> --draft` -> `--preview --brief` -> visibility check (`check_visibility.py`) -> inspect sheets & audio -> `--review` -> `--critic --brief` -> final `run_product.py <plan.json> --brief`.
