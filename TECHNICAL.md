# Technical Explanation: Visual Task Factory

**Innodata AI Hackathon 2026, Track 2 (Visual Problem & Model Evaluation). Team SoloNex: Amit Kumar Choudhary**

## 1. Problem and practical impact
Business documents, dashboards, safety reports and invoices are full of **charts and counted objects**. A multimodal model that misreads which bar is tallest, which month peaked, or how many items are present gives confidently wrong answers. Hand-labelled chart benchmarks are slow to build, leak into training data, and their labels are themselves error-prone. **Visual Task Factory** generates unlimited fresh, verified chart and counting tasks on demand, at controlled difficulty. Teams can then measure *where* a model's visual reasoning breaks before they trust it in production.

**Image family:** synthetic business-style charts (bar, line, pie) and object-counting scenes.

## 2. Pipeline design
1. **Generator** (`vtf/generators.py`): each family samples parameters from a seeded RNG (labels, values, colours, layout), renders with matplotlib, and derives the answer from those parameters.
2. **Independent verifier** (`vtf/verify.py`): re-derives the answer from the PNG alone with colour masks, extents, areas, connected components and fill ratio (circles ≈0.785, squares ≈1.0). It never reads the stored answer. **Acceptance gate:** a task is kept only if the parameter answer equals the pixel answer; otherwise it is rejected and logged.
3. **Variation analysis** (`variation.json`): unique image hashes, distinct answers and answer entropy per family, and difficulty mix.
4. **Evaluator** (`vtf/models.py`, `vtf/scoring.py`): model adapters at temperature 0, plus a deterministic answer parser (exact option match, else a single-option mention, else unparseable; counts use the first integer). Reports accuracy by family × difficulty and lists failure cases.
5. **Validation tooling:** re-verification, determinism check, mutation testing, unit tests, and an end-to-end `run_all.sh` plus Dockerfile.

## 3. Task-variation strategy
Variation is **structural, not cosmetic**. Each difficulty level changes what the model must perceive:

| Family | Easy | Medium | Hard |
|---|---|---|---|
| bar_max | 3–4 bars, gap ≥25% | 5–7 bars, gap ≥10%, gridlines, 30° labels | 8–10 bars, gap 3–12%, gridlines, 60° labels |
| bar_compare | far-apart values | moderate | the two closest bars |
| line_peak | 6 points, 1 series | 9 points | 12 points + grey distractor series + legend |
| pie_largest | 3–4 wedges | 6 wedges | 8–10 wedges with near-equal shares, random rotation |
| shape_count | 1–4 targets, few distractors | 4–8 targets | up to 14 targets, 16 distractors incl. same-colour squares |

Labels come from a 20-word vocabulary (sampled without replacement), and colours, positions and answer positions are shuffled. In the seed-42 run, all 150 images are unique and the open families have 12–16 distinct answers (3.3–3.9 bits of entropy), so a model cannot win by guessing a frequent answer.

## 4. Core assumptions
- Charts use distinct, known colours per series (`render_meta`); the verifier uses that mapping but never the answer.
- Ground truth is unambiguous by construction: ties are re-sampled, and the minimum gap at hard level is still visible at 100 dpi.
- A task the verifier cannot confirm (e.g. markers overlapping) is **dropped rather than fixed by hand**. No manual corrections were made to any output.

## 5. Reused components
Python 3.11, matplotlib (rendering), NumPy + SciPy `ndimage` (segmentation and connected components), Pillow (images), requests (model APIs). No external datasets, and no pretrained models inside the pipeline.

## 6. Model choices
- **Random baseline**: the chance floor (20.0% on this set), so any model score has a reference.
- **Google Gemini** (`gemini-3.5-flash-lite`, REST, temperature 0): a fast, low-cost multimodal model of the kind used for high-volume document and dashboard reading. Any Gemini model id can be passed (`gemini:<model>`).
- **Any OpenAI-compatible vision model** (OpenAI, OpenRouter, vLLM) through one adapter, so judges can plug in their own.

## 7. Validation evidence (seed 42)
| Check | Result | Evidence file |
|---|---|---|
| Verification gate | 151 generated → 150 accepted, 1 rejected (`line_peak-hard-00087`) | `data/generation_stats.json` |
| Re-verification from pixels | 150/150 OK, 0 mismatches | `python -m vtf verify` |
| Determinism | 30/30 byte-identical with the same seed; 0 overlap with a new seed; fresh-directory rebuild gives identical images | `data/determinism.json` |
| **Mutation testing** | M1 wrong labels: **150/150 killed (100%)**. M2 image tampering (erase a target circle, shrink the winning bar, remove the winning wedge or peak marker): **150/150 killed (100%)** | `data/mutation_report.json` |
| Unit tests | All pass (every family × difficulty; corrupted truth rejected) | `tests/test_vtf.py` |
| End-to-end run | `run_all.sh` completes in ~36 s on CPU | `data/logs/run_all.log` |

## 8. Findings
See `FINDINGS.md` (model strengths and weaknesses by family and difficulty, with failure examples).

## 9. Tools declaration
The pipeline code was written with AI coding assistance (Hark, an AI assistant). Gemini is used only as a **model under evaluation**, never to generate or verify ground truth.

## 10. Limitations and next steps
Chart styles are matplotlib-only. Next steps: more models (Gemini 3.5 Flash, GPT), table lookup, chart value reading with numeric tolerance, spatial relations, real-document styling and noise augmentation (JPEG, blur, rotation).
