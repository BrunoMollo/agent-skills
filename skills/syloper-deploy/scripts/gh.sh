#!/usr/bin/env bash
set -euo pipefail

GH_TOKEN="$(gh auth token --user brunomollo-syloper)"
export GH_TOKEN

usage() {
  cat <<'EOF'
Usage:
  gh.sh compare <owner/repo> <base> <head>
  gh.sh create-pr <owner/repo> <base> <head> <title> [body_file]
  gh.sh auto-merge <owner/repo> <pr-number> <on|off>
  gh.sh close-pr <owner/repo> <pr-number> <comment>
EOF
  exit 1
}

cmd="${1:-}"
[[ -z "$cmd" ]] && usage
shift

case "$cmd" in
  compare)
    repo="${1:?missing owner/repo}"
    base="${2:?missing base branch}"
    head="${3:?missing head branch}"

    compare_json="$(gh api "repos/${repo}/compare/${base}...${head}")"
    base_commits="$(gh api "repos/${repo}/commits?sha=${base}&per_page=50" --jq '.[].commit.message | split("\n")[0]')"

    echo "$compare_json" | jq --arg base_commits "$base_commits" '
      def extract_ids: [scan("#[0-9a-z]{9}") | ltrimstr("#")] | unique;
      ($base_commits | extract_ids) as $in_base |
      ([.commits[].commit.message | split("\n")[0] | select(startswith("Merge pull request") | not)]) as $non_merge |
      ($non_merge | join("\n") | extract_ids) as $pr_ids |
      {
        ahead_by,
        behind_by,
        non_merge_commits: $non_merge,
        ticket_ids_new: ($pr_ids - $in_base),
        ticket_ids_already_in_base: ($pr_ids - ($pr_ids - $in_base))
      }
    '
    ;;

  create-pr)
    repo="${1:?missing owner/repo}"
    base="${2:?missing base branch}"
    head="${3:?missing head branch}"
    title="${4:?missing title}"
    body_file="${5:-}"

    if [[ -n "$body_file" ]]; then
      gh pr create -R "$repo" --base "$base" --head "$head" --title "$title" --body-file "$body_file"
    else
      gh pr create -R "$repo" --base "$base" --head "$head" --title "$title" --body ""
    fi
    ;;

  auto-merge)
    repo="${1:?missing owner/repo}"
    pr="${2:?missing pr number}"
    mode="${3:?missing on|off}"

    case "$mode" in
      on)  gh pr merge "$pr" -R "$repo" --auto --merge ;;
      off) gh pr merge "$pr" -R "$repo" --disable-auto ;;
      *)   echo "Invalid mode: $mode (use on|off)" >&2; exit 1 ;;
    esac
    ;;

  close-pr)
    repo="${1:?missing owner/repo}"
    pr="${2:?missing pr number}"
    comment="${3:?missing comment}"

    gh pr close "$pr" -R "$repo" --comment "$comment"
    ;;

  *)
    usage
    ;;
esac
