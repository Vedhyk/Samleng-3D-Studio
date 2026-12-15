# Running a new episode

Work from the repository root. For new subjects use a unique slug and files under `scripts/shorts_3d/`. Inspect `gear_demo.json` and `build_gear_demo.py` for a short independent mechanism. Inspect `rice_v4.json`, `rice_components.py` and `build_rice_cooker_v4.py` for a larger example. Never overwrite the reference episodes.

For new episodes follow [Speech-first planning](SPEECH_FIRST.md) before draft. Review the generated motion windows and the preview pacing report.

## Fast iteration

From the project root, set `PY=.venv/bin/python`, `S=scripts/shorts_3d` and `PLAN` to the episode JSON.

- After blocking, run `"$PY" "$S/run_product.py" "$PLAN" --draft`. Inspect draft.jpg for cut starts, hook, cover, checked events and ending. This silent sheet uses preview-size Blender frames and seeds the preview cache. It cannot approve a cut. Skip it for unchanged visuals. Keep full-shot visibility checks for tracking shots.
- For builders driven exclusively by fps, frames, events and holds, set `production.render_contract` to `events-v1`. The builder receives exactly those four fields in a generated JSON. Keep full-plan mode by omitting this option whenever a builder needs shot boundaries, other settings or the original plan path. Always include every visual module in deps and every scene asset in assets. Put exclusively audio modules in audio_deps. An example is water_crossing.json.
- With that contract, changing captions, voice, mix or publishing text preserves raw pictures. Events, holds, geometry, camera, assets, Blender version and resolution affect the picture key. Always rerun preview after edits. A changed audio dependency or manifest invalidates the previous approval even on a picture cache hit.
- Use `--brief` to keep verbose runner output in the stage folder under tmp. Inspect production.log, critic.log or the failing worker log when needed. For a narrow revision, start with the changed interval and adjacent cuts, then complete the full review. Avoid sending repeated full logs, entire manifests or duplicate image grids to the model. Read fresh evidence after changes.

## One clock

- Use 30 fps, one-based inclusive frames. Frame F starts at (F−1)/30. Audio starts at sample (F−1) × 1600 at 48 kHz. The output duration comes from the manifest.
- Give each shot its own ID, picture direction and sound direction. Cover the entire timeline once. Give each card an ID, shot, first/last frame and text. Map card IDs into ordered speech takes. Sentence boundaries can cross a cut. An intentional caption gap may carry a physical sound.
- Keep creative_brief at the top level beside production. The production object holds the local builder filename, dependencies, assets relative to project root, publishing text, cover frame, subject-specific cues and physical event order. Use descriptive IDs. Declare all assets that affect the scene. Include newly extracted .py modules in deps.
- impacts entries are [event, effect, RMS target in dBFS]. Supported effects are click, click-soft, metal, wood and thump. The built-in water interval creates a bubbling sound. Use it for audible bubbling. A lake in the background can use quiet ambience instead. checks lists critical audiovisual events. The decoded check is a motion and audio proxy. Verify the subject separately in Blender. Use notes entries [start frame or event name, end frame, x, y, label, ASS color]. Only the rice reference uses the rice overlay.
- Set caption_y and cover_y to fit this subject in 1080×1920 output. Add stills for special views. Held frames are exact copies of the first frame of a declared range. Use holds only when every element is stationary. Include frame one and the last frame in QA.
- The Blender builder receives the plan, frame destination, worker selection JSON and optional --preview. Its evaluation must work in any frame order, including a single missing frame. Write frame_0001.jpg etc. at 540×960 preview or 1080×1920 final. Preview MP4 is upscaled for review.
- For very different subjects, extend the appropriate module rather than forcing a product template. Do not invent an impact for a silent demonstration. Adapt the audit to the actual evidence.

## Review protocol

The following shell examples use the gear study. Replace the plan path for a new subject. The agent performs these steps.

```sh
S=scripts/shorts_3d
PLAN="$S/gear_demo.json"
PY=.venv/bin/python
"$PY" -m unittest discover -s "$S" -p 'test_*.py'
"$PY" "$S/run_product.py" "$PLAN" --preview --brief
```

Keep the same voice and rate environment across preview, review and final. Open the printed movie and all numbered sheets. Follow [Product direction](PRODUCT_DIRECTION.md). Use [shot checks](SHOT_CHECKS.md) for camera visibility, sound and editable delivery. After a correction, run the preview again. When the preview is satisfactory, pass actual observed findings in this order. The four shell variables below stand for the reviewing agent's own observations.

```sh
"$PY" "$S/run_product.py" "$PLAN" --review "$MUTED_HOOK" "$PHYSICAL_PROOF" "$CAMERA_AND_TEXT" "$SOUND_AND_END"
"$PY" "$S/run_product.py" "$PLAN" --critic --brief
"$PY" "$S/run_product.py" "$PLAN" --brief
```

`--pictures-only` is a diagnostic. It does not release a movie. Final encoding needs an up-to-date review. If the preview or inputs changed, review again. Resolve any failed production gate before final export. Check the critic verdict and that preview, review, audit and motion proof are present. The review is stored locally with the preview. Check the final MP4, SRT, frames.csv, audio meter, contact sheets and cover in `promo-video/export/`. Retention remains unmeasured until comparable audience analytics exist.

For [Phase 1–7 Blender scenes](../../../../scripts/shorts_3d/BLENDER_PIPELINE.md#phase-17-integration), the runner checks race visibility and verifies the applicable stereo, acting, dialogue and mouth motion evidence before export. Inspect `audit.json` under `sceneChecks`. Still listen for masking and look for awkward expressions or mouth timing during preview review. The automatic checks cannot judge performance or pronunciation.
