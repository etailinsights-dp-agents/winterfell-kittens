#!/usr/bin/env bash
# Posts a Markdown report as one comment on a pull request, and updates that same
# comment on later runs instead of adding a new one each time.
#
#   scripts/post_report.sh <pull request number> <name of the report> <file>...
#
# Needs the gh command line tool, GH_TOKEN and GITHUB_REPOSITORY, which a GitHub
# Actions job provides. REPORT_COMMIT names the commit the report is about, where
# that is not GITHUB_SHA: on a pull request GITHUB_SHA is a merge commit.
set -euo pipefail

number=$1
name=$2
shift 2

marker="<!-- winterfell-report: ${name} -->"
body=$(mktemp)
{
  echo "$marker"
  cat "$@"
  echo
  echo "_Commit ${REPORT_COMMIT:-${GITHUB_SHA:-unknown}}, written by the ${GITHUB_WORKFLOW:-local} workflow._"
} > "$body"

existing=$(gh api "repos/${GITHUB_REPOSITORY}/issues/${number}/comments" --paginate \
  --jq ".[] | select(.body | startswith(\"${marker}\")) | .id" | head -n 1)

if [ -n "$existing" ]; then
  gh api --method PATCH "repos/${GITHUB_REPOSITORY}/issues/comments/${existing}" -F "body=@${body}" --silent
else
  gh api --method POST "repos/${GITHUB_REPOSITORY}/issues/${number}/comments" -F "body=@${body}" --silent
fi
