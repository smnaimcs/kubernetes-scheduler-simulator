#!/bin/bash
set -e

echo "=== STARTING FULL EXPERIMENTAL REVISION SUITE ==="
export PYTHONPATH=$(pwd)/local_lib:$PYTHONPATH
export MPLCONFIGDIR=/tmp/matplotlib_cache

mkdir -p results figures tables logs analysis

echo "Step 1: Generating Workloads and Running Experiments E1-E8..."
python3 experiments/run_experiment.py | tee logs/phase2.log

echo "Step 2: Plotting Publication Figures F1-F10 (300 DPI PDF)..."
python3 experiments/plot_results.py | tee logs/phase3.log

echo "Step 3: Generating LaTeX Booktabs Tables T1-T11..."
python3 experiments/generate_tables.py | tee logs/phase4.log

echo "=== ALL EXPERIMENTS AND ASSETS GENERATED SUCCESSFULLY ==="
