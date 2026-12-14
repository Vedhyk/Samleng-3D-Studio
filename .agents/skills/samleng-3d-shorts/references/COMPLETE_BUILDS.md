# Complete construction episodes

## Run the studio

Use the local app with its Vite worker. Open Tools → 3D Shorts or launch the local URL with `?page=shorts`. Choose Glass pool, A-frame cabin or Random. Read the script and click Create With All once. The studio accepts one local job at a time. Open Recent videos for prior verified exports from the same local checkout.

The project needs Node dependencies, Blender 5.3, macOS `say` with Daniel, Python with NumPy, and FFmpeg with libass and libx264. Use [the asset list](BLENDER_PBR_AND_QA.md) for the five PBR sets and sky in `tmp/pbr_assets`. The project owner cleared the project's upbeat track for these exports. Do not assume permission to distribute the music separately.

## Own one timeline

- `core/video/buildEpisodes.js` defines English script alternatives. The server regenerates the exact selection from kind, variant and version. Never accept commands or paths from the browser.
- `scripts/shorts_3d/build_world.py` creates the environment, animated lights and camera helpers. The two scene modules construct a complete chronological build. Call the scene with `blender -b --python-exit-code 1 -P scripts/shorts_3d/build_scene.py -- pool 0 tmp/pool-review stills`. For the cabin use `cabin 2 tmp/cabin-review stills`.
- Review the nine stills, especially the first-frame and final camera positions, objects entering from above, contact shadows, the fluid surface, the roof and the glass. Check the opening at actual playback speed for new choreography. A cached scene reuses this visual review.
- Blender uses one-based frames. The pool plays 41–90, 1151–1200, 91–1150, 1–40. The cabin plays 1151–1200, 1–1150. Each list is a permutation of 1–1200. The picture join is consecutive. The soundtrack has a short fade at the boundary.
- `build_render.py` uses four local workers on a cache miss. It assembles a verified clean master in `tmp/complete-builds`. A new narration does not require another Blender run. Preserve this cache for repeat speed.
- `build_sound.py` synthesizes neural narration (`edge_tts` `en-US-AndrewNeural` with `WordBoundary` timestamps, cached under `tmp/complete-builds/edge-neural-v1`, with automatic offline fallback to macOS `say -v Daniel`), fits each utterance to its slot, renders active-word gold (`#FFEA00`) highlight captions in `captions.ass`, and snaps cards to the frame grid. Music is mixed below speech. Inspect post-AAC loudness, especially if the project track changes.
- `complete_build.py` encodes the selected grade, captions and sound. `build_audit.py` measures all decoded frames, audio and caption coverage. `server/features/shorts-generator/completeBuilds.js` runs a second probe before activating downloads. Video, script, captions, contact sheet, frame CSV and measurements are in `promo-video/export/complete-builds/<job-id>/`.

## Acceptance

Require a 40-second H.264/AAC export, 1080 × 1920, 30 fps, 1,200 decoded frames, 48 kHz audio and exactly one scheduled caption per frame. Aim for −14 to −12 LUFS and at most −1 dBTP. Meter tolerances are −14.5 to −11.8 LUFS and −0.95 dBTP. Check the first and last frames, stage order, geometry, caption coverage and audio on the actual file. Use `node --test test/completeBuilds.test.js test/shortsGenerator.test.js` for plan and HTTP checks.

The visuals are animated construction diagrams. They simplify physical processes and do not provide building specifications. Use actual platform analytics to assess attention or replay.
