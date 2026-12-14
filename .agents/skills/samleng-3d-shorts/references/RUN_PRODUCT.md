# Running a new episode

Work from the repository root. For new subjects use a unique slug and files under `scripts/shorts_3d/`. Inspect `gear_demo.json` and `build_gear_demo.py` for a short independent mechanism. Inspect `rice_v4.json`, `rice_components.py` and `build_rice_cooker_v4.py` for a larger example. Never overwrite the reference episodes.

## One clock

- Use 30 fps, one-based inclusive frames. Frame F starts at (F−1)/30. Audio starts at sample (F−1) × 1600 at 48 kHz. The output duration comes from the manifest.
- Give each shot its own ID, picture direction and sound direction. Cover the entire timeline once. Give each card an ID, shot, first/last frame and text. Map card IDs into ordered speech takes. Sentence boundaries can cross a cut. An intentional caption gap may carry a physical sound.
- The production object holds the creative brief, local builder filename, dependencies, assets relative to project root, publishing text, cover frame, subject-specific cues and physical event order. Use descriptive IDs. Declare all assets that affect the scene. Include newly extracted .py modules in deps.
- impacts entries are [event, effect, RMS target in dBFS]. Supported effects are click, click-soft, metal, wood and thump. Only include water = [start event, end event] if it actually appears. checks lists critical audiovisual events. The decoded check is a motion and audio proxy. Verify the subject separately in Blender. Use notes entries [start frame or event name, end frame, x, y, label, ASS color]. Only the rice reference uses the rice overlay.
- Set caption_y and cover_y to fit this subject in 1080×1920 output. Add stills for special views. Held frames are exact copies of the first frame of a declared range. Use holds only when every element is stationary. Include frame one and the last frame in QA.
- The Blender builder receives the plan, frame destination, worker selection JSON and optional --preview. Its evaluation must work in any frame order, including a single missing frame. Write frame_0001.jpg etc. at 540×960 preview or 1080×1920 final. Preview MP4 is upscaled for review.
- For very different subjects, extend the appropriate module rather than forcing a product template. Do not invent an impact for a silent demonstration. Adapt the audit to the actual evidence.

## Review protocol

The following shell examples use the gear study. Replace the plan path for a new subject. The agent performs these steps.

```sh
S=scripts/shorts_3d
PLAN="$S/gear_demo.json"
python3 -m unittest discover -s "$S" -p 'test_*.py'
python3 "$S/run_product.py" "$PLAN" --preview
```

Open the printed movie and all numbered sheets. Follow [Product direction](PRODUCT_DIRECTION.md). After a correction, run the preview again. When the preview is satisfactory, pass actual observed findings in this order. The four shell variables below stand for the reviewing agent's own observations.

```sh
python3 "$S/run_product.py" "$PLAN" --review "$MUTED_HOOK" "$PHYSICAL_PROOF" "$CAMERA_AND_TEXT" "$SOUND_AND_END"
python3 "$S/run_product.py" "$PLAN"
```

`--pictures-only` is a diagnostic. It does not release a movie. Final encoding needs an up-to-date review. If the preview or inputs changed, review again. The review is stored locally with the preview. Check the final MP4, SRT, frames.csv, audio meter, contact sheets and cover in `promo-video/export/`. Retention remains unmeasured until comparable audience analytics exist.
