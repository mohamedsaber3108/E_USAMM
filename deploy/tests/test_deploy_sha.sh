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
for name in uv npm sleep; do
  printf '#!/usr/bin/env bash\nexit 0\n' > "$TMP/bin/$name"
done
# Fake sudo: "sudo -n -l ..." (the permission probe) succeeds, anything else runs the fake command.
cat > "$TMP/bin/sudo" <<'EOF'
#!/usr/bin/env bash
if [ "${1:-}" = "-n" ]; then exit 0; fi
exec "$@"
EOF
# Fake systemctl: logs "restart <unit>" lines; list-unit-files lists the worker only if FAKE_WORKER=1.
cat > "$TMP/bin/systemctl" <<'EOF'
#!/usr/bin/env bash
case "$1" in
  restart) echo "restart $2" >> "$SYSTEMCTL_LOG" ;;
  list-unit-files)
    if [ "${FAKE_WORKER:-0}" = 1 ]; then echo "eusam-rq-worker.service enabled enabled"; fi ;;
esac
exit 0
EOF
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
export SYSTEMCTL_LOG="$TMP/systemctl.log"
export FAKE_WORKER=0
unset FRONTEND_PUBLISH_DIR SMOKE_URL

reset_work() {
  rm -f "$TMP/work/backend/.git_sha"
  git -C "$TMP/work" checkout -q main  # a rollback leaves a detached HEAD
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

# 12. The file is mode 0644 even under a strict umask.
reset_work
export FAKE_HEALTH=file FAKE_WORKER=0
export SYSTEMCTL_LOG="$TMP/systemctl.log"
rc=0; ( umask 077; run "$TARGET" --apply ) || rc=$?
if [ "$rc" = 0 ] && [ "$(stat -c %a "$TMP/work/backend/.git_sha")" = "644" ]; then ok ".git_sha is mode 0644 under umask 077"
else bad ".git_sha mode (rc=$rc, mode=$(stat -c %a "$TMP/work/backend/.git_sha" 2>/dev/null))"; cat "$TMP/out.txt"; fi

# 13. deploy.sh: worker unit installed -> restarted after the backend.
reset_work
export FAKE_WORKER=1; : > "$SYSTEMCTL_LOG"
rc=0; run "$TARGET" --apply || rc=$?
if [ "$rc" = 0 ] && [ "$(cat "$SYSTEMCTL_LOG")" = "$(printf 'restart eusam-backend\nrestart eusam-rq-worker')" ]; then
  ok "deploy: installed worker unit is restarted after the backend"
else bad "deploy worker installed (rc=$rc)"; cat "$SYSTEMCTL_LOG"; cat "$TMP/out.txt"; fi

# 14. deploy.sh: worker unit absent -> skipped with the message, backend still restarted.
reset_work
export FAKE_WORKER=0; : > "$SYSTEMCTL_LOG"
rc=0; run "$TARGET" --apply || rc=$?
if [ "$rc" = 0 ] && [ "$(cat "$SYSTEMCTL_LOG")" = "restart eusam-backend" ] \
  && grep -q "worker unit not installed, skipped" "$TMP/out.txt"; then
  ok "deploy: absent worker unit is skipped"
else bad "deploy worker absent (rc=$rc)"; cat "$SYSTEMCTL_LOG"; cat "$TMP/out.txt"; fi

# 15. deploy.sh dry-run prints the worker step and restarts nothing.
reset_work
: > "$SYSTEMCTL_LOG"
rc=0; run "$TARGET" || rc=$?
if [ "$rc" = 0 ] && grep -q "STEP g2: dry-run, would restart eusam-rq-worker" "$TMP/out.txt" && [ ! -s "$SYSTEMCTL_LOG" ]; then
  ok "deploy dry-run prints the worker step"
else bad "deploy dry-run worker (rc=$rc)"; cat "$TMP/out.txt"; fi

# Rollback tests. Deploy first so .git_sha holds TARGET, then roll back to FIRST.
RB="$HERE/../rollback.sh"
bash -n "$RB" && ok "bash -n rollback.sh" || bad "bash -n rollback.sh"
rb() { bash "$RB" "$@" > "$TMP/out.txt" 2>&1; }
deploy_then_state() {
  reset_work
  export FAKE_HEALTH=file
  bash "$SCRIPT" "$TARGET" --apply > "$TMP/deploy-out.txt" 2>&1 || { bad "setup deploy failed"; cat "$TMP/deploy-out.txt"; }
  : > "$SYSTEMCTL_LOG"
}

# 16. rollback rewrites .git_sha to the target, mode 0644, health ok.
deploy_then_state
export FAKE_WORKER=0
rc=0; ( umask 077; rb "$FIRST" --apply ) || rc=$?
if [ "$rc" = 0 ] && [ "$(cat "$TMP/work/backend/.git_sha")" = "$FIRST" ] \
  && [ "$(stat -c %a "$TMP/work/backend/.git_sha")" = "644" ]; then
  ok "rollback rewrites .git_sha to the rollback target (0644)"
else bad "rollback sha (rc=$rc)"; cat "$TMP/out.txt"; fi

# 17. rollback: worker installed -> restarted after the backend.
deploy_then_state
export FAKE_WORKER=1
rc=0; rb "$FIRST" --apply || rc=$?
if [ "$rc" = 0 ] && [ "$(cat "$SYSTEMCTL_LOG")" = "$(printf 'restart eusam-backend\nrestart eusam-rq-worker')" ]; then
  ok "rollback: installed worker unit is restarted"
else bad "rollback worker installed (rc=$rc)"; cat "$SYSTEMCTL_LOG"; cat "$TMP/out.txt"; fi

# 18. rollback: worker absent -> skipped.
deploy_then_state
export FAKE_WORKER=0
rc=0; rb "$FIRST" --apply || rc=$?
if [ "$rc" = 0 ] && [ "$(cat "$SYSTEMCTL_LOG")" = "restart eusam-backend" ] \
  && grep -q "worker unit not installed, skipped" "$TMP/out.txt"; then
  ok "rollback: absent worker unit is skipped"
else bad "rollback worker absent (rc=$rc)"; cat "$SYSTEMCTL_LOG"; cat "$TMP/out.txt"; fi

# 19. rollback dry-run: prints the sha and worker steps, writes nothing.
deploy_then_state
before="$(cat "$TMP/work/backend/.git_sha")"
rc=0; rb "$FIRST" || rc=$?
if [ "$rc" = 0 ] && grep -q "STEP 1b: dry-run" "$TMP/out.txt" && grep -q "STEP 7b: dry-run" "$TMP/out.txt" \
  && [ "$(cat "$TMP/work/backend/.git_sha")" = "$before" ]; then
  ok "rollback dry-run prints sha and worker steps, writes nothing"
else bad "rollback dry-run (rc=$rc)"; cat "$TMP/out.txt"; fi

echo "passed=$PASS failed=$FAIL"
[ "$FAIL" = 0 ]
