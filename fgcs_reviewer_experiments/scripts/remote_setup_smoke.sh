#!/usr/bin/env bash
# Remote setup: Python deps + (re)build simon + smoke test.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXP_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [[ -f "${EXP_ROOT}/.env" ]]; then
  # shellcheck disable=SC1091
  set -a; source "${EXP_ROOT}/.env"; set +a
fi

SSH_HOST="${SSH_HOST:-srahman@10.100.222.161}"
: "${SSH_PASS:?Set SSH_PASS}"
SSH=(sshpass -p "${SSH_PASS}" ssh -o StrictHostKeyChecking=no "${SSH_HOST}")

"${SSH[@]}" 'bash -s' << 'REMOTE'
set -euo pipefail
cd "$HOME/kubernetes-scheduler-simulator"
echo "Host: $(hostname)  Go: $(go version)  Python: $(python3 --version)"
mkdir -p fgcs_reviewer_experiments/logs

python3 -m pip install --user -q matplotlib numpy pandas seaborn PyYAML 2>&1 | tail -5 || true

if [[ ! -x bin/simon ]]; then
  echo "Building simon..."
  if [[ ! -d vendor ]]; then
    go mod vendor
  fi
  make
fi
ls -la bin/simon

echo "==> Smoke test (simon apply)"
./bin/simon apply -f example/test-cluster-config.yaml -s example/test-scheduler-config.yaml \
  2>&1 | tee fgcs_reviewer_experiments/logs/smoke_simon.log | tail -20
echo "SMOKE_OK"
REMOTE
