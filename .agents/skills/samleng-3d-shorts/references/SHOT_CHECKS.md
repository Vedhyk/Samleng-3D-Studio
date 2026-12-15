# Shot checks

## Before committing to a long render

For each shot with a visibility risk, write down the subject, the action viewers need to see and the frame range when it must be readable. Include the **first frame after a cut**, closest approach, maximum travel and exit. Block those views with the other moving objects present. Use the planned caption position, including the longest two-line card. Check the path swept by the object against the full label rectangle. The platform checker only tests label anchors.

In the water bridge preview a following vehicle filled the camera at F1291 even though the motion checks passed. The correction moved the camera and cleared the conflicting vehicle for the chase shot. Prefer adjusting the camera path or spacing first. Keep continuity with adjoining shots.

### Run a visibility check

From the project root, use the episode builder before rendering. The example checks the yellow car through the whole chase shot.

```sh
CHECK=.agents/skills/samleng-3d-shorts/scripts/check_visibility.py
PLAN=scripts/shorts_3d/water_crossing.json
blender -b --factory-startup --python-exit-code 1 -P "$CHECK" -- \
  "$PLAN" driver "Hatchback yellow" --point 0 0 .85 --margin .04
```

Replace the plan, shot ID, object name and local XYZ with values from the new episode. The builder uses the same setup and evaluate functions as motion_probe.py. For a keyed file, load it instead and add `--loaded` after the script separator.

```sh
FILE=promo-video/export/water-over-cars-kit/water-over-cars.blend
blender -b --disable-autoexec --python-exit-code 1 "$FILE" -P "$CHECK" -- \
  "$PLAN" driver "Hatchback yellow" --loaded --point 0 0 .85 --margin .04
```

- Use a named mesh when a specific part matters. An assembly root accepts any child as the first hit. Place each point inside the intended solid, in its local coordinates. Repeat `--point X Y Z` for multiple required landmarks. The default is the local origin.
- The optional margin is a fraction of each image dimension. Use `--range FIRST LAST` for an inclusive subinterval such as the clear approach before a deliberate disappearance. Check the reappearance separately.
- The script projects each point and casts a ray on every frame. A failure reports the frame and first blocker when available. Resolve the cause, rerun the interval and inspect the corrected encode. Keep regressions for specific defects in the episode builder if they must run automatically on future renders.
- This is a separate skill tool. The product runner does not invoke it automatically. Geometry rays treat glass as solid and can differ from render visibility for collections, instancing and compositing. Use rendered evidence for those cases. A clear ray cannot establish silhouette, contrast, readable type or physical clearance.

## Listen through the cut

Check the encoded opening, quietest phrase, busiest effect, proof pause and final fade. Listen once at steady volume on a small speaker or in mono when available. If listening is unavailable, state exactly what was measured. A loudness pass can coexist with distracting continuous sound.

Match sound to the viewpoint. On the water bridge a continuous wash competed with speech. Quieter shore ambience and brief tyre sounds timed to the crossing left room for the words. Use the appropriate sound for the next environment. Check narration direction against movement throughout the spoken phrase, especially after retiming. Keep prediction pauses free of premature answer captions.

## Record and deliver

In the four review observations cite the muted recognition frame, the decisive physical relationship, the weakest shot before and after correction, and the decoded sound and ending. Separate visual observations from measurements. Use the [runner commands](RUN_PRODUCT.md) for review, critic and final.

When delivering an editable Blender file, reopen it in a fresh process. Check that assets resolve, the intended camera is active and motion survives seeking out of order. Compare clean renders against the runner's clean frames at the opening, a transition, the corrected shot and payoff. Compare decoded pixels at matching resolution and settings. Report the frames actually tested and investigate visible differences. Compare the captioned MP4 separately. Explain where narration, captions and effects are assembled.

For the finished MP4, verify both stream lengths, frame count, full decode, motion proof, audio meter, cover and contact sheets. Link the master and requested supporting files. Report known limitations and distinguish preview critic results from final encode checks.
