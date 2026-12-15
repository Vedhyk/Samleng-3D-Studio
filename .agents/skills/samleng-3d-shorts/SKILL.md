---
name: samleng-3d-shorts
description: Choose topics, build and review Blender engineering shorts with adaptive effort and per-video usage tracking. Covers stories about surprising structures, infrastructure, vehicle experiments and product cutaways. Also handles pool and cabin builds.
---

# Samleng 3D Shorts

> **START HERE:** For any new viral 3D video request, read [Start Here](references/START_HERE.md) first and follow steps 1–6 in order.

## Adaptive production

For every requested video or revision, start [per-video tracking and adaptive effort](references/ADAPTIVE.md) before planning. Act as coordinator and delegate scoped stages through `video_run.py` automatically unless the user restricts delegation or effort. Follow the selected production profile and complete its review gates. Close the run and link the report with the video. Skip tracking for advice, pitches alone and skill maintenance.

If assigned a single production stage or `SAMLENG_VIDEO_WORKER=1`, perform only that stage, without starting another run or delegating.

## Choose the story before the scene

For **random viral topic**, surprise me, or any open-ended engineering short, start with [Engineering stories](references/ENGINEERING_STORIES.md). Choose an extraordinary, visually provable situation before designing a mechanism. Use the same direction for named infrastructure, architecture and vehicle experiments. A request for ideas ends at pitches. A request for a finished video continues autonomously through delivery.

Preserve explicit subjects, styles and runtimes. Use the product profile for a requested device demonstration, Complete Builds V2 for pool and A-frame builds, and the classic profile only for legacy reproductions. The app's Random button under Complete Builds is separate from open-ended topic selection.

## New Blender explainers

Read [Creative Director](references/CREATIVE_DIRECTOR.md) and [Product direction](references/PRODUCT_DIRECTION.md) once for planning. Consult [components](references/COMPONENT_LIBRARY.md) as needed, [runner](references/RUN_PRODUCT.md) at production and [delivery](references/VIRAL_SCRIPT_AND_PIPELINE.md) at export. Load only the active profile.

Use `run_product.py PLAN --draft` to catch framing mistakes early. Reuse clean pictures for eligible postproduction edits and use `--brief` for long runs. Keep full logs on disk, read only failing sections and inspect each review sheet once at phone size before zooming into critical frames. Wait for worker completion instead of polling per frame. Preserve full-rate preview, sound review, motion checks and final quality.

Keep each new source file within 300 lines. The episode can have any number of modules and review passes. If a shot needs more work, extract components and improve it. Do not cap geometry, lighting, animation, effects or revisions to fit one file.

Run the product workflow for the actual subject (`run_product.py`). Inspect the encoded preview, correct defects, and record evidence-backed observations (`--review` + `--critic`) before final export. A successful script audit alone never approves a scene. The agent does the review. No user approval is required for ordinary rerenders. Keep the archived V3 rice cooker out of new publishing work. Its oil claim was unsupported.

For a moving camera, crowded scene or cutaway, use [shot checks](references/SHOT_CHECKS.md) before the full preview. Identify the object that must stay visible and check the entire critical interval with [check_visibility.py](scripts/check_visibility.py) or an equivalent builder assertion. Repeat after blocking or camera changes. Listen to the decoded mix and verify any editable scene you deliver as described in the same guide.

### Shared production and review

- Give each subject a distinct `production.environment_theme`, palette, lighting and props. Use the Rice Cooker V4 render as a reference for material detail and readable contact.
- Engineering stories typically run **60–90 seconds** when the story earns it. For a standalone product demonstration, retain the **45–54 second** default with a tactile opening, exterior interaction, labeled cutaway, active physics and a comparison. Fit either edit to the action and speech.
- Both profiles use V5 gates. Require top-level `creative_brief` (seven questions and at least three concepts), `<plan>.motion.json`, `motion_probe.py`, decoded `roiDelta >= 1.0`, evidence-backed `--review` and a separate `--critic` run with a PASS verdict.

## Complete Builds V2 — default for pool and A-frame episodes

Use **Tools → 3D Shorts → Random → Create With All**. Manual selection uses the same pipeline. Each 40-second movie starts with the problem or completed result, returns to the bare site, shows all construction stages, then closes on a shot that continues at frame one. Keep the classic package exporter available under Advanced tools.

- Read [Complete builds](references/COMPLETE_BUILDS.md) before adding a subject or changing scene timing. Use the approved local Blender worlds, neural `edge_tts` (`en-US-AndrewNeural`, `rate=+0%`) with offline macOS `Daniel` fallback, project effects and the cleared project music track for this workflow.

Use [Classic pool](references/CLASSIC_POOL.md) only for historical reproductions.
