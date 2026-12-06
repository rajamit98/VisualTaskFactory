# Visual Task Factory (Innodata AI Hackathon 2026, Challenge 02)

**Team:** SoloNex (Amit Kumar Choudhary). Docs: [TECHNICAL.md](TECHNICAL.md) · [FINDINGS.md](FINDINGS.md)

A reusable pipeline that **generates synthetic visual tasks**, **independently verifies every answer from the pixels**, and **evaluates multimodal AI models** to show where they succeed or struggle.

```
seed ──► generator (matplotlib) ──► image + question + ground truth (from parameters)
                                         │
                                         ▼
                        pixel verifier (colour segmentation, connected components)
                        re-derives the answer from the PNG alone
                                         │
                      agree? ── yes ──► accepted into benchmark (tasks.jsonl)
                                └─ no ──► rejected (logged in generation_stats.json)
                                         │
                                         ▼
           evaluator ──► model adapters (Gemini / any OpenAI-compatible / random baseline)
                     ──► deterministic parser + scorer ──► report (family × difficulty)
```

## Why it is trustworthy

1. **Two independent sources of truth.** The answer comes from the generating parameters (e.g. bar values). A separate verifier, which never reads that answer, re-derives it from the rendered image using colour masks and connected-component analysis. A task is accepted only if both agree.
2. **The verifier catches bad tasks.** In the seed-42 run, 151 tasks were generated and 1 was rejected (`line_peak-hard-00087`, where an overlapping distractor made the peak marker ambiguous). The unit test also corrupts every family's ground truth and confirms the verifier rejects it.
3. **Deterministic.** Each task is fully defined by `(family, difficulty, seed)`. Regenerating with the same seed gives byte-identical images (30/30 SHA-256 matches); a different seed gives 0 overlap.

## Task families (5) × difficulty (3)

| Family | Question | Difficulty knobs |
|---|---|---|
| `bar_max` | Which category has the tallest bar? | 3→10 bars, top-2 gap 25%→3–12%, gridlines, rotated labels |
| `bar_compare` | Is bar A taller than bar B? | hard = the two closest bars |
| `line_peak` | Which month is the peak of the red-marker line? | 6→12 points, grey distractor series + legend |
| `pie_largest` | Which pie segment is largest? | 3→10 wedges, close shares, random rotation |
| `shape_count` | How many <colour> circles? (squares don't count) | 1→14 targets, 3→16 distractors, same-colour squares |

**Meaningful variation (seed 42, 150 tasks):** 150/150 unique images; distinct answers per family: bar_max 16, line_peak 12, pie_largest 16, shape_count 13, bar_compare 2 (yes/no); answer entropy 3.3–3.9 bits for open families (`data/variation.json`).

## Quick start

```bash
docker build -t vtf . && docker run --rm -e GEMINI_API_KEY vtf   # whole pipeline in Docker
```

Or locally:

```bash
pip install -r requirements.txt
python -m vtf generate --out data --n 150 --seed 42   # generate + verify
python -m vtf verify --out data                       # re-verify every task from pixels
python -m vtf determinism --out data --n 30           # reproducibility check
python -m vtf mutation --out data                     # mutation testing
python -m vtf evaluate --out data --model random      # chance baseline
export GEMINI_API_KEY=...                              # real model
python -m vtf evaluate --out data --model gemini:gemini-3.5-flash-lite
export OPENAI_API_KEY=... [OPENAI_BASE_URL=...]        # any OpenAI-compatible vision model
python -m vtf evaluate --out data --model openai:gpt-4o-mini
python tests/test_vtf.py                               # unit tests
```

## Outputs

| File | What it holds |
|---|---|
| `data/tasks.jsonl` | One task per line: question, answer, options, generating params, verifier answer, seed, image SHA-256 |
| `data/images/*.png` | Rendered task images |
| `data/generation_stats.json` | Generated / accepted / rejected counts and rejected IDs |
| `data/variation.json` | Unique images, distinct answers, answer entropy, difficulty mix |
| `data/determinism.json` | Same-seed and different-seed reproducibility results |
| `data/report_<model>.md/.json` | Accuracy by family × difficulty, unparseable count, sample failures |
| `data/results_<model>.jsonl` | Every raw model answer, parsed prediction, correctness and latency |
| `samples/sample_tasks.png` | Gallery of sample tasks with truth and verifier answers |

## Validation evidence (included in this repo)

- `python -m vtf verify`: **150/150** tasks re-verified from pixels, 0 mismatches.
- Generation: **151 generated, 150 accepted, 1 rejected** by the verifier.
- Determinism: **30/30** identical with the same seed, **0** overlap with a different seed.
- Unit tests: every family × difficulty verifies, and corrupted ground truth is rejected for all 5 families.
- Mutation testing (`python -m vtf mutation`): wrong labels **150/150 killed**, image tampering **150/150 killed**.
- End-to-end: `bash run_all.sh` (or `docker build -t vtf . && docker run --rm vtf`) runs everything in ~36 s; log in `data/logs/run_all.log`.
- Random baseline: **20.0%** overall (`data/report_random-baseline.md`). This is the chance floor that a real model's score is compared against.

## Scoring

Answers are parsed deterministically: labels are matched after lower-casing and stripping punctuation, or accepted when exactly one valid option is mentioned (`"The answer is **Maple**"` → Maple; `"Maple or Pine"` → unparseable, scored wrong). Counts take the first integer. Temperature is 0 for all model calls.

## Extending

Add a function to `vtf/generators.py` that returns `question, answer, answer_type, options, params, render_meta`, add a matching branch to `vtf/verify.py`, then register it in `FAMILIES`. The rest of the pipeline (verification gate, variation stats, evaluation, reports) works unchanged.

## Limitations and next steps

- Real-model results so far: Gemini 3.5 Flash-Lite at 88.0% (see FINDINGS.md). Add more models with the `evaluate` command.
- Next families planned: table cell lookup, map/grid spatial relations, chart value reading with numeric tolerance.
