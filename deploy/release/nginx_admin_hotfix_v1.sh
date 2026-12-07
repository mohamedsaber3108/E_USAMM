#!/bin/bash
# nginx admin hotfix v1. Owner-run on the live server as ubuntu (sudo needed).
# Moves Django admin to /django-admin/ and serves /admin and /admin/* from the SPA.
# Usage: bash deploy/release/nginx_admin_hotfix_v1.sh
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

# One check: NAME PATH. 200 and the SPA shell marker.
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
    local bad=0 p out st loc
    for p in /admin /admin/practice-templates /admin/ai-control /admin/packages /admin/feature-flags; do
        spa_check "$p" || bad=1
    done
    local try loc_ok=0
    for try in 1 2; do
        out=$(curl -s -o /dev/null -w "%{http_code} %{redirect_url}" --max-time 15 "$DOMAIN/django-admin/")
        st="${out%% *}"
        loc="${out#* }"
        case "$loc" in
            "$DOMAIN"/django-admin/login/*) loc_ok=1 ;;
            /django-admin/login/*) loc_ok=1 ;;
            *) loc_ok=0 ;;
        esac
        if [ "$st" = "302" ] && [ "$loc_ok" = "1" ]; then break; fi
        [ "$try" = "1" ] && sleep 3
    done
    if [ "$st" = "302" ] && [ "$loc_ok" = "1" ]; then
        say "OK   /django-admin/ 302 to $loc"
    else
        say "FAIL /django-admin/ got $st $loc (needs 302 to /django-admin/login/)"
        bad=1
    fi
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

if re.search(r"location\s+(\^~\s+)?/django-admin/", text):
    print("ALREADY: file already has a /django-admin/ block")
    sys.exit(3)

# Only the location /admin/ { ... } block that contains proxy_pass (no nested braces).
pat = re.compile(r"[ \t]*location\s+(\^~\s+)?/admin/?\s*\{[^{}]*proxy_pass[^{}]*\}[ \t]*\n?")
matches = list(pat.finditer(text))
if len(matches) != 1:
    print("NOMATCH: expected exactly 1 admin proxy block, found %d" % len(matches))
    sys.exit(2)

m = matches[0]
block = m.group(0)
# /django-admin/ keeps the same proxy_pass and headers as the old admin block.
django_block = re.sub(r"location\s+(\^~\s+)?/admin/?", "location /django-admin/", block, count=1)
if not django_block.endswith("\n"):
    django_block += "\n"
spa = (
    "\n"
    "    # SPA admin pages: direct load must give index.html.\n"
    "    location = /admin {\n"
    "        try_files /index.html =404;\n"
    "    }\n"
    "\n"
    "    location /admin/ {\n"
    "        try_files $uri /index.html;\n"
    "    }\n"
)
new = text[: m.start()] + django_block + spa + text[m.end():]
open(dst, "w").write(new)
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

    say "step 2: backend must already serve /django-admin/ (code release first)"
    rc=$(curl -s -o /dev/null -w "%{http_code}" --max-time 15 -H "Host: edu.usamif.com" -H "X-Forwarded-Proto: https" "$BACKEND/django-admin/")
    if [ "$rc" = "404" ] || [ "$rc" = "000" ]; then
        say "STOP: backend $BACKEND/django-admin/ answered $rc. deploy the code release first"
        return 1
    elif [ "$rc" = "302" ]; then
        say "backend /django-admin/ answers 302"
    else
        say "STOP: backend $BACKEND/django-admin/ answered $rc (expected 302). deploy the code release first"
        return 1
    fi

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
