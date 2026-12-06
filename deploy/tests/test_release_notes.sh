#!/usr/bin/env bash
# Tests for scripts/release_notes.sh. Builds a temp git repo with two merge commits. No network.
# Run: bash deploy/tests/test_release_notes.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$HERE/../../scripts/release_notes.sh"
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
PASS=0
FAIL=0
ok() { PASS=$((PASS + 1)); echo "ok   $1"; }
bad() { FAIL=$((FAIL + 1)); echo "FAIL $1"; }

R="$TMP/repo"
mkdir -p "$R"
git -C "$R" init -q -b main
git -C "$R" config user.email t@example.invalid
git -C "$R" config user.name t
git -C "$R" config commit.gpgsign false

mkdir -p "$R/backend/api/courses/migrations"
: > "$R/backend/api/courses/migrations/__init__.py"
printf 'KEEP_ME=oldvalue1\nOLD_NAME=oldsecret2\n' > "$R/backend/.env.example"
git -C "$R" add -A
git -C "$R" commit -q -m base
BASE="$(git -C "$R" rev-parse HEAD)"

# PR 1: new migration, env change with fake values (plain, export, quoted, commented).
git -C "$R" checkout -q -b pr1
echo "# m" > "$R/backend/api/courses/migrations/0002_add_thing.py"
: > "$R/backend/api/courses/migrations/__init__.py"
printf 'KEEP_ME=oldvalue1\nNEW_NAME=FAKE_SECRET_VALUE_AAA\nexport EXP_NAME=FAKE_SECRET_VALUE_BBB\nQUOTED="FAKE SECRET VALUE CCC"\n# COMMENTED=FAKE_SECRET_VALUE_DDD\n' > "$R/backend/.env.example"
git -C "$R" add -A
git -C "$R" commit -q -m "add thing"
git -C "$R" checkout -q main
git -C "$R" merge -q --no-ff pr1 -m "Merge pull request #11 from x/pr1" -m "Add thing to courses"

# PR 2: plain file change.
git -C "$R" checkout -q -b pr2
echo hi > "$R/readme.txt"
git -C "$R" add -A
git -C "$R" commit -q -m "readme"
git -C "$R" checkout -q main
git -C "$R" merge -q --no-ff pr2 -m "Merge pull request #12 from x/pr2" -m "Add readme"
TO="$(git -C "$R" rev-parse HEAD)"

run() { (cd "$R" && bash "$SCRIPT" "$@"); }
OUTF="$(ls "$R"/docs/releases 2>/dev/null || true)"
[ -z "$OUTF" ] && ok "no output before run" || bad "output existed before run"

if run "$BASE" "$TO" > "$TMP/stdout" 2> "$TMP/stderr"; then ok "good shas exit 0"; else bad "good shas exit 0"; fi
F="$(ls "$R"/docs/releases/RELEASE_*.md)"
check() { if grep -qF -- "$1" "$F"; then ok "has: $1"; else bad "missing: $1"; fi; }
check "- #11 Add thing to courses"
check "- #12 Add readme"
check "backend/api/courses/migrations/0002_add_thing.py"
check "added or changed: NEW_NAME"
check "added or changed: EXP_NAME"
check "added or changed: QUOTED"
check "## Staging"
check "## Production sha"
check "## Verified by"
check "## Known issues"
check "## Owner decisions"
if grep -qF "__init__.py" "$F"; then bad "__init__.py listed"; else ok "__init__.py not listed"; fi
if grep -qF "COMMENTED" "$F"; then bad "comment line listed"; else ok "comment line not listed"; fi
if grep -qF "KEEP_ME" "$F"; then bad "unchanged name listed"; else ok "unchanged name not listed"; fi

for v in FAKE_SECRET_VALUE_AAA FAKE_SECRET_VALUE_BBB "FAKE SECRET VALUE CCC" FAKE_SECRET_VALUE_DDD oldvalue1 oldsecret2; do
  if grep -qF -- "$v" "$F" "$TMP/stdout" "$TMP/stderr"; then bad "value leaked: $v"; else ok "no leak: $v"; fi
done

# Existing file is never overwritten: second run exits non-zero and the file is unchanged.
echo "SENTINEL" >> "$F"
BEFORE="$(cksum < "$F")"
if run "$BASE" "$TO" > /dev/null 2> "$TMP/stderr2"; then bad "existing file refused"; else ok "existing file refused"; fi
if grep -qF "refusing to overwrite" "$TMP/stderr2"; then ok "refusal message printed"; else bad "refusal message printed"; fi
if [ "$(cksum < "$F")" = "$BEFORE" ] && grep -qF SENTINEL "$F"; then ok "existing file unchanged"; else bad "existing file unchanged"; fi
rm -f "$F"

# A failing git log stops the script (set -e) and writes no file.
FAKE="$TMP/fakebin"
mkdir -p "$FAKE"
REALGIT="$(command -v git)"
printf '#!/usr/bin/env bash\ncase "$*" in *--first-parent*) echo "fatal: bad range" >&2; exit 128;; esac\nexec "%s" "$@"\n' "$REALGIT" > "$FAKE/git"
chmod +x "$FAKE/git"
if (cd "$R" && PATH="$FAKE:$PATH" bash "$SCRIPT" "$BASE" "$TO") > /dev/null 2>&1; then bad "git log failure exits non-zero"; else ok "git log failure exits non-zero"; fi
if ls "$R"/docs/releases/RELEASE_*.md > /dev/null 2>&1; then bad "no file after git log failure"; else ok "no file after git log failure"; fi

# Bad sha exits non-zero.
if run deadbeefnotasha "$TO" > /dev/null 2>&1; then bad "bad FROM exits non-zero"; else ok "bad FROM exits non-zero"; fi
if run "$BASE" notasha > /dev/null 2>&1; then bad "bad TO exits non-zero"; else ok "bad TO exits non-zero"; fi
if run "$BASE" > /dev/null 2>&1; then bad "one arg exits non-zero"; else ok "one arg exits non-zero"; fi
if run > /dev/null 2>&1; then bad "no args exits non-zero"; else ok "no args exits non-zero"; fi

# Same sha twice: no PRs, no migrations, no env names, still exit 0.
if run "$TO" "$TO" > /dev/null 2>&1; then ok "empty range exits 0"; else bad "empty range exits 0"; fi
if [ "$(grep -c '^- none' "$F")" -eq 3 ]; then ok "empty range lists none x3"; else bad "empty range lists none x3"; fi

# Only the first PR: second one must be absent.
FIRST="$(git -C "$R" rev-parse HEAD~1)"
rm -f "$F"
run "$BASE" "$FIRST" > /dev/null 2>&1
if grep -qF "#12" "$F"; then bad "range respects TO"; else ok "range respects TO"; fi

echo "pass=$PASS fail=$FAIL"
[ "$FAIL" -eq 0 ]
