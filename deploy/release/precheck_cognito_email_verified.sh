#!/usr/bin/env bash
# READ-ONLY pre-deploy check for the 18+ gate (PR 223).
# Run with bash. The owner sets two env names first (no values are stored here):
#   COGNITO_USER_POOL_ID, COGNITO_APP_CLIENT_ID
# Optional: AWS_REGION or AWS_DEFAULT_REGION for the aws CLI.
# Calls only: cognito-idp list-users, cognito-idp describe-user-pool-client.
# Prints usernames only (no emails, no other attributes).

if ! command -v aws >/dev/null 2>&1; then
  echo "STOP: the aws CLI is not installed or not on PATH."
  exit 2
fi
if [ -z "${COGNITO_USER_POOL_ID:-}" ] || [ -z "${COGNITO_APP_CLIENT_ID:-}" ]; then
  echo "STOP: set the env names COGNITO_USER_POOL_ID and COGNITO_APP_CLIENT_ID first."
  exit 2
fi

echo "== Users whose email_verified is false or missing =="
# --query keeps only Username and the email_verified value. No email is requested.
# --output text prints one line per user: Username <tab> value (None when missing).
if ! rows=$(aws cognito-idp list-users --user-pool-id "$COGNITO_USER_POOL_ID" \
    --query "Users[].[Username, Attributes[?Name=='email_verified'].Value | [0]]" \
    --output text); then
  echo "STOP: list-users failed. Nothing was changed."
  exit 3
fi

count=0
names=""
while IFS=$'\t' read -r username verified; do
  [ -z "$username" ] && continue
  if [ "$(printf '%s' "$verified" | tr '[:upper:]' '[:lower:]')" != "true" ]; then
    count=$((count + 1))
    names="${names}${username}"$'\n'
  fi
done <<EOF
$rows
EOF
echo "count: $count"
if [ "$count" -gt 0 ]; then
  printf '%s' "$names"
fi

echo
echo "== App client ReadAttributes =="
if ! read_attrs=$(aws cognito-idp describe-user-pool-client \
    --user-pool-id "$COGNITO_USER_POOL_ID" --client-id "$COGNITO_APP_CLIENT_ID" \
    --query "UserPoolClient.ReadAttributes" --output text); then
  echo "STOP: describe-user-pool-client failed. Nothing was changed."
  exit 3
fi
echo "ReadAttributes: $read_attrs"
found=no
for a in $read_attrs; do
  [ "$a" = "email_verified" ] && found=yes
done
if [ "$found" = yes ]; then
  echo "email_verified is in ReadAttributes: YES"
else
  echo "email_verified is in ReadAttributes: NO (the ID token may lack the claim; logins would be refused)"
fi
echo
echo "Done. Read-only: no user was changed."
