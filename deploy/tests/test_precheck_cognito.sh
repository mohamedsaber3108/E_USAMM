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

# 1. aws CLI missing: nothing on PATH but the system dirs without aws.
out="$(env -i PATH=/nonexistent COGNITO_USER_POOL_ID=x COGNITO_APP_CLIENT_ID=y /bin/bash "$script" 2>&1)"
check "missing aws stops" "$out" "STOP: the aws CLI" 1

# 2. env names missing
out="$(env -i PATH="$tmp/bin:/usr/bin:/bin" /bin/bash "$script" 2>&1)"
check "missing env stops" "$out" "STOP: set the env names" 1

# 3. email_verified present
out="$(env -i PATH="$tmp/bin:/usr/bin:/bin" FAKE_AWS_LOG="$FAKE_AWS_LOG" FAKE_READ_ATTRS="email email_verified name" \
  COGNITO_USER_POOL_ID=p COGNITO_APP_CLIENT_ID=c /bin/bash "$script" 2>&1)"
check "count is 2" "$out" "count: 2" 1
check "bob listed" "$out" "^bob$" 1
check "carol listed" "$out" "^carol$" 1
check "alice not listed" "$out" "^alice$" 0
check "dave (True) not listed" "$out" "^dave$" 0
check "email_verified found" "$out" "ReadAttributes: YES" 1

# 4. email_verified absent
out="$(env -i PATH="$tmp/bin:/usr/bin:/bin" FAKE_AWS_LOG="$FAKE_AWS_LOG" FAKE_READ_ATTRS="email name" \
  COGNITO_USER_POOL_ID=p COGNITO_APP_CLIENT_ID=c /bin/bash "$script" 2>&1)"
check "email_verified missing" "$out" "ReadAttributes: NO" 1

# 5. only the two read calls were made, and no email attribute was requested
calls="$(cat "$tmp/log")"
check "only list-users or describe" "$(printf '%s' "$calls" | grep -v -e 'list-users' -e 'describe-user-pool-client')" "." 0
check "no admin or delete call" "$calls" "admin\|delete\|confirm\|update" 0

rm -r "$tmp"
if [ "$fails" -eq 0 ]; then echo "ALL PASS"; else echo "$fails FAILED"; exit 1; fi
