#!/usr/bin/env bash
# WT-02b text tests for deploy/nginx-eusam.conf and deploy/nginx-seo-shell.inc. No nginx run, no network.
# Run: bash deploy/tests/test_seo_shell_nginx.sh
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONF="$HERE/../nginx-eusam.conf"
INC="$HERE/../nginx-seo-shell.inc"
PASS=0
FAIL=0
ok() { PASS=$((PASS + 1)); echo "ok   $1"; }
bad() { FAIL=$((FAIL + 1)); echo "FAIL $1"; }
# t "name" command...  : passes when the command succeeds
t() { local n="$1"; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }

# Main conf: the map block.
MAPBLOCK="$(awk '/^map \$http_user_agent \$wt_seo_bot \{/{f=1} f{print} f&&/^\}/{exit}' "$CONF")"
t "conf has the wt_seo_bot map" test -n "$MAPBLOCK"
t "map default is 0" grep -q '^    default 0;' <<<"$MAPBLOCK"
RX="$(grep -o '~\*(.*)' <<<"$MAPBLOCK" | sed 's/^~\*(//; s/)$//')"
t "map has a case-insensitive regex" test -n "$RX"
for ua in "facebookexternalhit/1.1" "Facebot" "Twitterbot/1.0" "LinkedInBot/1.0" "WhatsApp/2.23" "Slackbot-LinkExpanding 1.0" "TelegramBot (like TwitterBot)" "Mozilla/5.0 (compatible; Discordbot/2.0)" "Pinterestbot/1.0" "Mozilla/5.0 (compatible; Googlebot/2.1)" "Mozilla/5.0 (compatible; bingbot/2.0)"; do
  t "bot UA maps to 1: $ua" grep -Eiq "($RX)" <<<"$ua"
done
for ua in "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36" "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile Safari/604.1" ""; do
  if grep -Eiq "($RX)" <<<"$ua"; then bad "browser UA maps to 0: $ua"; else ok "browser UA maps to 0: ${ua:0:30}"; fi
done

# Main conf: exactly one include of the switch file, and no bot routing of its own for WT-02b.
t "exactly one include line" test "$(grep -c '^[[:space:]]*include ' "$CONF")" = 1
t "the include is the seo-shell.inc path" grep -q '^    include /etc/nginx/eusam/seo-shell.inc;$' "$CONF"
t "conf does not mention /seo/shell (routing lives in the inc)" test "$(grep -c '/seo/shell' "$CONF")" = 0
t "wt_seo_bot appears only in the map line" test "$(grep -c 'wt_seo_bot' "$CONF")" = 1

# Existing blocks untouched.
t "T-21a map still there" grep -q 'map \$http_user_agent \$seo_bot' "$CONF"
t "T-21a course location still there" grep -q 'location ~ \^/courses/' "$CONF"
t "sitemap location still there" grep -q 'location = /sitemap.xml' "$CONF"
t "django-admin 404 still there" grep -q 'location \^~ /django-admin' "$CONF"
if grep -q 'location \^~ /h5p' "$CONF"; then
  t "h5p ^~ locations present and not in the inc" test "$(grep -c 'h5p' "$INC")" = 0
else
  ok "no h5p locations in this base (J08b not merged here)"
fi

# The inc file: four public locations plus named ones.
PUB="$(grep -E '^location [^@]' "$INC")"
t "inc has 4 public locations" test "$(grep -c . <<<"$PUB")" = 4
t "location /" grep -q '^location = / {' "$INC"
t "location courses" grep -q 'location ~ \^/courses/\[A-Za-z0-9_-\]+/?\$ {' "$INC"
t "location programs" grep -q 'location ~ \^/programs/\[A-Za-z0-9_-\]+/?\$ {' "$INC"
t "location certificates verify" grep -q 'location ~ "\^/certificates/verify/' "$INC"
t "GET and HEAD only" test "$(grep -c '"^1(GET|HEAD)\$"' "$INC")" = 4
t "no POST or other method routed" test "$(grep -ci 'POST\|PUT\|DELETE\|PATCH' "$INC")" = 0
t "error_page fallback to SPA covers 404 500 502 503 504 (4 named shells)" test "$(grep -c 'error_page 404 500 502 503 504 = @wt_spa;' "$INC")" = 4
t "5s connect timeout in 4 shell proxies" test "$(grep -c 'proxy_connect_timeout 5s;' "$INC")" = 4
t "5s read timeout in 4 shell proxies" test "$(grep -c 'proxy_read_timeout 5s;' "$INC")" = 4
t "X-Forwarded-For set in 4 shell proxies" test "$(grep -c 'proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;' "$INC")" = 4

# Security headers: every location that serves index.html must carry the full server set.
SECRX='add_header (Strict-Transport-Security|X-Content-Type-Options|X-Frame-Options|X-XSS-Protection|Referrer-Policy|Permissions-Policy|Content-Security-Policy) '
SRV="$(grep -E "^    $SECRX" "$CONF" | sed 's/^ *//' | sort)"
t "server block has 7 security headers" test "$(grep -c . <<<"$SRV")" = 7
IDXBLOCKS=0
for name in 'location = /' 'location ~ ^/courses/' 'location ~ ^/programs/' 'location ~ "^/certificates/' 'location @wt_spa'; do
  BLK="$(awk -v k="$name" 'index($0,k)==1{f=1} f{print} f&&/^}/{exit}' "$INC")"
  t "block has try_files index.html: $name" grep -q 'try_files /index.html' <<<"$BLK"
  GOT="$(grep -E "^    $SECRX" <<<"$BLK" | sed 's/^ *//' | sort)"
  t "full server header set equals server block: $name" test "$GOT" = "$SRV"
  t "Vary User-Agent present: $name" grep -q 'add_header Vary User-Agent always;' <<<"$BLK"
  IDXBLOCKS=$((IDXBLOCKS + 1))
done
t "every try_files index.html block was checked" test "$(grep -c 'try_files /index.html' "$INC")" = "$IDXBLOCKS"
t "SPA fallback location exists" grep -q '^location @wt_spa {' "$INC"
t "recursive_error_pages on in every location" test "$(grep -c 'recursive_error_pages on;' "$INC")" = 8
t "proxies to the shell paths only" test "$(grep -c 'rewrite .* /seo/shell/' "$INC")" = 4
t "no other proxy_pass target" test "$(grep -c 'proxy_pass http://127.0.0.1:8002;' "$INC")" = 4
t "inc has no include or server block" test "$(grep -c '^[[:space:]]*\(include\|server\) ' "$INC")" = 0

echo "passed=$PASS failed=$FAIL"
[ "$FAIL" = 0 ]
