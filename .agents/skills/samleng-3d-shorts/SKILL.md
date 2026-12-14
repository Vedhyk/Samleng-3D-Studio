---
name: samleng-3d-shorts
description: Build and audit Blender engineering explainers, product cutaways, pool and cabin shorts. Use frame-driven mechanisms, synchronized speech and effects, visual evidence and measured delivery checks.
---

# Samleng 3D Shorts

Choose the workflow by subject. Product mechanisms use V4. Pool and cabin builds use Complete Builds V2. Keep the classic profile for existing architecture projects. The sections below each profile apply only to that profile.

## New Blender explainers

Start with [Creative Director Gate](references/CREATIVE_DIRECTOR.md) and [Product direction and review](references/PRODUCT_DIRECTION.md), then use [the component library](references/COMPONENT_LIBRARY.md) and [shared product runner](references/RUN_PRODUCT.md). Check [delivery criteria](references/VIRAL_SCRIPT_AND_PIPELINE.md). The workflow uses Blender 5.3, FFmpeg with libass, Python with NumPy, Pillow and edge-tts, plus declared local assets.

Keep each new source file within 300 lines. The episode can have any number of modules and review passes. If a shot needs more work, extract components and improve it. Do not cap geometry, lighting, animation, effects or revisions to fit one file.

Run the product workflow for the actual subject (`run_product.py`). Inspect the encoded preview, correct defects, and record evidence-backed observations (`--review` + `--critic`) before final export. A successful script audit alone never approves a scene. The agent does the review. No user approval is required for ordinary rerenders. Keep the archived V3 rice cooker out of new publishing work. Its oil claim was unsupported.

### V5 Visual & Engineering Benchmark (Rice Cooker V4 Standard)
Every new product mechanism explainer MUST target the proven **Rice Cooker V4** visual bar (`rice-cooker-v4-54s.mp4`) plus **V5 automated gates**:
1. **Unique Environment per Video (Zero Cloned Backgrounds):** Every subject MUST have its own distinct `environment_theme`, palette, lighting mood, and props (e.g., Home Kitchen for Rice Cooker, Espresso Cafe Bar for Coffee Machine, Industrial Workshop for Gearbox) — never reuse another episode's background verbatim.
2. **Storytelling Arc (`45–54s`):** Open with a muted 1-second tactile hook -> exterior interaction -> labeled internal cutaway (`FERRITE`, `9 BAR`, etc.) -> active physics/fluid flow -> A vs B comparison payoff at the end.
3. **V5 Mandatory Gates:** `creative_brief` (7 questions + 3 concepts), `<plan>.motion.json` (`motion_probe.py` + `roiDelta >= 1.0`), evidence-backed `--review`, and `visual_critic.py` (`PASS`).

## Complete Builds V2 — default for pool and A-frame episodes

Use **Tools → 3D Shorts → Random → Create With All**. Manual selection uses the same pipeline. Each 40-second movie starts with the problem or completed result, returns to the bare site, shows all construction stages, then closes on a shot that continues at frame one. Keep the classic package exporter available under Advanced tools.

- Read [Complete builds](references/COMPLETE_BUILDS.md) before adding a subject or changing scene timing. Use the approved local Blender worlds, neural `edge_tts` (`en-US-AndrewNeural`, `rate=+0%`) with offline macOS `Daniel` fallback, project effects and the cleared project music track for this workflow.
## Classic 50-second profile

This section documents the previous benchmark. It applies only to the legacy workflow. V2 timings, audio levels and captions take precedence for complete builds.

For historical pool reproduction only, use the following visual, narrative, motion, and audio settings so every new video matches the proven benchmark ([luxury-pool-cutaway-50s-full.mp4](../../../promo-video/export/luxury-pool-cutaway-50s-full.mp4)):

1. **One Unified Photoreal 3D World (Zero Frankenstein Mixing):**
   - Render 100% in local **Blender 5.3.1 EEVEE Next** (`1080x1920`, `30 fps`, `20` TAA samples, `use_gtao = True`, `use_raytracing = True`, `AgX - Punchy`, `36mm` lens, `f/4.5` shallow DoF).
   - **Never** mix AI stills, untextured primitive cubes, low-poly mannequins, or 2D face cutouts in the same video.
2. **Real CC0 Poly Haven PBR + HDRI Sky (`scripts/shorts_3d/pool_materials.py`):**
   - Always use real albedo (`diff`), normal (`nor_gl`), and roughness (`rough`) maps from `tmp/pbr_assets/` with `BOX` projection (`projection_blend = 0.25`) so zero textures stretch.
   - Always light with a real Poly Haven HDRI sky (`tmp/pbr_assets/sky.exr`) + directional `SUN` light that warms smoothly into **golden hour** on Beat 6 while accent LEDs ignite.
   - Always ground the cutaway diorama with layered earth strata (`bedrock` -> `clay` -> `soil` -> emerald `grass`) and real environmental context (fence, trees, patio/props).
3. **Mandatory 6-Beat Engineering Problem -> Fix Arc (`45–55s`):**
   - **Title:** `<60` chars, Title Case, zero emojis. Rotate across: `How a [Plain] Becomes a [Huge]`, `Why Old [Thing] Used to [Fail]`, `Never [Mistake] When [Action]`.
   - **Beat 1 (`0–13%`, Hook):** Frame 1 opens mid-action (zero logo/intro). Show the naive start and its physical failure (e.g., muddy water draining into bare dirt).
   - **Beat 2 (`13–31%`, Foundation):** Structural stabilization (gravel drainage bed, criss-cross steel rebar, framing).
   - **Beat 3 (`31–50%`, Shell & Hidden Mechanism):** Poured concrete/structural walls + bright color-coded cutaway internals (orange intake, blue return pipes, pump/chamber).
   - **Beat 4 (`50–70%`, Architectural Finish):** Waterproofing, mosaic tiles, white coping, cedar wood decking, angled furniture/props, and crystal-clear front cutaway glass.
   - **Beat 5 (`70–87%`, Active Physics / Flow):** Animated rippling translucent liquid filling the basin + glowing circulation pulses moving through the hidden cutaway pipes.
   - **Beat 6 (`87–100%`, Golden-Hour Reveal):** Sun drops to golden hour, underwater/accent LEDs ignite, and the camera sweeps into a hero orbit. Zero CTA.
4. **Audio & Captions (`scripts/shorts_3d/build_full_50s_audio.py`, `scripts/shorts_3d/finish_3d_short.mjs`):**
   - **Narration:** `2.7–3.0 WPS`, locked to exact beat durations via `atempo` + trailing breath pad (`0.0s` drift). English: `en-US-AndrewNeural` (`-6%`). Khmer: `km-KH-PisethNeural` with mandatory `normalizeKhmer()` from `src/lib/khmerNormalizer.js`.
   - **Mix:** 3 layers — dry VO (`0 dB`), continuous upbeat BGM (`volume=0.13`, fade-out last `1.5s`), and `12–16` beat-timed foley SFX from `promo-video/assets-library/sfx/` — mastered to **`-11.5 LUFS`, `LRA 2.5 LU`, `-1.0 dBTP`**.
   - **Captions:** Sentence case, `Arial Black` `76px` (or `Kantumruy Pro` for Khmer), white `#FFFFFF` with `6px` solid black outline, `2–4` words per card at `y = 74%` (`MarginV = 440`), zero pill box, zero emojis.

---

## Classic production workflow

1. **Ensure PBR Assets Exist:** Verify `tmp/pbr_assets/sky.exr` and `*_diff.jpg` exist (auto-fetch via `api.polyhaven.com/files/<id>` if missing — see [references/BLENDER_PBR_AND_QA.md](references/BLENDER_PBR_AND_QA.md)).
2. **Author Scene Modularly (`<= 300` lines/file):** Reuse `scripts/shorts_3d/pool_materials.py` and keep scene choreography cleanly split.
3. **CRITICAL Blender 5.3 Invariant:** Whenever creating primitives with `box()`, **ALWAYS** call:
   ```python
   bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
   ```
   Never call `transform_apply(scale=True)` alone — Blender 5.3 defaults `location=True`, which double-offsets every animated part.
4. **6-Beat Stills QA Gate (MANDATORY before full render):**
   ```bash
   /opt/homebrew/bin/blender -b -P <scene.py> -- --out <out_dir>
   ffmpeg -y -pattern_type glob -i '<out_dir>/frames/still_*.png' -vf "scale=270:-1,tile=3x2" -frames:v 1 <out_dir>/stills_qa.jpg
   ```
   Visually inspect `stills_qa.jpg` for floating geometry, framing, grass/water/lighting realism, and cutaway clarity. Fix all defects before rendering animation frames.
5. **Synthesize Audio + 4-Worker Parallel 30fps Render:**
   - Run audio builder (`build_full_50s_audio.py` pattern) to produce `timings.json` + `master_mix.mp3`.
   - Split `1..total_frames` evenly across **4 parallel `/opt/homebrew/bin/blender -b`** workers using `--final --start <A> --end <B>`.
6. **Encode & Verify Final MP4:**
   - Run `node scripts/shorts_3d/finish_3d_short.mjs <frames_dir> <timings.json> <master_mix.mp3> promo-video/export/<slug>.mp4`.
   - Extract a `4x4` QA contact sheet (`qa_final.jpg`), visually inspect it, and run `verifyRenderedShort()` (`1080x1920`, `30 fps`, `issues: []`).
