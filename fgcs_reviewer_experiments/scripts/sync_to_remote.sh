#!/usr/bin/env bash
# Sync fgcs_reviewer_experiments into the remote simulator clone.
# Password from SSH_PASS env or fgcs_reviewer_experiments/.env (never commit .env).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXP_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${EXP_ROOT}/.." && pwd)"

if [[ -f "${EXP_ROOT}/.env" ]]; then
  # shellcheck disable=SC1091
  set -a; source "${EXP_ROOT}/.env"; set +a
fi

SSH_HOST="${SSH_HOST:-srahman@10.100.222.161}"
: "${SSH_PASS:?Set SSH_PASS env var or put it in fgcs_reviewer_experiments/.env}"

SSH=(sshpass -p "${SSH_PASS}" ssh -o StrictHostKeyChecking=no "${SSH_HOST}")
RSYNC=(sshpass -p "${SSH_PASS}" rsync -avz -e "ssh -o StrictHostKeyChecking=no")

# Resolve remote HOME without expanding ~ on the local machine
REMOTE_HOME="$("${SSH[@]}" 'echo $HOME')"
REMOTE_CLONE="${REMOTE_HOME}/kubernetes-scheduler-simulator"
REMOTE_LINK="${REMOTE_HOME}/fgcs_reviewer_experiments"

echo "==> Remote HOME=${REMOTE_HOME}"
echo "==> Ensuring remote clone exists at ${REMOTE_CLONE}"
"${SSH[@]}" "mkdir -p '${REMOTE_CLONE}/fgcs_reviewer_experiments'"

echo "==> Rsync experiment package"
"${RSYNC[@]}" \
  --delete \
  --exclude '.env' \
  --exclude 'logs/*.log' \
  "${EXP_ROOT}/" \
  "${SSH_HOST}:${REMOTE_CLONE}/fgcs_reviewer_experiments/"

echo "==> Symlink ${REMOTE_LINK} -> ${REMOTE_CLONE}/fgcs_reviewer_experiments"
"${SSH[@]}" "ln -sfn '${REMOTE_CLONE}/fgcs_reviewer_experiments' '${REMOTE_LINK}'"

echo "==> Rsync essential code (pkg/cmd/example; skip vendor/data/bin)"
"${RSYNC[@]}" \
  "${REPO_ROOT}/pkg" "${REPO_ROOT}/cmd" "${REPO_ROOT}/example" \
  "${REPO_ROOT}/Makefile" "${REPO_ROOT}/go.mod" "${REPO_ROOT}/go.sum" \
  "${REPO_ROOT}/requirements.txt" \
  "${SSH_HOST}:${REMOTE_CLONE}/"

echo "Sync complete."
"${SSH[@]}" "ls -la '${REMOTE_LINK}/scripts' | head; test -x '${REMOTE_CLONE}/bin/simon' && echo SIMON_OK"
