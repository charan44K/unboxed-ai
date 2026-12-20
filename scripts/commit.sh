#!/usr/bin/env bash
# Commit whatever the job changed and push, retrying if another job pushed first.
set -euo pipefail
MSG="${1:-bot: update}"
git config user.name "unboxed-bot"
git config user.email "unboxed-bot@users.noreply.github.com"
git add -A drafts media data config reports 2>/dev/null || true
if git diff --cached --quiet; then echo "Nothing to commit"; exit 0; fi
git commit -m "$MSG"
for i in 1 2 3 4 5; do
  BR="${GITHUB_REF_NAME:-$(git rev-parse --abbrev-ref HEAD)}"
  if git pull --rebase -q origin "$BR" && git push -q origin "HEAD:$BR"; then echo "Pushed"; exit 0; fi
  sleep $((i * 5))
done
echo "Push failed after retries"; exit 1
