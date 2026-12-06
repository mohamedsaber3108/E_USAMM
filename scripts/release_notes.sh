#!/usr/bin/env bash
# Write docs/releases/RELEASE_<date>.md for the commits between two shas.
# Usage: bash scripts/release_notes.sh FROM TO
# Lists: first-parent PRs, new migration files, changed .env.example variable NAMES.
# Never prints a value from any .env file. Names only.
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "usage: release_notes.sh FROM TO" >&2
  exit 2
fi

FROM_IN="$1"
TO_IN="$2"
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

FROM="$(git rev-parse --verify --quiet "${FROM_IN}^{commit}")" || { echo "bad sha: $FROM_IN" >&2; exit 1; }
TO="$(git rev-parse --verify --quiet "${TO_IN}^{commit}")" || { echo "bad sha: $TO_IN" >&2; exit 1; }

OUT_DIR="$ROOT/docs/releases"
DAY="$(date +%F)"
OUT="$OUT_DIR/RELEASE_${DAY}.md"
# Never overwrite an existing release file: refuse with exit 1.
if [ -e "$OUT" ]; then
  echo "refusing to overwrite existing file: $OUT" >&2
  exit 1
fi
# Capture first, so set -e stops on a git failure before any file is written.
PR_HASHES="$(git log --first-parent --format=%H "${FROM}..${TO}")"
mkdir -p "$OUT_DIR"

{
  echo "# Release ${DAY}"
  echo
  echo "From: ${FROM:0:7}"
  echo "To: ${TO:0:7}"
  echo
  echo "## Pull requests"
  echo
  found=0
  while IFS= read -r h; do
    [ -n "$h" ] || continue
    found=1
    subj="$(git log -1 --format=%s "$h")"
    body="$(git log -1 --format=%b "$h" | sed -n '/./{p;q;}')"
    case "$subj" in
      "Merge pull request #"*)
        num="${subj#Merge pull request #}"
        num="${num%% *}"
        echo "- #${num} ${body:-$subj}"
        ;;
      *"(#"[0-9]*")")
        num="${subj##*(#}"
        num="${num%)}"
        echo "- #${num} ${subj% (#*}"
        ;;
      *)
        echo "- (no PR number) ${subj}"
        ;;
    esac
  done <<< "$PR_HASHES"
  if [ "$found" -eq 0 ]; then
    echo "- none"
  fi
  echo
  echo "## New migrations"
  echo
  mig="$(git diff --name-only --diff-filter=A "$FROM" "$TO" -- 'backend/api/*/migrations/*.py' | grep -v '/__init__\.py$' || true)"
  if [ -n "$mig" ]; then
    while IFS= read -r f; do echo "- $f"; done <<< "$mig"
  else
    echo "- none"
  fi
  echo
  echo "## Changed .env.example variable names (names only, no values)"
  echo
  env_names="$(git diff -U0 "$FROM" "$TO" -- '*.env.example' |
    sed -n -E 's/^([+-])[+-]?[[:space:]]*(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\1 \3/p' |
    grep -v '^[+-][+-]' | sort -u || true)"
  if [ -n "$env_names" ]; then
    while IFS= read -r l; do
      case "$l" in
        "+ "*) echo "- added or changed: ${l#+ }" ;;
        "- "*) echo "- removed or changed: ${l#- }" ;;
      esac
    done <<< "$env_names"
  else
    echo "- none"
  fi
  echo
  echo "## Staging"
  echo
  echo
  echo "## Production sha"
  echo
  echo
  echo "## Verified by"
  echo
  echo
  echo "## Known issues"
  echo
  echo
  echo "## Owner decisions"
  echo
} > "$OUT"

echo "wrote $OUT"
