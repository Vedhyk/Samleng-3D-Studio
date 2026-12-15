# Samleng 3D Studio — Bug & Fix Memory

Read this file alongside `scripts/shorts_3d/quality_memory/known_failures.json` and `scripts/shorts_3d/quality_memory/verified_fixes.json` before debugging or fixing a bug, and append concise entries after a fix is verified.

## Pipeline & App Notes
- **Skill entry point:** `/samleng-3d-shorts` loads `.agents/skills/samleng-3d-shorts/SKILL.md` first, which now points to `references/START_HERE.md` for new viral 3D videos.
- **V5 script & research gates:** Use `scripts/shorts_3d/trend_research.py` for Google Trends + YouTube search intent and `scripts/shorts_3d/audit_script.py --plan <plan.json>` before rendering.
- **Blender 3D failures & fixes:** Recorded in `scripts/shorts_3d/quality_memory/known_failures.json` and `scripts/shorts_3d/quality_memory/verified_fixes.json`.

## Speech-first episode planning

New engineering and product stories follow `.agents/skills/samleng-3d-shorts/references/SPEECH_FIRST.md`. Compile a source with `run_product.py SOURCE.story.json --plan-speech NEW.json` before draft. Keep the selected voice and rate through final. Review `pacing.json` and the closing movement. Legacy frame plans keep their authored timings. Verified with the JavaScript and Python suites and a cached cargo narration timing test that retained all 24 caption texts.

## Hotel Volt realism

Use the optional build_volt_realism.py builder for round ropes and the detailed cabin. Keep the original rig motion. Verified the crown joins at five poses and all 1,248 sightlines with check_volt_realism.py. The three opening clips are visual studies only.

## Phase 4 reveal timing

For a prediction with a visible answer, declare reveal_after on the segment with the answer card. Card numbers start at one inside each shot. Check the conformed caption as well as the planned frame. The first rolling race originally gave the answer 21 frames early. The revised finish is F271 and the answer starts at F275. Verified in encoded preview and test_rolling.py.

## Phase 5 motion-triggered stereo

Interpolating from a held frame to the next moving frame allowed 1,599 samples of premature rolling under the photo finish. Gate zero-speed frames before smoothing the onset. test_soundscape.py checks the delayed release and the frozen interval. The quality memory regression_test field uses a relative filename followed by :: and the test name.

## Phase 6 character cues

Keep a cooperative gesture audible between spoken phrases. The original Summit Duel bump at F1096 overlapped the next question. F1085 leaves 133 ms after the preceding phrase and 199 ms before the next. Check against actual speech.json with check_acting.py. Verify movement with the mitten as a separate landmark and contact with the Blender centre-distance assertion.

## Phase 7 dialogue and Blender verification

Preserve word margins when shortening long Edge pauses. Recompute boundaries before deriving the mouth track. Check both characters' eyelids at the cover frame. The Summit Voices draft caught a blink at F223 and the approved cover uses F211. Use `npm run blender:check` for the seven reference stages and add `-- --exports` for the original local movies. The product runner now validates applicable scene checks before releasing an encode.
