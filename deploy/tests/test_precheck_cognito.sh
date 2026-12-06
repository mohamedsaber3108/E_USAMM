#!/usr/bin/env bash
# Test for deploy/release/precheck_cognito_email_verified.sh with a fake aws on PATH.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
script="$here/../release/precheck_cognito_email_verified.sh"
tmp="$(mktemp -d)"
fails=0
check() { # name, haystack, needle, expect (1=present, 0=absent)
  if printf '%s' "$2" | grep -q -- "$3"; then got=1; else got=0; fi
  if [ "$got" = "$4" ]; then echo "ok   $1"; else echo "FAIL $1"; fails=$((fails + 1)); fi
}

mkdir -p "$tmp/bin"
cat > "$tmp/bin/aws" <<'FAKE'
#!/usr/bin/env bash
echo "$@" >> "$FAKE_AWS_LOG"
case "$2" in
  list-users)
    printf 'alice\ttrue\nbob\tfalse\ncarol\tNone\ndave\tTrue\n' ;;
  describe-user-pool-client)
    printf '%s\n' "$FAKE_READ_ATTRS" ;;
  *) echo "unexpected call" >&2; exit 9 ;;
esac
FAKE
chmod +x "$tmp/bin/aws"
export FAKE_AWS_LOG="$tmp/log"
P="$tmp/bin:/usr/bin:/bin"

# 0. the script must not contain an exit command
check "no exit in script" "$(grep -n -E '^[[:space:]]*exit( |$)' "$script")" "." 0

# 1. aws CLI missing
out="$(env -i PATH=/nonexistent COGNITO_USER_POOL_ID=x COGNITO_APP_CLIENT_ID=y /bin/bash "$script" 2>&1)"
check "missing aws stops" "$out" "STOP: the aws CLI" 1

# 2. env names missing
out="$(env -i PATH="$P" /bin/bash "$script" 2>&1)"
check "missing env stops" "$out" "STOP: set the env names" 1
check "missing env: no Done line" "$out" "^Done" 0
out="$(env -i PATH="$P" COGNITO_USER_POOL_ID=p /bin/bash "$script" 2>&1)"
check "only pool set stops" "$out" "STOP: set the env names" 1

# 3. email_verified present, COGNITO_* names, SHOW_NAMES unset
out="$(env -i PATH="$P" FAKE_AWS_LOG="$FAKE_AWS_LOG" FAKE_READ_ATTRS="email email_verified name" \
  COGNITO_USER_POOL_ID=p COGNITO_APP_CLIENT_ID=c /bin/bash "$script" 2>&1)"
check "count is 2" "$out" "count: 2" 1
check "names hidden by default: bob" "$out" "^bob$" 0
check "names hidden by default: carol" "$out" "^carol$" 0
check "hidden hint shown" "$out" "SHOW_NAMES=1" 1
check "email_verified found" "$out" "ReadAttributes: YES" 1
check "name used: COGNITO_USER_POOL_ID" "$out" "Using env names: COGNITO_USER_POOL_ID, COGNITO_APP_CLIENT_ID" 1
check "Done line printed" "$out" "^Done" 1

# 3b. SHOW_NAMES=1 prints usernames
out="$(env -i PATH="$P" FAKE_AWS_LOG="$FAKE_AWS_LOG" FAKE_READ_ATTRS="email email_verified" SHOW_NAMES=1 \
  COGNITO_USER_POOL_ID=p COGNITO_APP_CLIENT_ID=c /bin/bash "$script" 2>&1)"
check "SHOW_NAMES=1 bob listed" "$out" "^bob$" 1
check "SHOW_NAMES=1 carol listed" "$out" "^carol$" 1
check "SHOW_NAMES=1 alice not listed" "$out" "^alice$" 0
check "SHOW_NAMES=1 dave (True) not listed" "$out" "^dave$" 0

# 3c. SHOW_NAMES=0 still hides
out="$(env -i PATH="$P" FAKE_AWS_LOG="$FAKE_AWS_LOG" FAKE_READ_ATTRS="email_verified" SHOW_NAMES=0 \
  COGNITO_USER_POOL_ID=p COGNITO_APP_CLIENT_ID=c /bin/bash "$script" 2>&1)"
check "SHOW_NAMES=0 hides bob" "$out" "^bob$" 0

# 4. email_verified absent
out="$(env -i PATH="$P" FAKE_AWS_LOG="$FAKE_AWS_LOG" FAKE_READ_ATTRS="email name" \
  COGNITO_USER_POOL_ID=p COGNITO_APP_CLIENT_ID=c /bin/bash "$script" 2>&1)"
check "email_verified missing" "$out" "ReadAttributes: NO" 1

# 5. ReadAttributes None and empty: all readable, no false NO
out="$(env -i PATH="$P" FAKE_AWS_LOG="$FAKE_AWS_LOG" FAKE_READ_ATTRS="None" \
  COGNITO_USER_POOL_ID=p COGNITO_APP_CLIENT_ID=c /bin/bash "$script" 2>&1)"
check "None: all readable message" "$out" "ReadAttributes not set: all attributes are readable (email_verified readable: YES)" 1
check "None: no false NO" "$out" "ReadAttributes: NO" 0
out="$(env -i PATH="$P" FAKE_AWS_LOG="$FAKE_AWS_LOG" FAKE_READ_ATTRS="" \
  COGNITO_USER_POOL_ID=p COGNITO_APP_CLIENT_ID=c /bin/bash "$script" 2>&1)"
check "empty: all readable message" "$out" "ReadAttributes not set: all attributes are readable" 1
check "empty: no false NO" "$out" "ReadAttributes: NO" 0

# 6. AWS_COGNITO_* names
out="$(env -i PATH="$P" FAKE_AWS_LOG="$FAKE_AWS_LOG" FAKE_READ_ATTRS="email_verified" \
  AWS_COGNITO_USER_POOL_ID=p AWS_COGNITO_APP_CLIENT_ID=c /bin/bash "$script" 2>&1)"
check "AWS_ names work" "$out" "count: 2" 1
check "AWS_ names reported" "$out" "Using env names: AWS_COGNITO_USER_POOL_ID, AWS_COGNITO_APP_CLIENT_ID" 1
check "values never printed" "$out" "Using env names: .*=" 0

# 6b. mixed pair
out="$(env -i PATH="$P" FAKE_AWS_LOG="$FAKE_AWS_LOG" FAKE_READ_ATTRS="email_verified" \
  COGNITO_USER_POOL_ID=p AWS_COGNITO_APP_CLIENT_ID=c /bin/bash "$script" 2>&1)"
check "mixed names reported" "$out" "Using env names: COGNITO_USER_POOL_ID, AWS_COGNITO_APP_CLIENT_ID" 1

# 7. only the two read calls were made, and no email attribute was requested
calls="$(cat "$tmp/log")"
check "only list-users or describe" "$(printf '%s' "$calls" | grep -v -e 'list-users' -e 'describe-user-pool-client')" "." 0
check "no admin or delete call" "$calls" "admin\|delete\|confirm\|update" 0

rm -r "$tmp"
if [ "$fails" -eq 0 ]; then echo "ALL PASS"; else echo "$fails FAILED"; fi
[ "$fails" -eq 0 ]
