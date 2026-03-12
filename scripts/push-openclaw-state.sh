#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 3 ]]; then
  echo "usage: $0 <bridge_url> <bridge_secret> <agent_id> [display_name] [state_key] [detail] [model]"
  exit 1
fi

BRIDGE_URL="$1"
BRIDGE_SECRET="$2"
AGENT_ID="$3"
DISPLAY_NAME="${4:-$AGENT_ID}"
STATE_KEY="${5:-idle}"
DETAIL="${6:-}"
MODEL="${7:-}"
UPDATED_AT="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"

curl --fail --silent --show-error \
  -X POST "${BRIDGE_URL%/}/api/openclaw/agent-state" \
  -H "Content-Type: application/json" \
  -H "X-OpenClaw-Secret: ${BRIDGE_SECRET}" \
  -d @- <<JSON
{
  "agent_id": "${AGENT_ID}",
  "display_name": "${DISPLAY_NAME}",
  "state_key": "${STATE_KEY}",
  "detail": "${DETAIL}",
  "model": "${MODEL}",
  "updated_at": "${UPDATED_AT}"
}
JSON
