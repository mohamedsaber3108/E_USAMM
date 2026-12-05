#!/usr/bin/env bash
# Tests for the SHA steps in deploy/deploy.sh (writes backend/.git_sha, health commit compare).
# Uses fake curl, uv, npm, sudo and sleep on PATH and a temp git repo with a local "origin".
# No network, no real deploy. Run: bash deploy/tests/test_deploy_sha.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$HERE/../deploy.sh"
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
PASS=0
FAIL=0
ok() { PASS=$((PASS + 1)); echo "ok   $1"; }
bad() { FAIL=$((FAIL + 1)); echo "FAIL $1"; }

if ! command -v flock >/dev/null 2>&1; then echo "SKIP: flock not installed"; exit 0; fi

# Fakes. curl answers from FAKE_HEALTH: "file" = commit read from the deployed backend/.git_sha,
# "plain:<text>" = that exact body, anything else = commit field with that value.
mkdir -p "$TMP/bin"
for name in uv npm sudo sleep; do
  printf '#!/usr/bin/env bash\nexit 0\n' > "$TMP/bin/$name"
done
cat > "$TMP/bin/curl" <<'EOF'
#!/usr/bin/env bash
case "$FAKE_HEALTH" in
  file) c="$(head -c 7 "$DEPLOY_REPO_DIR/backend/.git_sha")"
        printf '{"status":"healthy","database":"connected","commit":"%s"}' "$c" ;;
  plain:*) printf '%s' "${FAKE_HEALTH#plain:}" ;;
  *) printf '{"status": "healthy", "commit": "%s"}' "$FAKE_HEALTH" ;;
esac
EOF
chmod +x "$TMP/bin/"*
export PATH="$TMP/bin:$PATH"

# Temp git repo: "origin" has two commits, "work" is a clone at the first one on branch main.
G=(git -c user.email=t@example.invalid -c user.name=t -c init.defaultBranch=main)
"${G[@]}" init -q "$TMP/origin"
mkdir -p "$TMP/origin/backend" "$TMP/origin/frontend"
echo a > "$TMP/origin/backend/a.txt"
echo a > "$TMP/origin/frontend/a.txt"
"${G[@]}" -C "$TMP/origin" add -A
"${G[@]}" -C "$TMP/origin" commit -q -m one
"${G[@]}" clone -q "$TMP/origin" "$TMP/work"
echo b > "$TMP/origin/backend/b.txt"
"${G[@]}" -C "$TMP/origin" add -A
"${G[@]}" -C "$TMP/origin" commit -q -m two
TARGET="$(git -C "$TMP/origin" rev-parse HEAD)"
FIRST="$(git -C "$TMP/work" rev-parse HEAD)"

export DEPLOY_REPO_DIR="$TMP/work"
export DEPLOY_EXPECTED_HOST="$(hostname)"
export DEPLOY_LOG="$TMP/deploy.log"
export HOME="$TMP"
unset FRONTEND_PUBLISH_DIR SMOKE_URL

reset_work() {
  rm -f "$TMP/work/backend/.git_sha"
  git -C "$TMP/work" reset -q --hard "$FIRST"
}
run() { bash "$SCRIPT" "$@" > "$TMP/out.txt" 2>&1; }

# 1. Syntax.
bash -n "$SCRIPT" && ok "bash -n" || bad "bash -n"

# 2. Dry-run: exit 0, prints both steps, writes no file.
export FAKE_HEALTH=file
rc=0; run "$TARGET" || rc=$?
if [ "$rc" = 0 ] && grep -q "STEP d3: dry-run, would write the target SHA" "$TMP/out.txt" \
  && grep -q "and commit ${TARGET:0:7}" "$TMP/out.txt" && [ ! -e "$TMP/work/backend/.git_sha" ]; then
  ok "dry-run prints write step and compare step, writes nothing"
else bad "dry-run (rc=$rc)"; cat "$TMP/out.txt"; fi

# 3. Apply, match: exit 0, file holds the 40-char target, health compared.
reset_work
rc=0; run "$TARGET" --apply || rc=$?
if [ "$rc" = 0 ] && [ "$(cat "$TMP/work/backend/.git_sha")" = "$TARGET" ] \
  && grep -q "matches the target" "$TMP/out.txt"; then
  ok "match: exit 0, .git_sha has the 40-char target"
else bad "match (rc=$rc)"; cat "$TMP/out.txt"; fi

# 4. Apply, a second run after a second match: .git_sha untracked file does not block the run.
git -C "$TMP/work" reset -q --hard "$FIRST"
rc=0; run "$TARGET" --apply || rc=$?
[ "$rc" = 0 ] && ok "re-run with an existing .git_sha passes" || { bad "re-run (rc=$rc)"; cat "$TMP/out.txt"; }

# 5. Mismatch: exit 1.
reset_work
export FAKE_HEALTH=abcdef0
rc=0; run "$TARGET" --apply || rc=$?
if [ "$rc" = 1 ] && grep -q "expected ${TARGET:0:7}" "$TMP/out.txt" && grep -q "health check failed" "$TMP/out.txt"; then
  ok "mismatch exits 1"
else bad "mismatch (rc=$rc)"; cat "$TMP/out.txt"; fi

# 6. Health says unknown (the old failure): exit 1.
reset_work
export FAKE_HEALTH=unknown
rc=0; run "$TARGET" --apply || rc=$?
if [ "$rc" = 1 ] && grep -q "commit is 'unknown'" "$TMP/out.txt"; then ok "commit unknown exits 1"
else bad "unknown (rc=$rc)"; cat "$TMP/out.txt"; fi

# 7. Healthy but no commit field: exit 1.
reset_work
export FAKE_HEALTH='plain:{"status":"healthy","database":"connected"}'
rc=0; run "$TARGET" --apply || rc=$?
if [ "$rc" = 1 ] && grep -q "commit is 'missing'" "$TMP/out.txt"; then ok "missing commit field exits 1"
else bad "missing commit (rc=$rc)"; cat "$TMP/out.txt"; fi

# 8. Not healthy, even with the right commit: exit 1.
reset_work
export FAKE_HEALTH="plain:{\"status\":\"unhealthy\",\"commit\":\"${TARGET:0:7}\"}"
rc=0; run "$TARGET" --apply || rc=$?
if [ "$rc" = 1 ] && grep -q "HEALTH not ready" "$TMP/out.txt" && grep -q "health check failed" "$TMP/out.txt"; then
  ok "unhealthy status exits 1"
else bad "unhealthy (rc=$rc)"; cat "$TMP/out.txt"; fi

# 9. Compact JSON (no spaces) with the right commit passes.
reset_work
export FAKE_HEALTH="plain:{\"status\":\"healthy\",\"commit\":\"${TARGET:0:7}\"}"
rc=0; run "$TARGET" --apply || rc=$?
[ "$rc" = 0 ] && ok "compact JSON match passes" || { bad "compact (rc=$rc)"; cat "$TMP/out.txt"; }

# 10. Bad SHA argument: exit 1, no file written.
reset_work
rc=0; run "abc123" --apply || rc=$?
if [ "$rc" = 1 ] && [ ! -e "$TMP/work/backend/.git_sha" ]; then ok "short SHA refused, nothing written"
else bad "short sha (rc=$rc)"; fi

# 11. .gitignore has the entry.
if git -C "$HERE/../.." check-ignore -q backend/.git_sha; then ok ".git_sha is ignored by git"
else bad ".git_sha is not ignored"; fi

echo "passed=$PASS failed=$FAIL"
[ "$FAIL" = 0 ]
