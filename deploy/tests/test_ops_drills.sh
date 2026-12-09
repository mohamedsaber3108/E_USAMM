#!/usr/bin/env bash
# Tests for restore_drill_dump.sh, flag_enable_progressive.sh and prune_old_files.sh.
# Fake docker, curl, systemctl and sleep on PATH. No network, no real docker.
# Run: bash deploy/tests/test_ops_drills.sh
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
D="$HERE/.."
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
mkdir -p "$TMP/bin"
PASS=0; FAIL=0
ok() { PASS=$((PASS + 1)); echo "ok   $1"; }
bad() { FAIL=$((FAIL + 1)); echo "FAIL $1"; }
t() { if "$@"; then :; fi; }

for s in restore_drill_dump flag_enable_progressive prune_old_files; do
  if bash -n "$D/$s.sh"; then ok "bash -n $s"; else bad "bash -n $s"; fi
done

cat > "$TMP/bin/docker" <<'EOF'
#!/usr/bin/env bash
echo "docker $*" >> "$FAKE_LOG"
case "$1" in
  run) echo fakeid ;;
  rm) ;;
  exec)
    case "$*" in
      *pg_isready*) exit 0 ;;
      *"pg_restore -l"*) cat > /dev/null; [ "${FAKE_BAD_LIST:-0}" = 1 ] && exit 1 ;;
      *pg_restore*) cat > /dev/null; [ "${FAKE_BAD_RESTORE:-0}" = 1 ] && exit 1 ;;
      *"from public."*) echo "${FAKE_COUNT:-10}" ;;
    esac ;;
esac
exit 0
EOF
cat > "$TMP/bin/curl" <<'EOF'
#!/usr/bin/env bash
echo "curl $*" >> "$FAKE_LOG"
if [ "${FAKE_HEALTH:-ok}" = ok ]; then echo '{"status":"healthy"}'; else echo '{"status":"down"}'; fi
EOF
cat > "$TMP/bin/fakesystemctl" <<'EOF'
#!/usr/bin/env bash
echo "systemctl $*" >> "$FAKE_LOG"
EOF
printf '#!/usr/bin/env bash\nexit 0\n' > "$TMP/bin/sleep"
chmod +x "$TMP/bin/docker" "$TMP/bin/curl" "$TMP/bin/fakesystemctl" "$TMP/bin/sleep"
export FAKE_LOG="$TMP/log"
export PATH="$TMP/bin:$PATH"
export DRILL_MIN_FREE_MB=1
: > "$FAKE_LOG"

# ---------- restore drill ----------
R="$D/restore_drill_dump.sh"
echo FAKEDUMP > "$TMP/a.dump"
: > "$TMP/empty.dump"
printf 'users_user=10\ncourses_course=10\n' > "$TMP/exp.txt"
printf 'users_user=11\n' > "$TMP/exp_bad.txt"

if out="$(bash "$R" --dump "$TMP/a.dump" 2>&1)" && grep -q "SUMMARY|RESULT=PASS" <<<"$out"; then ok "drill pass"; else bad "drill pass"; fi
if grep -q "^docker rm -f eusam-drill-" "$FAKE_LOG"; then ok "drill removes its container"; else bad "drill removes its container"; fi
if grep -q -- "--network none" "$FAKE_LOG"; then ok "drill container has no network"; else bad "drill container has no network"; fi
if bash "$R" --dump "$TMP/a.dump" --expect "$TMP/exp.txt" >/dev/null 2>&1; then ok "expect equal passes"; else bad "expect equal passes"; fi
if bash "$R" --dump "$TMP/a.dump" --expect "$TMP/exp_bad.txt" --tables users_user >/dev/null 2>&1; then bad "expect mismatch fails"; else ok "expect mismatch fails"; fi
if FAKE_COUNT=0 bash "$R" --dump "$TMP/a.dump" >/dev/null 2>&1; then bad "empty table fails"; else ok "empty table fails"; fi
if bash "$R" --dump "$TMP/empty.dump" >/dev/null 2>&1; then bad "empty dump fails"; else ok "empty dump fails"; fi
if FAKE_BAD_RESTORE=1 bash "$R" --dump "$TMP/a.dump" >/dev/null 2>&1; then bad "restore error fails"; else ok "restore error fails"; fi
rc=0; DRILL_DB=eusam_db bash "$R" --dump "$TMP/a.dump" >/dev/null 2>&1 || rc=$?
if [ "$rc" = 3 ]; then ok "production db name refused"; else bad "production db name refused (rc=$rc)"; fi
rc=0; DRILL_DB=drill_production bash "$R" --dump "$TMP/a.dump" >/dev/null 2>&1 || rc=$?
if [ "$rc" = 3 ]; then ok "prod-like drill name refused"; else bad "prod-like drill name refused (rc=$rc)"; fi
: > "$FAKE_LOG"
if bash "$R" --dump "$TMP/a.dump" --dry-run >/dev/null 2>&1 && [ ! -s "$FAKE_LOG" ]; then ok "drill dry-run runs nothing"; else bad "drill dry-run runs nothing"; fi
if bash "$R" --dump "$TMP/a.dump" --tables "x; y" >/dev/null 2>&1; then bad "bad table rejected"; else ok "bad table rejected"; fi

# ---------- flag enable ----------
F="$D/flag_enable_progressive.sh"
export SUDO="" SYSTEMCTL="$TMP/bin/fakesystemctl" SETTLE_SECONDS=0 HEALTH_TRIES=2
export FLAGS_FILE="$TMP/flags.env"
printf 'OTHER_ENABLED=true\nJOURNEY_V2_ENABLED=false\n' > "$FLAGS_FILE"
: > "$FAKE_LOG"
if out="$(bash "$F" JOURNEY_V2_ENABLED 2>&1)" && grep -q "SUMMARY|RESULT=PASS" <<<"$out" && grep -q '^JOURNEY_V2_ENABLED=true$' "$FLAGS_FILE" && grep -q '^OTHER_ENABLED=true$' "$FLAGS_FILE"; then ok "flag on, other lines kept"; else bad "flag on, other lines kept"; fi
if grep -q "systemctl restart eusam-backend" "$FAKE_LOG"; then ok "unit restarted"; else bad "unit restarted"; fi
printf 'JOURNEY_V2_ENABLED=false\n' > "$FLAGS_FILE"
if FAKE_HEALTH=bad bash "$F" JOURNEY_V2_ENABLED >/dev/null 2>&1; then bad "unhealthy fails"; else ok "unhealthy fails"; fi
if grep -q '^JOURNEY_V2_ENABLED=false$' "$FLAGS_FILE"; then ok "auto-off restored old value"; else bad "auto-off restored old value"; fi
printf 'OTHER=1\n' > "$FLAGS_FILE"
FAKE_HEALTH=bad bash "$F" NEW_FLAG_ENABLED >/dev/null 2>&1 || true
if ! grep -q NEW_FLAG_ENABLED "$FLAGS_FILE"; then ok "auto-off removes a flag that was unset"; else bad "auto-off removes a flag that was unset"; fi
rc=0; bash "$F" PAYMENTS_ENABLED >/dev/null 2>&1 || rc=$?
if [ "$rc" = 3 ]; then ok "payment flag refused"; else bad "payment flag refused (rc=$rc)"; fi
rc=0; bash "$F" lower_case >/dev/null 2>&1 || rc=$?
if [ "$rc" = 3 ]; then ok "bad flag name refused"; else bad "bad flag name refused (rc=$rc)"; fi
if bash "$F" A_ENABLED B_ENABLED >/dev/null 2>&1; then bad "two flags rejected"; else ok "two flags rejected"; fi
printf 'X_ENABLED=true\n' > "$FLAGS_FILE"
if bash "$F" X_ENABLED >/dev/null 2>&1; then ok "already on is a pass"; else bad "already on is a pass"; fi

# ---------- prune ----------
P="$D/prune_old_files.sh"
mkdir -p "$TMP/work/bk"
for n in 1 2 3 4 5; do echo x > "$TMP/work/bk/eusam-$n.dump"; touch -d "2020-01-0$n" "$TMP/work/bk/eusam-$n.dump"; done
echo y > "$TMP/work/bk/other.txt"
bash "$P" --dir "$TMP/work/bk" --pattern 'eusam-*.dump' --keep 2 >/dev/null 2>&1
if [ "$(ls "$TMP/work/bk" | wc -l)" = 6 ]; then ok "prune default removes nothing"; else bad "prune default removes nothing"; fi
bash "$P" --dir "$TMP/work/bk" --pattern 'eusam-*.dump' --keep 2 --apply >/dev/null 2>&1
if [ -f "$TMP/work/bk/eusam-5.dump" ] && [ -f "$TMP/work/bk/eusam-4.dump" ] && [ ! -f "$TMP/work/bk/eusam-3.dump" ] && [ ! -f "$TMP/work/bk/eusam-1.dump" ]; then ok "prune keeps newest 2"; else bad "prune keeps newest 2"; fi
if [ -f "$TMP/work/bk/other.txt" ]; then ok "prune leaves other files"; else bad "prune leaves other files"; fi
rc=0; bash "$P" --dir "$TMP/work/bk" --pattern 'eusam-*.dump' --keep 0 --apply >/dev/null 2>&1 || rc=$?
if [ "$rc" = 3 ] && [ -f "$TMP/work/bk/eusam-5.dump" ]; then ok "keep 0 refused, newest safe"; else bad "keep 0 refused (rc=$rc)"; fi
rc=0; bash "$P" --dir /etc --pattern 'x*' --keep 1 --apply >/dev/null 2>&1 || rc=$?
if [ "$rc" = 3 ]; then ok "system folder refused"; else bad "system folder refused (rc=$rc)"; fi
rc=0; bash "$P" --dir "$TMP/work/bk" --pattern '*' --keep 1 --apply >/dev/null 2>&1 || rc=$?
if [ "$rc" = 3 ]; then ok "broad pattern refused"; else bad "broad pattern refused (rc=$rc)"; fi

echo "passed=$PASS failed=$FAIL"
[ "$FAIL" = 0 ]
