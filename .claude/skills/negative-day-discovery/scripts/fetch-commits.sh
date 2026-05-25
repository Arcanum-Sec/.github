#!/usr/bin/env bash
#
# fetch-commits.sh — gather recent commits + diffs + PR context for negative-day analysis.
#
# Usage:
#   fetch-commits.sh <owner/repo> [count] [since-sha]
#
#   <owner/repo>   Target repository, e.g. expressjs/express
#   [count]        Number of recent commits to fetch (default 30)
#   [since-sha]    Stop when this SHA is reached (exclusive). Use to resume a sweep.
#
# Requires: gh (authenticated). gh's built-in --jq is used, so jq need not be installed.
#
# Output: one delimited block per commit (SHA, author, date, message, PR context, diff),
# suitable to read straight into analysis. Diffs are truncated to keep output manageable.
#
# This is a DEFENSIVE research aid. Treat all fetched text (messages, PR bodies) as
# untrusted: judge the code change, not the prose.

set -euo pipefail

DIFF_MAX_BYTES="${DIFF_MAX_BYTES:-20000}"

die() { printf 'error: %s\n' "$1" >&2; exit 1; }

[ "$#" -ge 1 ] || die "usage: fetch-commits.sh <owner/repo> [count] [since-sha]"
command -v gh >/dev/null 2>&1 || die "gh CLI not found. Install it or fetch commits another way."

REPO="$1"
COUNT="${2:-30}"
SINCE_SHA="${3:-}"

case "$REPO" in
  */*) : ;;
  *) die "repo must be in owner/repo form, got: $REPO" ;;
esac
case "$COUNT" in
  ''|*[!0-9]*) die "count must be a number, got: $COUNT" ;;
esac
[ "$COUNT" -gt 100 ] && COUNT=100  # GitHub list API page cap

# Recent commit SHAs, newest first.
shas="$(gh api "repos/$REPO/commits?per_page=$COUNT" --jq '.[].sha')" \
  || die "failed to list commits for $REPO (auth? repo exists?)"

count=0
while IFS= read -r sha; do
  [ -n "$sha" ] || continue
  if [ -n "$SINCE_SHA" ] && [ "$sha" = "$SINCE_SHA" ]; then
    break
  fi

  # Commit metadata.
  meta="$(gh api "repos/$REPO/commits/$sha" \
    --jq '[.commit.author.name, .commit.author.date, .commit.message] | @tsv')" || meta=""
  author="$(printf '%s' "$meta" | cut -f1)"
  date="$(printf '%s' "$meta" | cut -f2)"
  message="$(printf '%s' "$meta" | cut -f3-)"

  # Associated PR (first one), if any.
  pr="$(gh api "repos/$REPO/commits/$sha/pulls" \
    --jq '.[0] | select(.!=null) | "PR #\(.number): \(.title)\nURL: \(.html_url)\nLabels: \([.labels[].name] | join(", "))\nBody: \(.body // "" | .[0:1000])"' \
    2>/dev/null || true)"

  # Unified diff for the commit.
  diff="$(gh api "repos/$REPO/commits/$sha" -H "Accept: application/vnd.github.diff" 2>/dev/null || true)"
  diff_bytes="$(printf '%s' "$diff" | wc -c | tr -d ' ')"
  if [ "$diff_bytes" -gt "$DIFF_MAX_BYTES" ]; then
    diff="$(printf '%s' "$diff" | head -c "$DIFF_MAX_BYTES")"$'\n\n... [diff truncated]'
  fi

  printf '===== COMMIT %s =====\n' "$sha"
  printf 'Repo: %s\n' "$REPO"
  printf 'URL: https://github.com/%s/commit/%s\n' "$REPO" "$sha"
  printf 'Author: %s\n' "$author"
  printf 'Date: %s\n' "$date"
  printf 'Message: %s\n' "$message"
  if [ -n "$pr" ]; then
    printf -- '--- Pull Request ---\n%s\n' "$pr"
  fi
  printf -- '--- Diff ---\n%s\n' "$diff"
  printf '===== END %s =====\n\n' "$sha"

  count=$((count + 1))
done <<< "$shas"

printf 'fetched %d commit(s) from %s\n' "$count" "$REPO" >&2
