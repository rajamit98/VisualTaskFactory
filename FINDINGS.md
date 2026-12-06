# Findings: Model Strengths and Weaknesses

**Benchmark:** 150 verified tasks (seed 42), 5 families × 3 difficulty levels. Temperature 0, one image + one question per call.
**Models:** Google `gemini-3.5-flash-lite` (via Gemini API, 6 Dec 2026) vs a random-guess baseline.
Raw answers: `data/results_*.jsonl` · tables: `data/report_*.md`

## Headline
| Model | Overall | bar_max | bar_compare | line_peak | pie_largest | shape_count |
|---|---|---|---|---|---|---|
| Random baseline | 20.0% | 16.1 | 36.7 | 17.2 | 20.0 | 10.0 |
| **Gemini 3.5 Flash-Lite** | **88.0%** | 100.0 | 96.7 | 100.0 | 90.0 | **53.3** |

By difficulty (Gemini): pie_largest falls 100 → 100 → **70%** (easy → medium → hard); shape_count is 60 → 80 → **20%**.

## Strengths
- **Reading bar and line charts is essentially solved** at this scale: 100% on tallest bar (even 8–10 bars with 3–12% gaps and 60° rotated labels) and 100% on line peaks, including 12-point lines with a grey distractor series.
- **Pairwise comparison is robust** (96.7%). Its one miss was a medium task (`bar_compare-medium-00126`).

## Weaknesses
1. **Counting is the clear failure mode: 53.3% overall, 20% on hard.** 14 of the 18 total errors are counting errors.
   - **Two-sided bias:** at low counts (2–6 targets) the model **over-counts by exactly 1** (6 of 6 easy/medium errors). At high counts (9–14 targets among 16 distractors) it mostly **under-counts by 1–2** (7 of 8 hard errors). This looks like a "regression to a typical count" bias, not random noise.
   - 3 of the 6 over-counts were green targets, which hints at possible confusion with a nearby hue (an inference to test with a hue-distance ablation).
2. **Near-equal pie slices:** 3 hard-pie errors (`00058`, `00118`, `00133`), where wedge shares differ by a few percent. The model picks a visually similar neighbouring wedge. Angle and area comparison is weaker than length comparison, which matches human perception research.
3. **Operational:** 6 of the first 150 calls hit HTTP 429 (rate limit). They were re-run once and all 6 answered. Raw `ERROR` rows are kept and scored as wrong, never silently dropped.

## What this means in practice
Trust the model for "which is biggest / when did it peak" chart questions. **Don't trust it for exact counts** (inventory, people, defects, PPE checks) or fine-grained share comparisons without a verifier or a second method.

## Reproduce
```bash
export GEMINI_API_KEY=...
python -m vtf evaluate --out data --model gemini:gemini-3.5-flash-lite
```
