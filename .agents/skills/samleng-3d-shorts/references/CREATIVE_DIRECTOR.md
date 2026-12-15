# Creative Director Gate (V5 Pre-Code Rule)

Before writing any Blender Python scene or builder code for a new subject, the AI **MUST** complete the Creative Director brief and record it in the episode plan at the top level under `"creative_brief"` (validated by `scripts/shorts_3d/creative_director.py`).

## 1. Minimum 3 Concept Options
Generate at least **3 distinct visual/explanatory concepts** for the subject and score each on accuracy, visual clarity, and 3D motion potential before selecting one:
- Example (Coffee Machine):
  1. Internal boiler & pump pressure build-up
  2. Water path from reservoir -> thermoblock -> portafilter -> cup
  3. How grind size changes extraction flow resistance

## 2. Seven Mandatory Creative Questions
| Field | Question |
|---|---|
| `curiosity` | Why does the viewer want to know the answer? |
| `visual_hook` | With audio muted in the first 1 second, what is immediately understood? |
| `hidden_mechanism` | What happens inside that normal people cannot see? |
| `visual_proof` | Which exact frame/shot proves the explanation visually? |
| `creative_differentiation` | What makes this episode distinct from prior episodes? |
| `payoff` | What concrete engineering takeaway does the viewer leave with? |
| `weakest_shot` | Which shot is currently weakest and should be improved first? |

## 3. Research & Viral Script Audit (Recommended before rendering)
- `trend_signal`: `{ "query": "...", "source": "google_trends|youtube_suggest", "competitor_gap": "..." }` from `scripts/shorts_3d/trend_research.py`.
- `sources`: list of credible engineering/patent/diagram URLs or references backing quantitative claims.
- Run `.venv/bin/python scripts/shorts_3d/audit_script.py --plan <plan.json>` to verify hook timing, pivot cadence, concrete numbers, WPM, and zero AI tells before Blender rendering.
