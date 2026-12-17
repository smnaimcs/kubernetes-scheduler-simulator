#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXP_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${EXP_ROOT}/.." && pwd)"
export REPO_ROOT EXP_ROOT
export PYTHONPATH="${REPO_ROOT}/local_lib:${SCRIPT_DIR}:${PYTHONPATH:-}"
export MPLCONFIGDIR="${EXP_ROOT}/logs/.matplotlib_cache"
mkdir -p "${MPLCONFIGDIR}" "${EXP_ROOT}/logs" "${EXP_ROOT}/results/raw" "${EXP_ROOT}/results/processed" "${EXP_ROOT}/plots"
cd "${EXP_ROOT}"
python3 "${SCRIPT_DIR}/E7_workload_distribution.py"
