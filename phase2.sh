#!/bin/bash
set -e
source .venv/bin/activate
export MPLCONFIGDIR="$PWD/outputs/mpl"
export NUMBA_CACHE_DIR="$PWD/outputs/numba"
python -m src.profiling.eda
python -m src.embeddings.extract_embeddings
python -m src.evaluation.benchmark --full
python -m src.evaluation.interpret
python -m src.evaluation.figures
python -m src.evaluation.report
python -m pytest -q
(cd frontend && npm run build)
