# Speech-first engineering and product episodes

Start with a source file such as `scripts/shorts_3d/bridge.story.json`. Keep the creative brief, production settings and named events from the product contract. Replace numeric shots, cards, takes and frame count with a top-level `segments` list. Write the complete narration before splitting it into phone-readable cards. Keep one natural spoken take per segment. A camera can change framing during a take.

Introduce the following beats in order. Additional demonstration segments may repeat earlier roles. Use unique shot names, open with a single hook, then close with adjacent payoff and outro segments.

| beat | What viewers should see |
| --- | --- |
| hook | The surprise in motion. Finish the first spoken take within three seconds. |
| context | The minimum information needed for the bet. |
| prediction | A concrete choice with enough time to decide. |
| proof | The mechanism changing visibly. Name a checked event with a motion probe. |
| twist | Show what changes under a different condition. |
| payoff | Answer the opening question while showing the result. |
| outro | A spoken callback or next question over a distinct animated shot. Let the move settle before the cut. |

For proof, twist, payoff and outro, set `cue` to a named event inside the shot. Include `picture` and `audio` on every segment. For example, this excerpt defines one closing segment.

```json
{
  "shot": "gearClose",
  "beat": "outro",
  "cue": "gearTurn",
  "picture": "Track the level tank into a close-up of two gears. Settle on their contact point.",
  "audio": "A soft click as the teeth engage.",
  "cards": [{"text":"So what keeps the tanks level?"}]
}
```

Set `events.gearTurn` to `"gearClose@0.35"`. The fraction runs from 0 at the first frame through 1 at the last. Use these anchors for events, cover_frame, stills, holds and overlay note bounds. A note can also start at a named event. Fixed integer frames remain available for deliberate absolute timing. Update the actual Blender builder to consume these events. The planner schedules existing geometry and motion.

The default inter-take pause is 0.25 seconds. Set `pause_sec` and `pause_reason` on the preceding segment for a deliberate observation. Review gaps over 0.8 seconds. Unexplained gaps above 1.5 seconds fail. Allow at least 2.5 seconds including the closing tail for the outro. The planner leaves about 0.8 seconds after the last take.

Provide the source probe file `bridge.story.motion.json`. Run from the project root.

```sh
.venv/bin/python scripts/shorts_3d/run_product.py scripts/shorts_3d/bridge.story.json --plan-speech scripts/shorts_3d/bridge.json
.venv/bin/python scripts/shorts_3d/audit_script.py --plan scripts/shorts_3d/bridge.json
```

Choose a fresh output filename for each revision. The compiler preserves the source and copies the probe file. Review the copied motion windows against measured event positions before draft. They remain frame offsets. Check readable caption breaks, proof timing and physics before full preview. Keep the same Edge voice and rate during production. Default English is Brian at +4%. Recompile after editing text or voice settings. Change local card breaks for a fast caption before changing the whole voice.

Continue through the normal draft, preview, review, critic and final workflow using the compiled plan. Review `tmp/<slug>_preview/pacing.json`, play the ending both muted and with sound, and describe the answer, final movement and speech tail in the audio review. Decoded motion checks detect a static outro but cannot determine whether the picture explains the line. Legacy frame-authored plans receive diagnostics without automatic retiming.
