#!/usr/bin/env bash
# Usage: check_commits.sh BASE HEAD. Fails if a commit in BASE..HEAD credits Claude/Anthropic.
set -euo pipefail
bad=0
commits=$(git rev-list "$1..$2")
for c in $commits; do
  if git log -1 --format='%ae%n%ce' "$c" | grep -Eiq '@([a-z0-9-]+\.)*anthropic\.com$'; then
    echo "FAIL $c: author or committer email at anthropic.com"; bad=1
  fi
  if git log -1 --format=%B "$c" | grep -Eiq 'co-authored-by:.*(claude|anthropic)|noreply@anthropic\.com|generated with .*claude code'; then
    echo "FAIL $c: Claude/Anthropic attribution in the message"; bad=1
  fi
done
[ "$bad" -eq 0 ] && echo "PASS: $(echo "$commits" | grep -c . || true) commit(s) checked"
exit "$bad"
