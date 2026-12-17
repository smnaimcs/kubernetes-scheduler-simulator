#!/usr/bin/env bash
# Launch run_all.sh inside a named tmux session on the remote host.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXP_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [[ -f "${EXP_ROOT}/.env" ]]; then
  # shellcheck disable=SC1091
  set -a; source "${EXP_ROOT}/.env"; set +a
fi

SSH_HOST="${SSH_HOST:-srahman@10.100.222.161}"
: "${SSH_PASS:?Set SSH_PASS}"
TMUX_SESSION="${TMUX_SESSION:-fgcs_reviewer_exps}"
SSH=(sshpass -p "${SSH_PASS}" ssh -o StrictHostKeyChecking=no "${SSH_HOST}")

"${SSH[@]}" bash -s << REMOTE
set -euo pipefail
SESSION='${TMUX_SESSION}'
cd "\$HOME/kubernetes-scheduler-simulator/fgcs_reviewer_experiments"
mkdir -p logs
if tmux has-session -t "\$SESSION" 2>/dev/null; then
  echo "Session \$SESSION already exists; attaching not required. Kill with: tmux kill-session -t \$SESSION"
  exit 0
fi
tmux new-session -d -s "\$SESSION" "bash scripts/run_all.sh 2>&1 | tee logs/run_all.log; echo DONE > logs/run_all.done"
echo "Started tmux session: \$SESSION"
tmux ls
REMOTE
