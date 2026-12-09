#!/usr/bin/env bash
# Prune old dumps or logs (P12-S2-T08). Owner-run, or from the systemd timer in deploy/systemd.
#
# Keeps the newest N files that match a pattern in ONE folder (no subfolders, no symlinks).
# The newest file is never removed, even if N is 0 or 1 is asked. Default is a plan only.
#
# Usage:
#   deploy/prune_old_files.sh --dir FOLDER --pattern 'eusam-*.dump' --keep 7 [--apply]
# Env names (optional): none. All values come from arguments.
# Refused: a folder that is empty, "/" or a short system path, a pattern with a slash, --keep under 1.
# Output: SUMMARY|... lines and SUMMARY|RESULT=PASS or FAIL. Exit 0 pass, 1 a removal failed, 2 bad arguments, 3 refused.
# Undo: removed files cannot be brought back by this script. Without --apply nothing is removed.
set -uo pipefail

DIR=""; PAT=""; KEEP=""; APPLY=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --dir) shift; DIR="${1:-}" ;;
    --pattern) shift; PAT="${1:-}" ;;
    --keep) shift; KEEP="${1:-}" ;;
    --apply) APPLY=1 ;;
    -h|--help) awk 'NR>1 && /^#/ {print; next} NR>1 {exit}' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done
[ -n "$DIR" ] && [ -n "$PAT" ] && [ -n "$KEEP" ] || { echo "--dir, --pattern and --keep are required" >&2; exit 2; }
[[ "$KEEP" =~ ^[0-9]+$ ]] || { echo "--keep must be a whole number" >&2; exit 2; }

RES=()
say() { printf '%s\n' "$*"; }
res() { RES+=("$1|$2"); say "[$1] $2"; }
summary() {
  say ""; say "================= SUMMARY ================="
  say "SUMMARY|dir=${DIR} pattern=${PAT} keep=${KEEP} apply=${APPLY}"
  local l; for l in "${RES[@]:-}"; do [ -n "$l" ] && say "SUMMARY|$l"; done
  say "SUMMARY|RESULT=$1"
}
refuse() { res REFUSE "$1"; summary "REFUSED. Nothing was removed."; exit 3; }

[ "$KEEP" -ge 1 ] || refuse "--keep must be 1 or more (the newest file is never removed)"
case "$PAT" in */*|'') refuse "pattern must be a file name pattern without a slash" ;; esac
case "$PAT" in '*'|'*.*') refuse "pattern is too broad: $PAT" ;; esac
[ -d "$DIR" ] || refuse "folder not found: $DIR"
REAL="$(cd "$DIR" && pwd -P)"
case "$REAL" in /|/bin*|/boot*|/dev*|/etc*|/lib*|/proc*|/sbin*|/sys*|/usr*|/var|/home|/root) refuse "system folder: $REAL" ;; esac
[ "$(printf '%s' "$REAL" | tr -cd / | wc -c)" -ge 2 ] || refuse "folder path too short: $REAL"

# Newest first. Only regular files (not symlinks) whose name matches.
mapfile -t FILES < <(find "$REAL" -maxdepth 1 -type f -name "$PAT" -printf '%T@ %p\n' | sort -rn | cut -d' ' -f2-)
TOTAL="${#FILES[@]}"
res INFO "found ${TOTAL} file(s)"
if [ "$TOTAL" -le "$KEEP" ]; then
  res PASS "nothing to remove (${TOTAL} <= keep ${KEEP})"; summary "PASS"; exit 0
fi

BAD=0; N=0
for ((i = KEEP; i < TOTAL; i++)); do
  f="${FILES[$i]}"
  if [ "$APPLY" = 1 ]; then
    if rm -f -- "$f"; then res PASS "removed $(basename "$f")"; N=$((N + 1)); else res FAIL "could not remove $(basename "$f")"; BAD=1; fi
  else
    res PLAN "would remove $(basename "$f")"; N=$((N + 1))
  fi
done
res INFO "kept newest: $(basename "${FILES[0]}")"
res INFO "$([ "$APPLY" = 1 ] && echo removed || echo planned) ${N}"
if [ "$BAD" = 0 ]; then summary "PASS"; exit 0; fi
summary "FAIL"; exit 1
