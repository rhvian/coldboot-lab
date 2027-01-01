#!/bin/bash
set -e
LOG="/path/to/ep12_minicpm_o55/02_assets/bench_results/step2_live_log.txt"
mkdir -p "$(dirname "$LOG")"
exec > >(tee "$LOG") 2>&1
python3 -u /path/to/ep12_minicpm_o55/00_scripts/step2_bench_22gb_ab.py
