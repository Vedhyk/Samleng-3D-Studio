# Engineering stories

## Select a visual question

For an open brief, compare at least three different subjects across settings. Before choosing, check demand and search phrasing with `trend_research.py` (Google Trends RSS + YouTube search autocomplete) and inspect existing YouTube Shorts on the same topic to spot a 3D cutaway gap (topics with high search interest but only 2D or talking-head explainers). Check the recent episode list and available exports to avoid repeating the last premise.

```sh
.venv/bin/python scripts/shorts_3d/trend_research.py --geo US --query "how <topic> works"
```

For each candidate, describe one silent opening image, an everyday expectation it breaks, a consequence for someone in the scene, and a final shot that could settle the question. Prefer the clearest contradiction with a credible source, real search demand, and a feasible 3D demonstration. Break ties with variety and the strength of the transformation. Technical complexity alone is a weak reason to pick a topic.

Favor scenes a viewer can describe before learning a technical term. If the only surprise is a moving component on a bench, look for its larger consequence or choose another topic. A named topic stays fixed. For a small mechanism, open on the machine, journey or human task it changes.

Record the shortlist and rationale in the plan under `creative_brief.topic_selection` for open briefs. Then compare three ways to explain the **chosen** subject under `creative_brief.concepts` and answer the seven questions in [Creative Director](CREATIVE_DIRECTOR.md). The shortlist is editorial guidance. The existing validator checks the concept selection and seven answers. Never turn a creative judgment into a predicted view count or viral score.

## What to borrow from the four reference films

| Reference | Transferable choice |
|---|---|
| Circular waterfront tower | Reveal a strange silhouette against an ordinary skyline. Peel back the facade, show what supports the opening, then return to the skyline with the lights on. |
| Articulated motorcycle | Start with a recognizable vehicle, change one thing and test it in motion. Alternate the rider's problem with a close view of the joint causing it. |
| Rooftop ski slope | Place two seemingly incompatible uses in one neighborhood. Follow a material or energy path inside, then show what people can do outside. |
| Top-down tower | Start with a cramped site and neighbors. Let each construction constraint motivate the next operation. Keep the same street visible as the structure grows. |

Use these as storytelling examples. Develop fresh geometry, narration, choreography and camera positions. No reference downloads are needed for later episodes.

## Build a chain of consequences

1. Open mid-action. Make the odd relationship visible in the first second, or show a familiar object undergoing an unexpected change. Establish the question in the first few seconds without an intro.
2. Show what someone would normally try. Make the constraint visible in the same view, such as a mast reaching a low span. Give the viewer time to anticipate the result.
3. Change the design on screen. Reveal the next real constraint created by that choice, then show how the design handles it. When two genuine attempt, failure and fix cycles exist, record them in `creative_brief.failure_loops` using `attempt`, `failure` and `fix`. Otherwise describe the actual sequence in the shot plan. Avoid invented failures.
4. End with the original question answered by action. Bring back the opening viewpoint, repeat the test under comparable conditions and let the viewer see who benefits. A finished beauty shot can follow the proof.

Research real projects before scripting. Identify observed features, engineering inferences, schematic construction order and alternative designs. Frame a fictional trial as “What if…?” Keep it distinct from a documented historical event. Cite sources for dimensions and claims. Never invent a rejected proposal to fill a beat.

## Direct the world and the edit

Establish geography with a landmark, people or moving vehicles. Carry a recognizable element across wide views, sections and detail shots. Anchor motion to the build sequence, load path or route. Keep the camera steady through the decisive contact or crossing. Use purposeful tracking between those moments. Show enough thickness, joints, foundations and surrounding activity to explain the scale.

Use conversational narration. Let the action introduce the engineering term. Time concise captions to speech, emphasize pivotal words selectively and reserve a clear region for labels. Leave room for the sound of an event. Cut repeated explanations before extending the runtime.

For architecture or transport, choose visible moving landmarks such as a deck segment or vehicle with a clear face for the motion probe. Test the actual relationship separately in Blender, such as simultaneous horizontal overlap and positive vertical clearance. Tie audio checks to real events. Follow [Product direction and review](PRODUCT_DIRECTION.md) and [Run product](RUN_PRODUCT.md).

During review, inspect the opening muted, each transition from problem to solution, the weakest shot and the final proof at phone size. Record the exact frames where the constraint and its resolution can be seen. If an orbit, label or voiceover carries the entire explanation, revise the geometry or action and inspect the new encode.

## Lessons from the water bridge

Use the Veluwemeer episode as a worked example of staging. Its alternating tests changed what the viewer could predict. A low span blocked a mast, a lifting span stopped the cars, then a cutaway showed both moving together. For the next subject, find its own conflict and preserve a common visual reference through the alternatives.

- **Make the goal visible early.** At F22 the car and sail aligned. At F1666 the same composition returned after the viewer understood the channel floor. Let the second view reveal new evidence. A pause in speech can make that evidence easier to follow.
- **Build beyond the crop.** Show where a section ends, what carries the load and where each route continues. At the widest camera position, check for roads ending in empty terrain, a missing shoreline, repeating props and background traffic that vanishes. Keep secondary motion subordinate to the proof.
- **Distinguish the experiment from the real site.** Label hypothetical alternatives while they play. Show the actual arrangement separately. Explain schematic distances, invented details and compressed sequences in the delivery notes.
- **Keep the test physically meaningful.** For a crossing, compare the moving footprints at the same time and measure the vertical gap using evaluated geometry. Check the approach and exit as well. A vehicle visible beneath a distant object in projection alone can give a false impression of overlap.

Use [shot checks](SHOT_CHECKS.md) for the full route and the decoded edit. Do not reuse this episode's camera timetable, props or plot as defaults.
