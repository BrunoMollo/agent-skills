#!/usr/bin/env bash
set -euo pipefail

CLICKUP_TOKEN="$(op read "op://Private/ClickUp API/token")"
API_BASE="https://api.clickup.com/api/v2"

usage() {
  cat <<'EOF'
Usage:
  clickup.sh read-task <ticket-id>
  clickup.sh read-comments <ticket-id>
  clickup.sh comment <ticket-id> <text>
EOF
  exit 1
}

cmd="${1:-}"
[[ -z "$cmd" ]] && usage
shift

case "$cmd" in
  read-task)
    ticket_id="${1:?missing ticket-id}"
    curl -sS -H "Authorization: ${CLICKUP_TOKEN}" \
      "${API_BASE}/task/${ticket_id}?include_subtasks=true&include_markdown_description=true" \
      | jq '{
          id,
          name,
          status: .status.status,
          url: ("https://app.clickup.com/t/" + .id),
          markdown_description,
          referenced_ticket_ids: [((.markdown_description // .description // "") | scan("clickup\\.com/t/(?:[0-9]+/)?([0-9a-z]{9})"))[0]] | unique,
          linked_tasks,
          subtasks: [.subtasks[]? | {id, name, status: .status.status}]
        }'
    ;;

  read-comments)
    ticket_id="${1:?missing ticket-id}"
    curl -sS -H "Authorization: ${CLICKUP_TOKEN}" \
      "${API_BASE}/task/${ticket_id}/comment" \
      | jq '[.comments[] | {user: .user.username, date, comment_text}]'
    ;;

  comment)
    ticket_id="${1:?missing ticket-id}"
    text="${2:?missing comment text}"
    payload="$(jq -n --arg text "$text" '{comment_text: $text}')"
    curl -sS -X POST \
      -H "Authorization: ${CLICKUP_TOKEN}" \
      -H "Content-Type: application/json" \
      -d "$payload" \
      "${API_BASE}/task/${ticket_id}/comment" \
      | jq '{id, hist_id, date}'
    ;;

  *)
    usage
    ;;
esac
