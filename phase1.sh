#!/bin/bash
set -e
source .venv/bin/activate
mkdir -p outputs data/{features,splits,profiles}
export MPLCONFIGDIR="$PWD/outputs/mpl"
time python -m src.feature_extraction.fields
python -m src.data.audit
python -m src.profiling.profiles
python -m src.feature_extraction.published
python -m src.evaluation.benchmark
python -m pytest -q tests/test_phase1.py
