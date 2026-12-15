# Blender pipeline maintenance

Run commands from the repository root. Keep new episodes on the speech-first product runner. This guide covers Blender only.

## Phase 1–7 integration

| Phase | Reusable work | Example |
| --- | --- | --- |
| 1 | Shared geometry, lighting, camera, scene dependencies and speech-first timing | `volt.story.json` |
| 2 | Audience prediction, three alternative openings and a recorded choice | `volt.openings.json` |
| 3 | Surface detail, contact, light and cable geometry | `volt.realism.json` |
| 4 | Shared simulation clock, reveal timing and photo finish | `race.story.json` |
| 5 | Alpine environment, stereo ambience and motion-driven sound | `summit.story.json` |
| 6 | Two spectators, expressions and timed gestures | `duel.story.json` |
| 7 | Two speaking roles, word timing, mouth poses and attributed captions | `voices.story.json` |

Use `npm run blender:check` to validate the reference plans, load both three-opening studies and check the Blender geometry and sightlines. Add `-- --exports` to decode the existing Hotel Volt, Photo Finish and three Summit movies. This requires the original final work folders under `tmp/`. The command leaves exports untouched. It checks media against editorial settings and permits historical changes to the dependency list. It does not renew preview approval.

The product runner checks visibility before rendering a preview or final with the four race builders. Before releasing each encoded movie it checks Summit stereo, acting for Duel and Voices, and speaker timing and decoded mouth motion for Voices. Reports appear under `sceneChecks` in the kit's `audit.json` and as separate JSON files. The review fingerprint includes the applicable check modules. After updating the runner, create and review a fresh preview before the next final render.

Pick the example that fits the story. The Hotel Volt studies and the race scenes have different physical assumptions. Adapt the scene and its checks together for another subject. Keep ordinary narration for stories without speaking roles.

## Scene code

| Module | Responsibility |
| --- | --- |
| `engine.mesh` | Batched meshes, parent groups, solids, arcs, lines, curves and plates |
| `engine.materials` | Material creation and the shared Blender material registry |
| `engine.daylight` | Outdoor sky, light and palette setup |
| `engine.camera` | Portrait lens positioning, progress and easing |
| `legacy/` | Older bunker, igloo, solar and rice cooker V3 runners |

Keep episode dimensions, art direction and shot choreography with their scene. Older import paths and runner filenames remain available. The archived rice cooker V3 explanation is for historical audit only.

## Dependencies and render reuse

```sh
.venv/bin/python scripts/shorts_3d/scene_dependencies.py
```

The product runner follows static imports, including package initializers, inside scripts/shorts_3d. List dynamically loaded code in production.deps and external inputs in production.assets. The manifest still owns audio dependencies and motion probe settings. Import changes may require a fresh draft, preview and review. Existing exports stay intact.

## Preview cache

```sh
.venv/bin/python scripts/shorts_3d/preview_cache.py
```

This prints an inventory without changing files. The 14-day default applies only to superseded preview generations. Current frames, newer work, unreviewed episodes, final renders, audio, source assets and exports are excluded. A missing or ambiguous marker keeps frames in place. Reported bytes are logical file sizes and can include hard links.

Between renders, use `--retire` to move eligible frame JPEGs into `tmp/retired-previews/<batch>/`. Keep the batch ID. Use `--restore BATCH` to return them. Restoration refuses to overwrite existing frames. Moving files on the same volume does not reclaim disk space. There is no automatic permanent deletion.

Never empty tmp wholesale. It contains required PBR inputs, voice caches and production evidence.

## Compare three opening shots

Start with the five hook candidates in an audience brief. Select three different zero-based indices in a dedicated openings config. The test builder reads named events and variant overrides. Keep the original production plan and camera unchanged. Record each candidate's visual action and the object that must stay visible. A change of camera alone cannot prove a mechanism moved.

Run from the repository root.

```sh
S=scripts/shorts_3d
.venv/bin/python "$S/opening_review.py" "$S/volt.openings.json" --draft
.venv/bin/python "$S/opening_review.py" "$S/volt.openings.json"
.venv/bin/python "$S/opening_review.py" "$S/volt.openings.json" --full
.venv/bin/python "$S/opening_export.py" "$S/volt.openings.json" 1
```

Inspect the draft sheet before the preview. Check the silent comparison at normal speed, including handoffs and the final frame. Review all three full clips in tmp/openings/<name>/full before packaging with a fresh version number. Rerun the study after edits. The export uses the studio Mac's Arial Bold font. All three videos have the same duration at 30 fps. Motion values describe image change and do not measure audience preference.

The reusable camera move interpolates a target, azimuth, elevation and portrait width using an existing lens preset. Pass a moving target to follow the action. Use engine.motion.travel for trapezoidal velocity and engine.motion.settle for a damped response. The optional engine.finish helpers add softboxes, dusk contrast and local-coordinate grain. Keep lighting overrides inside the study until the creative review selects a direction.

Use the chosen hook index in the next story source and adapt the builder to the measured speech. Keep the full product workflow for episode delivery. Silent studies do not approve narration or replace preview and critic checks.

Record a frame-specific observation for each exported candidate, a choice and the rationale using volt.decision.json as the example. Run the decoded continuity check after packaging.

```sh
.venv/bin/python scripts/shorts_3d/opening_critic.py promo-video/export/hotel-volt-openings-v1 scripts/shorts_3d/volt.decision.json
```

The checker writes decision.json with the observations, clip hashes and measured still intervals. For intentional holds of 15 or more transitions, explain the hold in holdReason. Inspect the actual mechanism separately because camera motion can also produce pixel differences.

## Phase 3 visual realism

The optional Hotel Volt study uses the same 90-frame cameras and event offsets as the original openings. Run these from the repository root. Use an unused version number for packaging.

```sh
S=scripts/shorts_3d
P=.venv/bin/python
blender -b --factory-startup --python-exit-code 1 -P "$S/check_volt_realism.py"
"$P" "$S/opening_review.py" "$S/volt.realism.json" --draft
"$P" "$S/opening_review.py" "$S/volt.realism.json"
"$P" "$S/opening_review.py" "$S/volt.realism.json" --full
```

Inspect the draft, decoded preview and full render at each stage. Review the new frames before recording a decision. Replace the example observations if the study changes. Use matching shot timings and the same cameras for both versions. The comparison checks hashes, captions, resolution, frame count and frame rate. It cannot infer camera equivalence from a clip.

```sh
D=promo-video/export/hotel-volt-realism-openings-v1
"$P" "$S/opening_export.py" "$S/volt.realism.json" 1
"$P" "$S/opening_critic.py" "$D" "$S/volt.realism.decision.json"
"$P" "$S/compare_finishes.py" promo-video/export/hotel-volt-openings-v1 "$D" "$D/before-after.mp4"
```

For another scene, apply engine.surfaces.surface(material, preset) once after creating a plain Principled material. Use metre-scale local geometry and apply object scale before texturing. The noise follows rigid objects. Use independent materials for animated color or pre-existing node networks. The preset names are in engine/surfaces.py.

For a full Hotel Volt revision use build_volt_realism.py as production.builder in a separately named plan with its own slug and motion file. Run the complete product workflow. The Blender check covers cable joins, attachment, shader links and original sightlines. The silent opening comparison does not approve an episode.

## Phase 4 rolling race

The photo-finish episode uses race.story.json, race_clock.py and build_race.py. Use SAMLENG_3D_RATE=+8% with the default en-US-BrianNeural voice throughout. Run the ordinary product workflow on race.json. Check both balls at every frame with the following command.

```sh
S=scripts/shorts_3d
blender -b --factory-startup --python-exit-code 1 -P "$S/build_race.py" -- "$S/race.json" tmp unused --preview --check
```

Each segment can declare a reveal_after object with a one-based card number within the shot and the event that must precede it. For example, the second card of the first race requires {"card":2,"event":"gold"}. The script audit and conformed speech check reject a reveal on or before the cue. This requires the author to identify the answer card. It does not analyze words inside a card.

Engine.rolling.RollingPath integrates a sampled centre path under uniform gravity for a homogeneous sphere rolling without slipping. It assumes adequate static friction, sustained contact and zero dissipation. The path is piecewise linear. Sample returns horizontal position, height, distance rolled and instantaneous speed. Use distance divided by radius for rotation. Offset the physical surface along the path normal by the sphere radius. End samples clamp for editorial holds. The simulation does not model collisions or braking.

The clock changes playback speed for both tracks together. The first arrival freezes the race. The half-second replay and speed comparison use a fresh shared start. The handicap delays gold by 0.20 physical seconds. The final photo uses orthographic projection and a dashed centre reference. The margin comes from continuous track times before frame rounding. Update time labels and narration when changing the geometry or start delay.

## Phase 5 alpine world and stereo sound

Summit is an independent revision of the Phase 4 race. The original plan, camera and clock are retained. The new plan has a different export slug and a cover taken before the first finish. The environment is built in race_valley.py, with moving rail lights and timing lamp spill in build_summit.py. The builder checks visibility on both ball centres and verifies the timing light states.

Use the compiled summit.json with the normal draft, preview, review, critic and final workflow. Keep SAMLENG_3D_RATE=+8% for every command. To regenerate from summit.story.json use a new target filename and its corresponding motion file.

```sh
S=scripts/shorts_3d
export SAMLENG_3D_RATE=+8%
blender -b --factory-startup --python-exit-code 1 -P "$S/build_summit.py" -- "$S/summit.json" tmp unused --preview --check
.venv/bin/python "$S/check_stereo.py" promo-video/export/summit-race-39.3667s.mp4 --summit-plan "$S/summit.json"
```

The summit ambience profile takes mono narration and returns 48 kHz stereo effects. Motion comes from the same race_clock.clock function as the picture. The sound moves across a fixed stereo field based on lane position. Camera changes do not move the listener. Rolling level follows distance per playback second, with short resonances at each interior support. The two timing lamps use different decaying tones. Dialogue reduces wind and rolling levels. The stereo effects stem in the render directory is pre-master and includes this dialogue ducking. Legacy effects remain mono.

For a new world, use engine.soundscape helpers, define an explicit profile and declare the sound modules in production.audio_deps. Check the encoded channels, balance and mono sum with check_stereo.py. Use --summit-plan only for this episode's two frequencies. The tone test compares 100 ms windows and nearby spectrum bins. Always listen for masking and watch the light changes too.

## Phase 6 character reactions

Summit Duel uses the alpine environment, simulation and stereo mix with a revised English narration. Kai wears blue and Mia wears gold. These original stylized spectators have jointed arms, mittens and separately animated eyes, brows and mouths. The narrator speaks. The characters react silently.

Start from duel.story.json for revisions. Use SAMLENG_3D_RATE=+8% throughout. Compile into a new plan name with --plan-speech and keep its motion file alongside it. The checked version is duel.json. Run draft, visibility, preview, review, critic and final in the normal product workflow.

```sh
S=scripts/shorts_3d
export SAMLENG_3D_RATE=+8%
blender -b --factory-startup --python-exit-code 1 -P "$S/build_duel.py" -- "$S/duel.json" tmp unused --preview --check
.venv/bin/python "$S/check_acting.py" tmp/summit-duel_preview
.venv/bin/python "$S/check_acting.py" tmp/summit-duel_final
```

The builder checks the two ball centres in race shots and the nose of each spectator in reaction shots. It checks both mittens at contact and their centre separation throughout the character shots. Inspect the encoded faces, hats and arms visually as well. The camera cuts follow the result lights. The optional holdFinish event keeps the simulation and rolling audio stopped through the final gesture. Without this event the original races restart for their closing shot.

engine/acting.py calculates poses directly from frame and named cues, so a missing frame can be rendered independently. duel_cast.py builds the actors and solves the elbows from the wrists. Keep the arms within reach and the camera on the gesture throughout the bump probe window. check_acting.py checks the edit, object displacement, decoded image changes and the interval between spoken words. Rerun it after changes to the voice or timing.

## Phase 7 dialogue and lip sync

The Shortcut Bet revisits the summit race with two English speaking roles. Edit voices.story.json and use the usual audio-first workflow with a fresh output name. Each shot has one speaker and one take, possibly split across caption cards. The cast supplies distinct Edge voices, rates, personality notes for the writer and ASS caption colours in BGR order. Kai confidently picks the shortcut and asks for a rematch. Mia teases him and invites a prediction. The rig gives Kai a speaking nod and Mia a raised brow and tilt. The SRT identifies speakers by name.

The checked plan is voices.json. The dialogue-v1 render contract includes the speech curves. Recompile after changing a recording, cast, timing or text. Planning and mixing require the same dry audio and word timings. Preserve the local Edge cache for repeat renders. If a new take differs, review a newly compiled preview. Dialogue needs Edge word boundaries and currently supports sequential turns at 30 fps with 48 kHz audio.

The rig samples dry speech energy and English spelling hints inside word spans. The resulting aperture and rounding are approximate. Silent frames return to the underlying listening expression. This method does not align individual phonemes. Keep the reaction views long enough for the animated mouths to be visible. Physical proof shots can continue the conversation off camera.

Run the script audit, draft and full visibility check before preview. Inspect the encoded performance and run the following checks on both preview and final in addition to the usual review, critic and stereo checks.

```sh
S=scripts/shorts_3d
blender -b --factory-startup --python-exit-code 1 -P "$S/build_voices.py" -- "$S/voices.json" tmp unused --preview --check
for stage in preview final; do
  .venv/bin/python "$S/check_dialogue.py" "tmp/summit-voices_$stage"
  .venv/bin/python "$S/check_acting.py" "tmp/summit-voices_$stage"
done
```

For the summit cast, run `.venv/bin/python scripts/shorts_3d/check_mouth_pixels.py scripts/shorts_3d/voices.json promo-video/export/summit-voices-preview.mp4` and repeat with the final MP4. This projects the speaking mouth into the 1080 × 1920 movie and compares the height of the dark opening to the planned aperture. A low correlation can indicate a frozen mouth, occlusion or timing shift. Review the threshold if the lighting, lip colour or character design changes. This check cannot certify pronunciation.
