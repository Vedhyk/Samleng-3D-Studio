# Adaptive effort and production measurements

Use one run per video from the repository root. The coordinator owns the timeline, render commands, moving preview, audio, approvals and delivery. Keep unrelated work out of this thread while measuring. Workers run sequentially in separate GPT-6.3 Astra CLI sessions. They share project files, so give them a short handoff with the exact relevant paths, user constraints and allowed edits. Never send credentials. The desktop effort stays unchanged.

## Start and route

Start before topic selection. Use a provisional slug for a random subject. Preserve the returned ID across shell calls. For an existing active production use its ID instead of starting again.

```sh
V=scripts/shorts_3d/video_run.py
RUN=$(.venv/bin/python "$V" start water-bridge)
echo "$RUN"
.venv/bin/python "$V" direction "$RUN" <<'BRIEF'
Develop three visual concepts for a 64-second water bridge explainer. Choose one and explain the proof shot, camera path and physical constraints. Return planning notes only.
BRIEF
```

Choose the stage by task. The runner selects effort. Use the smallest number of sessions that covers the work. Group related work in one brief. A fresh session incurs startup and context costs.

| Stage | Effort | Scope |
|---|---|---|
| topic | Medium | Open-ended story selection when needed |
| direction | XHigh | New visual concept, proof and creative brief |
| script | High | Standalone storyboard or narration pass |
| build | High | Manifest, modeling, animation, lighting and camera implementation |
| physics | XHigh | Difficult simulation or mechanical motion |
| camera | High | Separate framing or lighting work |
| inspect | XHigh | Independent visual critique of actual preview sheets and decoded frames |
| fix | High | Targeted corrections |
| minor | Medium | Small caption, timing or metadata corrections |
| verify | Low | Routine delivery review requiring judgment |
| troubleshoot | Max | Unresolved blocker after a relevant implementation attempt |

For a new original explainer use direction, build and inspect by default. Give inspect specific image paths and require observed frame evidence. For template builds keep the existing app workflow and route only creative work or inspection that is needed. For revisions start with the appropriate correction. Use local commands directly for deterministic probes, Blender, encoding and tests. Keep the normal run_product.py commands, motion checks and sound review. A completed worker process never grants approval.

## Corrections and delivery

A round is a batch of changes prompted by inspection or user feedback. Use `--round r1` on every corrective stage in the first batch, including retries and escalation. Increment only after reinspection finds more defects. Count local corrections with `correction` if no worker handled the batch. Exclude unchanged renders, repeated checks and infrastructure retries. Never limit quality passes to meet a cost target.

```sh
.venv/bin/python "$V" fix "$RUN" --round r1 < tmp/bridge-fix-brief.txt
.venv/bin/python "$V" status "$RUN"
.venv/bin/python "$V" finish "$RUN" --video promo-video/export/water-bridge-64s.mp4
```

Use `correction "$RUN" --round r1` for a local batch. Use `abort "$RUN"` if production ends without delivery. For revision-only deliverables without a final MP4, keep the run open until delivery or abort with an explanation. If a stage fails, check its output and any partial edits before retrying. If CLI access is unavailable, continue locally at the host effort and disclose the limitation. Never silently substitute a model. The runner prefers the ChatGPT bundled CLI on macOS, then PATH. SAMLENG_CODEX_BIN can select a compatible executable.

Finish after verifying the final file. Report elapsed time, total tokens including cached input, API-equivalent USD and correction rounds from the JSON in `promo-video/export/production-reports/`. Time spans start to finish including waits. Usage covers worker sessions and the coordinator's logged requests between start and finish, excluding the final chat response. Keep separate productions in separate threads or non-overlapping windows. Missing logs, unsupported pricing or incomplete telemetry can leave totals partial or cost null. Disclose this and never treat missing values as zero. Prices use Standard API rates at the recorded date. Actual subscription charges, electricity and third-party costs are outside this report.
