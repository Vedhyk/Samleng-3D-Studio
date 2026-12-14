# Product explainer component library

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
