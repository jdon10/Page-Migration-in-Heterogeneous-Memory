#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/run_experiments.py "$@"
.venv/bin/python scripts/plot_results.py
