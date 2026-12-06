#!/usr/bin/env bash
# READ-ONLY pre-deploy check for the 18+ gate (PR 223).
# Run with bash. The owner sets two env names first (no values are stored here).
# Either pair works; the first name of each pair that is set is used:
#   COGNITO_USER_POOL_ID    or AWS_COGNITO_USER_POOL_ID
#   COGNITO_APP_CLIENT_ID   or AWS_COGNITO_APP_CLIENT_ID
# Optional: AWS_REGION or AWS_DEFAULT_REGION for the aws CLI.
# Optional: SHOW_NAMES=1 prints the usernames. Default prints counts only.
# Calls only: cognito-idp list-users, cognito-idp describe-user-pool-client.
# No emails, no other attributes. No exit is used, so it is safe to paste into
# an SSH session: on a problem it prints "STOP: <reason>" and skips the rest.

OK=1
pool_id=""
client_id=""
pool_name=""
client_name=""

if ! command -v aws >/dev/null 2>&1; then
  echo "STOP: the aws CLI is not installed or not on PATH."
  OK=0
fi

if [ "$OK" = 1 ]; then
  if [ -n "${COGNITO_USER_POOL_ID:-}" ]; then
    pool_id="$COGNITO_USER_POOL_ID"; pool_name="COGNITO_USER_POOL_ID"
  elif [ -n "${AWS_COGNITO_USER_POOL_ID:-}" ]; then
    pool_id="$AWS_COGNITO_USER_POOL_ID"; pool_name="AWS_COGNITO_USER_POOL_ID"
  fi
  if [ -n "${COGNITO_APP_CLIENT_ID:-}" ]; then
    client_id="$COGNITO_APP_CLIENT_ID"; client_name="COGNITO_APP_CLIENT_ID"
  elif [ -n "${AWS_COGNITO_APP_CLIENT_ID:-}" ]; then
    client_id="$AWS_COGNITO_APP_CLIENT_ID"; client_name="AWS_COGNITO_APP_CLIENT_ID"
  fi
  if [ -z "$pool_id" ] || [ -z "$client_id" ]; then
    echo "STOP: set the env names COGNITO_USER_POOL_ID (or AWS_COGNITO_USER_POOL_ID) and COGNITO_APP_CLIENT_ID (or AWS_COGNITO_APP_CLIENT_ID) first."
    OK=0
  else
    echo "Using env names: $pool_name, $client_name"
  fi
fi

if [ "$OK" = 1 ]; then
  echo "== Users whose email_verified is false or missing =="
  # --query keeps only Username and the email_verified value. No email is requested.
  # --output text prints one line per user: Username <tab> value (None when missing).
  if rows=$(aws cognito-idp list-users --user-pool-id "$pool_id" \
      --query "Users[].[Username, Attributes[?Name=='email_verified'].Value | [0]]" \
      --output text); then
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
      if [ "${SHOW_NAMES:-}" = "1" ]; then
        printf '%s' "$names"
      else
        echo "(usernames hidden: set SHOW_NAMES=1 to print them)"
      fi
    fi
  else
    echo "STOP: list-users failed. Nothing was changed."
    OK=0
  fi
fi

if [ "$OK" = 1 ]; then
  echo
  echo "== App client ReadAttributes =="
  if read_attrs=$(aws cognito-idp describe-user-pool-client \
      --user-pool-id "$pool_id" --client-id "$client_id" \
      --query "UserPoolClient.ReadAttributes" --output text); then
    trimmed="$(printf '%s' "$read_attrs" | tr -d '[:space:]')"
    if [ -z "$trimmed" ] || [ "$trimmed" = "None" ]; then
      echo "ReadAttributes not set: all attributes are readable (email_verified readable: YES)"
    else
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
    fi
  else
    echo "STOP: describe-user-pool-client failed. Nothing was changed."
    OK=0
  fi
fi

if [ "$OK" = 1 ]; then
  echo
  echo "Done. Read-only: no user was changed."
fi
