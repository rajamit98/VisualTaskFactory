#!/usr/bin/env bash
# End-to-end pipeline. Usage: bash run_all.sh [OUT_DIR]   (set GEMINI_API_KEY to add a real model)
set -euo pipefail
OUT=${1:-out}
echo "== 1. generate + verify gate ==";  python -m vtf generate --out "$OUT" --n 150 --seed 42
echo "== 2. re-verify from pixels ==";    python -m vtf verify --out "$OUT"
echo "== 3. determinism ==";              python -m vtf determinism --out "$OUT" --n 30
echo "== 4. mutation testing ==";         python -m vtf mutation --out "$OUT"
echo "== 5. unit tests ==";               python tests/test_vtf.py
echo "== 6. random baseline ==";          python -m vtf evaluate --out "$OUT" --model random
if [ -n "${GEMINI_API_KEY:-}" ]; then
  echo "== 7. Gemini evaluation ==";      python -m vtf evaluate --out "$OUT" --model "gemini:${GEMINI_MODEL:-gemini-3.5-flash-lite}"
fi
echo "Done. Reports in $OUT/"
