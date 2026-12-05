#!/usr/bin/env bash
# Tests for deploy/backup_restore_drill.sh. Uses a fake docker on PATH. No real docker, no network.
# Run: bash deploy/tests/test_backup_restore_drill.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$HERE/../backup_restore_drill.sh"
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
mkdir -p "$TMP/bin"
PASS=0
FAIL=0
ok() { PASS=$((PASS + 1)); echo "ok   $1"; }
bad() { FAIL=$((FAIL + 1)); echo "FAIL $1"; }

# Fake docker. Logs every call. FAKE_RESTORED / FAKE_LIVE set the counts. FAKE_EMPTY_DUMP=1 gives an empty dump.
cat > "$TMP/bin/docker" <<'EOF'
#!/usr/bin/env bash
echo "docker $*" >> "$FAKE_LOG"
all="$*"
case "$1" in
  inspect) echo true ;;
  info) echo "$FAKE_ROOT" ;;
  run) echo fakeid ;;
  rm) ;;
  exec)
    case "$all" in
      *pg_database_size*) echo "${FAKE_DB_BYTES:-1048576}" ;;
      *"pg_dump"*) if [ "${FAKE_EMPTY_DUMP:-0}" != 1 ]; then echo FAKEDUMP; fi ;;
      *pg_isready*) exit 0 ;;
      *pg_restore*) cat > /dev/null ;;
      *"from public."*)
        case "$all" in
          *eusam-drill-*) echo "${FAKE_RESTORED:-10}" ;;
          *) echo "${FAKE_LIVE:-12}" ;;
        esac ;;
    esac ;;
esac
EOF
chmod +x "$TMP/bin/docker"
export FAKE_LOG="$TMP/docker.log"
export FAKE_ROOT="$TMP"
export PATH="$TMP/bin:$PATH"
export DRILL_DUMP_DIR="$TMP/dumps"
export DRILL_MIN_FREE_MB=1

# 1. Syntax.
bash -n "$SCRIPT" && ok "bash -n" || bad "bash -n"

# 2. Dry run: exit 0, prints plan, runs no docker.
: > "$FAKE_LOG"
if out="$(bash "$SCRIPT" --dry-run 2>&1)" && [ ! -s "$FAKE_LOG" ] && grep -q "PLAN 4" <<<"$out"; then ok "dry-run plans only"; else bad "dry-run plans only"; fi

# 3. Bad argument.
if bash "$SCRIPT" --nope >/dev/null 2>&1; then bad "bad arg rejected"; else ok "bad arg rejected"; fi

# 4. Bad table name.
if DRILL_TABLES="users; x" bash "$SCRIPT" --dry-run >/dev/null 2>&1; then bad "bad table rejected"; else ok "bad table rejected"; fi

# 5. Full pass, and the live container is only read.
: > "$FAKE_LOG"
if out="$(bash "$SCRIPT" 2>&1)" && grep -q "PASS" <<<"$out"; then ok "pass path"; else bad "pass path"; echo "$out"; fi
if grep -E "^docker (run|rm|exec -i)" "$FAKE_LOG" | grep -q "eusam-db"; then bad "live container untouched"; else ok "live container untouched"; fi
if grep -E "^docker exec -i eusam-drill-" "$FAKE_LOG" | grep -q pg_restore; then ok "restore goes to drill container"; else bad "restore goes to drill container"; fi
if grep -q "^docker rm -f eusam-drill-" "$FAKE_LOG"; then ok "drill container removed"; else bad "drill container removed"; fi
if [ -z "$(ls -A "$TMP/dumps")" ]; then ok "own dump removed"; else bad "own dump removed"; fi

# 6. Empty dump fails and still cleans up.
: > "$FAKE_LOG"
if FAKE_EMPTY_DUMP=1 bash "$SCRIPT" >/dev/null 2>&1; then bad "empty dump fails"; else ok "empty dump fails"; fi

# 7. Low disk refuses with exit 3 and starts no container.
: > "$FAKE_LOG"
rc=0
FAKE_DB_BYTES=900000000000000 bash "$SCRIPT" >/dev/null 2>&1 || rc=$?
if [ "$rc" = 3 ] && ! grep -q "^docker run" "$FAKE_LOG"; then ok "low disk refuses"; else bad "low disk refuses (rc=$rc)"; fi

# 8. Restored table empty fails.
rc=0
FAKE_RESTORED=0 bash "$SCRIPT" >/dev/null 2>&1 || rc=$?
if [ "$rc" = 1 ]; then ok "empty restored table fails"; else bad "empty restored table fails (rc=$rc)"; fi

echo "passed=$PASS failed=$FAIL"
[ "$FAIL" = 0 ]
