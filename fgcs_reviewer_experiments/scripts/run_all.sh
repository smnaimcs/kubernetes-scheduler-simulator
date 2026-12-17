#!/usr/bin/env bash
# Master driver for FGCS reviewer experiments E1–E10.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXP_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${EXP_ROOT}/.." && pwd)"
export REPO_ROOT EXP_ROOT
export PYTHONPATH="${REPO_ROOT}/local_lib:${SCRIPT_DIR}:${PYTHONPATH:-}"
export MPLCONFIGDIR="${EXP_ROOT}/logs/.matplotlib_cache"
mkdir -p "${MPLCONFIGDIR}" "${EXP_ROOT}/logs" "${EXP_ROOT}/results/raw" \
         "${EXP_ROOT}/results/processed" "${EXP_ROOT}/plots" "${EXP_ROOT}/workloads"

cd "${EXP_ROOT}"

run_one() {
  local id="$1"
  local shname="$2"
  local log="${EXP_ROOT}/logs/E${id}.log"
  echo "========== E${id}: ${shname} =========="
  bash "${SCRIPT_DIR}/${shname}" 2>&1 | tee "${log}"
  echo "E${id} finished OK"
}

run_one 1  E1_multiseed.sh
run_one 2  E2_openb_replay.sh
run_one 3  E3_ablation.sh
run_one 4  E4_baselines.sh
run_one 5  E5_weight_sensitivity.sh
run_one 6  E6_churn.sh
run_one 7  E7_workload_distribution.sh
run_one 8  E8_cpu_fallback.sh
run_one 9  E9_determinism.sh
run_one 10 E10_latency.sh

echo "========== Plotting =========="
python3 "${SCRIPT_DIR}/plot_all.py" 2>&1 | tee "${EXP_ROOT}/logs/plots.log"

echo "========== ALL EXPERIMENTS COMPLETE =========="
