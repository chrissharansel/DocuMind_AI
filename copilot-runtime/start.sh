#!/bin/sh
set -eu

: "${COPILOT_CONNECTION_TOKEN:?COPILOT_CONNECTION_TOKEN must be set}"
: "${COPILOT_GITHUB_TOKEN:?COPILOT_GITHUB_TOKEN must be set}"

exec copilot-runtime \
  --server \
  --host 0.0.0.0 \
  --port "${COPILOT_RUNTIME_PORT:-4321}" \
  --session-idle-timeout "${COPILOT_SESSION_IDLE_TIMEOUT:-900}"
