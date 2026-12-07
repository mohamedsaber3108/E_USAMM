#!/usr/bin/env bash
# Tests for scripts/release_watch.sh with a fake journalctl on PATH. No network, no systemd.
# Run: bash deploy/tests/test_release_watch.sh
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$HERE/../../scripts/release_watch.sh"
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
PASS=0
FAIL=0
ok() { PASS=$((PASS + 1)); echo "ok   $1"; }
bad() { FAIL=$((FAIL + 1)); echo "FAIL $1"; }

mkdir -p "$TMP/bin"
# Fake journalctl: records its arguments, prints 3 lines with 5xx, 2 without. Lines hold a fake secret.
cat > "$TMP/bin/journalctl" <<'EOF'
#!/usr/bin/env bash
echo "$@" > "$FAKE_ARGS"
[ "${FAKE_FAIL:-}" = "1" ] && exit 1
echo '1.2.3.4 "GET /api/a HTTP/1.1" 500 12 token=FAKE_SECRET_VALUE_ZZZ'
echo '1.2.3.4 "GET /api/b HTTP/1.1" 502 12'
echo '1.2.3.4 "POST /api/c HTTP/1.1" 503'
echo '1.2.3.4 "GET /api/d HTTP/1.1" 200 5000'
echo '1.2.3.4 "GET /api/e HTTP/1.1" 404 500'
EOF
chmod +x "$TMP/bin/journalctl"
# Fake systemctl: unit file has --access-logfile unless FAKE_NO_ACCESS=1.
cat > "$TMP/bin/systemctl" <<'EOF'
#!/usr/bin/env bash
echo "ExecStart=/x/gunicorn config.wsgi"
[ "${FAKE_NO_ACCESS:-}" = "1" ] || echo "  --access-logfile -"
EOF
chmod +x "$TMP/bin/systemctl"
# Fake python: prints its arguments so the test sees the command call.
cat > "$TMP/bin/fakepy" <<'EOF'
#!/usr/bin/env bash
echo "fakepy $*"
EOF
chmod +x "$TMP/bin/fakepy"

export FAKE_ARGS="$TMP/args"
run() { PATH="$TMP/bin:$PATH" WATCH_PYTHON="$TMP/bin/fakepy" WATCH_MANAGE=manage.py bash "$SCRIPT" "$@"; }

OUT="$(run 6 2>&1)"
echo "$OUT" | grep -q '^journal_5xx_lines=3$' && ok "counts 3 lines with 5xx" || bad "count: $OUT"
echo "$OUT" | grep -q 'window_hours=6 unit=eusam-backend' && ok "header shows window and unit" || bad "header"
echo "$OUT" | grep -q 'fakepy manage.py release_watch --hours 6' && ok "calls the command with hours" || bad "command call"
echo "$OUT" | grep -q 'FAKE_SECRET_VALUE_ZZZ' && bad "log content leaked" || ok "no log content in output"
grep -q -- '-u eusam-backend' "$TMP/args" && grep -q '6 hours ago' "$TMP/args" && ok "journalctl got unit and window" || bad "journalctl args"

OUT="$(DEPLOY_BACKEND_UNIT=other-unit run 2>&1)"
echo "$OUT" | grep -q 'window_hours=24 unit=other-unit' && ok "default hours 24, unit override" || bad "defaults: $OUT"

OUT="$(FAKE_FAIL=1 run 2>&1)"
echo "$OUT" | grep -q '^journal_5xx_lines=unavailable$' && ok "journalctl failure prints unavailable" || bad "unavailable: $OUT"
echo "$OUT" | grep -q 'fakepy manage.py release_watch' && ok "command still runs after journal failure" || bad "command after failure"

OUT="$(FAKE_NO_ACCESS=1 run 2>&1)"
echo "$OUT" | grep -q '^5xx=unknown (no access log)$' && ok "no access log prints unknown" || bad "unknown: $OUT"
echo "$OUT" | grep -q 'journal_5xx_lines=' && bad "count printed without access log" || ok "no 0 count without access log"
echo "$OUT" | grep -q 'fakepy manage.py release_watch' && ok "command still runs without access log" || bad "command without access log"

run abc >/dev/null 2>&1
[ "$?" = "2" ] && ok "non-number hours refused" || bad "non-number accepted"

echo "passed=$PASS failed=$FAIL"
[ "$FAIL" = "0" ]
