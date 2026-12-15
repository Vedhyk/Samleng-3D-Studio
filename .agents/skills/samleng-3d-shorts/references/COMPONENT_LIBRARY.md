# Product explainer component library

Use the shared Blender modules in [Blender pipeline maintenance](../../../../scripts/shorts_3d/BLENDER_PIPELINE.md) for new scenes. Import geometry from `engine.mesh`, finishes from `engine.materials`, outdoor lighting from `engine.daylight` and framing from `engine.camera`. Keep episode-specific data in the scene modules.

Code lives under `scripts/shorts_3d/`. Use run_product.py for new subjects. The gear and rice studies share the production pipeline. V4 is a Python and Blender workflow. The existing pool/cabin UI remains separate.

| Component | Entry point | Contract |
|---|---|---|
| Editorial plan | gear_demo.json or rice_v4.json, product_contract.validate | 30 fps, one-based inclusive frames, named events, camera shots, card groups, explicit held ranges. Partition shots without gaps. |
| Speech | episode_audio.takes, speech, speech_spans.align_cards | One sentence can cross a shot. Preserve provider groups like “100 degrees”. Reject an unaligned final. Voice cache includes text, rate and voice. |
| Mechanical sounds | episode_audio.effects | Project click and soft press trimmed to transient, procedural bubbling envelope, very quiet kitchen air. Sample = (F−1) × 1600. No music by default. |
| Master | episode_audio.master, meter, episode_finish.inspect | Meter WAV and decoded AAC. Internal target −13.2 ±0.4 LUFS, true peak ≤−1 dBTP. |
| Captions | episode_finish.captions | Derive phrase ASS and SRT from the same conformed cards. Keep labels off the action. Add a force arrow only while its direction is physically valid. |
| Props | build_world.turned, tube, legend | Turn radial profiles into a full object or closed half section. Use tubing for coils and vapor, front-facing type for physical labels. |
| Surfaces | pool_materials.appliance_palette, make_pbr_mat | Glazed enamel, brushed trim, dark insulation, separate magnet and ferrite colors. Use the local wood PBR set on the counter. |
| Environment | biomes.kitchen_set | Grouted tile, cupboards, stoneware, counter and three large sources. Adjust contrast by changing the backing behind the mechanism first. |
| Character | char_presets.pressing_finger | Keep the fingertip and paddle in frame, move the switch only after contact. Remove unused figures. |
| Product | rice_components.exterior, cooker, pose | Each instance owns its parts. One release scalar drives carrier, rocker, rod, contact, spring and heater. Animate water height around a fixed bottom. |
| Camera | lookdev.product_camera, build_rice_cooker_v4.evaluate | Specify eye, target and horizontal span. Ease between intentional framings. Hold the contact shot through release. Avoid drift as a substitute for action. |
| Render | product_settings.configure_fast_eevee, shot_render.render | Two workers by default. Preview is 540×960 at 30 fps before encode. Final is 1080×1920. Keep holds explicit and never fill missing frames implicitly. |
| QA | scene_qa.require_visible, check_latch, contact_sheet.build_contact_sheet | Check bearings and depth with first-hit rays, inspect the actual image, check both sides of every state transition. Use frames= for exact samples. |

For a new episode, add a builder and manifest. Keep audio, publishing metadata, event order and verification settings in its production object. Reuse the primitives, camera, speech aligner, renderer and meter. Declare every asset and scene dependency in the render fingerprint. Optional figures must not obscure action. Preserve the Blender transform-apply and action-slot guidance in the classic reference.

## V5 reusable packages & pipeline helpers

Reuse these modules instead of creating duplicate helpers. Declare every imported visual module in `production.deps` (or `production.audio_deps` for audio-only).

| Module | Key entry points | Role & status |
|---|---|---|
| `cinematography/camera_profiles.py` | `CAMERA_PRESETS`, `get_camera_preset`, `apply_camera_preset` | Purpose-driven lens/DoF/motion presets (`hero`, `macro`, `tracking`, etc.). Active. |
| `cinematography/lighting_profiles.py` | `LIGHTING_PROFILES`, `get_lighting_profile`, `apply_lighting_profile` | Environment-calibrated key/fill/rim/exposure profiles (`kitchen_daylight`, `product_studio`, etc.). Active. |
| `materials/pbr_presets.py` | `PBR_PRESETS`, `get_material_preset`, `build_principled_material` | Calibrated PBR presets (`brushed_steel`, `machined_brass`, `borosilicate_glass`, liquids). Active. |
| `environments/cafe_bar.py` | `build_espresso_cafe_bar` | Espresso cafe bar set (walnut, slate, brass, glass). Active. |
| `geometry/easing.py` | `ease`, `reveal_drop_z`, `clamp01` | Easing curves and drop-reveal Z interpolation. Active. |
| `motion_easing.py` | `smooth`, `snap_out`, `snap_in`, `overshoot`, `lerp_ease` | Lightweight frame-range easing helpers. Active. |
| `geometry/callouts.py` | `arrow_spec`, `ruler_spec`, `add_3d_arrow`, `add_dimension_ruler` | 3D force/airflow arrows and dimension rulers. Tested (`test_breakthrough_upgrades.py`); import in builders as needed. |
| `geometry/physics_fx.py` | `particle_burst_spec`, `debris_collapse_spec`, `add_particle_burst`, `add_debris_collapse` | Blender 5.x particle bursts and rigid-body debris collapse. Tested (`test_breakthrough_upgrades.py`); import in builders as needed. |
| `geometry/mechanical_parts.py` | `DETAIL_TIERS`, `detail_spec`, `add_beveled_box`, `add_fastener_bolt` | Re-exported by `geometry/__init__.py` for beveled housings and fasteners. Ready for builders. |
| `geometry/glb_export.py` | `param_specs`, `resolve_params`, `carry_viewport_colors`, `export_scene_glb` | Parameterized scene specs and GLB export with viewport color carry-over. Tested (`test_breakthrough_integration.py`). |
| `review/visual_critic.py` | `critique_episode` | Independent V5 critic gate (`--critic`). Active. |
| `review/retention_learning.py` | `record_episode_score`, `record_retention_metrics`, `suggest_improvements` | Persists episode scores & retention logs under `quality_memory/`. Active (`run_product.py`). |
| `review/shot_pacing_gate.py` | `check_shot_variation`, `check_cue_alignment`, `check_tts_punctuation_leaks` | Enforces shot variation, cue alignment, and TTS punctuation cleanliness. Active. |
| `review/spatial_checks.py` | `check_buried_objects`, `check_aabb_overlaps`, `check_geometry_budget` | Bounding-box burial, overlap, and triangle budget checks. Active (`scene_qa.py`, `visual_critic.py`). |
| `review/arch_guard.py` | `check_file_line_budget`, `check_no_emoji` | Enforces 300-line file budget and zero-emoji rule. Tested (`test_breakthrough_integration.py`). |
| `review/render_profiler.py` | `RenderProfiler` | Per-stage render timing profiler. Tested (`test_breakthrough_integration.py`). |
| `review/reveal_bus.py` | `RevealBus` | Synchronizes reveal events with SFX/listeners. Tested (`test_breakthrough_integration.py`). |
| `platform_safe_zones.py` | `safe_bounds`, `check_point_safe`, `detect_static_holds`, `check_caption_dwell`, `wrap_caption_line` | 9:16 platform safe zones, static-hold detection, and caption wrapping. Active. |
| `review_dashboard.py` | `build_review_dashboard` | Generates HTML review dashboard in the export kit. Active (`episode_finish.py`). |
| `product_audit.py` | `decode_check` | Decoded MP4 ROI motion & audio proxy verification. Active (`run_product.py`). |
| `product_speed.py` | `draft_frames`, `draft_sheet`, `encoded_sheets` | Fast `--draft` frame selection and contact sheet rendering. Active (`run_product.py`). |
| `local_narration.py` | `phrase_path`, `assemble` | Offline macOS narration synthesis and phrase assembly. Active (`episode_audio.py`). |
| `procedural_foley.py` | `synth_sfx`, `write_wav` | Procedural stereo SFX synthesizer (`audioMixer.js` / CLI). Active. |
| `characters.py` | `build_character`, `pose_character` | Rigged character builder and keyframe poser. Active. |
| `video_usage.py` | `snapshot`, `worker_usage`, `combine`, `price` | Per-video token/cost tracking used by `video_run.py`. Active. |
| `trend_research.py` | `fetch_google_trends_rss`, `fetch_youtube_autocomplete`, `score_topic_candidates`, `validate_research_evidence` | Google Trends RSS & YouTube search-intent research + topic scoring. Active. |
| `audit_script.py` | `audit_beats`, `audit_v5_plan`, `validate_edit`, `audit_manifest_pacing` | Script viral audit (V3 & V5 `--plan`), pacing, and frame-accurate edit checks. Active. |
| `audio_first_plan.py` | `build_audio_first_timeline` | Standalone helper to derive shot/card frames from measured speech durations. Optional. |

## Standalone & legacy scripts (do not duplicate)

- **Legacy V3 / one-off Blender scenes:** `mitm_scene.py`, `render_prop_clips.py`, `showcase_10s_pool.py`, `animate_portraits_mlx.py` (standalone experimental scripts; keep out of new V5 product pipelines).
- **Pipeline TTS utility:** `scripts/pipeline/edge_proxy_pool.py` (standalone Edge-TTS HTTP proxy pool helper).
