#!/usr/bin/env bash
# WT-01: the nginx file sends exactly /sitemap.xml to Django, before the SPA fallback.
# Text check only, no nginx run. Run: bash deploy/tests/test_nginx_sitemap.sh
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONF="$HERE/../nginx-eusam.conf"
fail() { echo "FAIL $1"; exit 1; }

grep -q '^    location = /sitemap.xml {' "$CONF" || fail "no exact location for /sitemap.xml"
block="$(awk '/location = \/sitemap.xml \{/{f=1} f{print} f&&/\}/{exit}' "$CONF")"
echo "$block" | grep -q 'proxy_pass http://127.0.0.1:8002;' || fail "sitemap block does not proxy to the app"
echo "$block" | grep -q 'proxy_set_header Host \$host;' || fail "sitemap block does not pass Host"
grep -q 'location / {' "$CONF" || fail "SPA fallback missing"
echo "ok   nginx sends /sitemap.xml to Django"
