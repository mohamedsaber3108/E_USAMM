#!/bin/bash
# nginx hide Django admin v1. Owner-run on the live server as ubuntu (sudo needed).
# Makes /django-admin/ answer 404 to the public. Superusers use an SSH tunnel to 127.0.0.1:8002.
# Run after nginx_admin_hotfix_v1.sh (it needs the /django-admin/ block to exist).
# Usage: bash deploy/release/nginx_hide_django_admin_v1.sh
# Prints SUMMARY| lines. On any failed check it restores the backup and prints RESTORED.
# No secrets are read or printed. Never calls exit.

DOMAIN="${DOMAIN:-https://edu.usamif.com}"
BACKEND="${BACKEND:-http://127.0.0.1:8002}"
SITE_NAME="edu.usamif.com"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP_DIR="$HOME/eusam-backups"
BACKUP="$BACKUP_DIR/nginx-$STAMP.conf"
WORK="$(mktemp -d)"
LIVE=""

say() { echo "SUMMARY| $*"; }

# Restore the backup over the live file, test, reload.
restore() {
    say "restoring $BACKUP to $LIVE"
    sudo cp "$BACKUP" "$LIVE"
    if sudo nginx -t; then
        sudo systemctl reload nginx
        say "RESTORED (nginx reloaded with the old file)"
    else
        say "RESTORED FILE BUT nginx -t FAILS. Check $LIVE by hand. Backup: $BACKUP"
    fi
}

# Find the live file that serves edu.usamif.com. Sets LIVE.
find_live() {
    local f
    for f in $(sudo nginx -T 2>/dev/null | grep -E '^# configuration file ' | sed -e 's/^# configuration file //' -e 's/:$//' | sort -u); do
        case "$f" in
            /etc/nginx/sites-enabled/*)
                if sudo grep -q "server_name[[:space:]].*$SITE_NAME" "$f"; then
                    LIVE="$(readlink -f "$f")"
                    return 0
                fi
                ;;
        esac
    done
    return 1
}

spa_check() {
    spa_once "$1" && return 0
    say "retry $1 in 3 seconds"
    sleep 3
    spa_once "$1"
}

spa_once() {
    local p="$1" f st
    f="$WORK/spa.html"
    st=$(curl -s -o "$f" -w "%{http_code}" --max-time 15 "$DOMAIN$p")
    if [ "$st" = "200" ] && grep -q 'id="root"' "$f"; then
        say "OK   $p 200 + SPA shell"
        return 0
    fi
    say "FAIL $p got $st (needs 200 and id=\"root\")"
    return 1
}

verify_all() {
    local bad=0 st try
    spa_check /admin || bad=1
    for try in 1 2; do
        st=$(curl -s -o /dev/null -w "%{http_code}" --max-time 15 "$DOMAIN/django-admin/")
        [ "$st" = "404" ] && break
        [ "$try" = "1" ] && sleep 3
    done
    if [ "$st" = "404" ]; then say "OK   /django-admin/ 404 (hidden)"; else say "FAIL /django-admin/ got $st (needs 404)"; bad=1; fi
    st=$(curl -s -o /dev/null -w "%{http_code}" --max-time 15 "$DOMAIN/api/v1/courses/")
    if [ "$st" != "200" ]; then
        sleep 3
        st=$(curl -s -o /dev/null -w "%{http_code}" --max-time 15 "$DOMAIN/api/v1/courses/")
    fi
    if [ "$st" = "200" ]; then say "OK   /api/v1/courses/ 200"; else say "FAIL /api/v1/courses/ got $st"; bad=1; fi
    return $bad
}

# The edit. Reads the live file, writes the new text to the second argument.
cat > "$WORK/edit.py" <<'PYEOF'
import re
import sys

src, dst = sys.argv[1], sys.argv[2]
text = open(src).read()

# Only the location /django-admin/ { ... } block (no nested braces).
pat = re.compile(r"[ \t]*location\s+(\^~\s+)?/django-admin/?\s*\{[^{}]*\}[ \t]*\n?")
matches = list(pat.finditer(text))
if len(matches) != 1:
    print("NOMATCH: expected exactly 1 /django-admin/ block, found %d" % len(matches))
    sys.exit(2)

m = matches[0]
if re.search(r"location\s+\^~\s+/django-admin\s*\{", m.group(0)) and re.search(r"return\s+404\s*;", m.group(0)) and "proxy_pass" not in m.group(0):
    print("ALREADY: /django-admin/ block already returns 404")
    sys.exit(3)

new_block = (
    "    # Old Django admin is hidden from the public: always 404.\n"
    "    # Superusers reach it only through an SSH tunnel to 127.0.0.1:8002.\n"
    "    location ^~ /django-admin {\n"
    "        return 404;\n"
    "    }\n"
)
open(dst, "w").write(text[: m.start()] + new_block + text[m.end():])
print("EDITED")
PYEOF

run() {
    local rc

    say "step 1: find live file for $SITE_NAME"
    if find_live; then
        say "live file: $LIVE"
    else
        say "STOP: no file under /etc/nginx/sites-enabled has server_name $SITE_NAME"
        return 1
    fi

    say "step 2: backend must be up"
    rc=$(curl -s -o /dev/null -w "%{http_code}" --max-time 15 -H "Host: edu.usamif.com" -H "X-Forwarded-Proto: https" "$BACKEND/api/v1/courses/")
    if [ "$rc" = "200" ]; then
        say "backend /api/v1/courses/ answers 200"
    else
        say "STOP: backend $BACKEND/api/v1/courses/ answered $rc"
        return 1
    fi
    rc=$(curl -s -o /dev/null -w "%{http_code}" --max-time 15 -H "Host: edu.usamif.com" -H "X-Forwarded-Proto: https" "$BACKEND/django-admin/")
    say "info: backend /django-admin/ answers $rc (404 once the hide code release is live, 302 before)"

    say "step 3: backup"
    mkdir -p "$BACKUP_DIR"
    if sudo cp "$LIVE" "$BACKUP"; then
        say "backup: $BACKUP"
    else
        say "STOP: backup failed, nothing changed"
        return 1
    fi

    say "step 4: edit"
    sudo cat "$LIVE" > "$WORK/live.conf"
    python3 "$WORK/edit.py" "$WORK/live.conf" "$WORK/new.conf"
    rc=$?
    if [ "$rc" = "3" ]; then
        say "STOP: already patched, nothing changed"
        return 1
    elif [ "$rc" != "0" ]; then
        say "STOP: edit failed (code $rc), live file untouched"
        return 1
    fi
    echo "----- diff (old, new) -----"
    diff -u "$WORK/live.conf" "$WORK/new.conf"
    echo "----- end diff -----"

    say "step 5: install and nginx -t"
    sudo cp "$WORK/new.conf" "$LIVE"
    if sudo nginx -t; then
        say "nginx -t ok"
    else
        say "STOP: nginx -t failed"
        restore
        return 1
    fi

    say "step 6: reload"
    if sudo systemctl reload nginx; then
        say "nginx reloaded, waiting 5 seconds for old workers to finish"
        sleep 5
    else
        say "STOP: reload failed"
        restore
        return 1
    fi

    say "step 7: verify"
    if verify_all; then
        say "ALL CHECKS PASSED. Undo if needed: sudo cp $BACKUP $LIVE then sudo nginx -t then sudo systemctl reload nginx"
        return 0
    fi
    say "STOP: a check failed"
    restore
    say "re-checking after restore"
    return 1
}

if run; then
    say "DONE"
else
    say "NOT APPLIED or RESTORED. Read the lines above. Backup (if made): $BACKUP"
fi
rm -rf "$WORK"
