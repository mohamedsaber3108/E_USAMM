# ======================================================================
# flags_on_v1: turn ON the READY flags, one at a time, with a re-check after each.
# Paste this block into the server shell as the repo owner (same user as the deploy block).
# It never uses exit: a failed step prints STOP and every later step is skipped.
# READY flags only, in the order of docs/decisions/P18-FULL-PLAN.md section 5:
#   S11 JOURNEY_V2_ENABLED, then S13 SIM_ENGINE_V2_ENABLED.
# NEVER touched here: PAYMENTS_ENABLED, ORDER_REF_V2, PROMO_ENGINE_V2, RECEIPTS_ENABLED,
#   ORDER_BUNDLE_V2_ENABLED, AI_VAULT_*, KB_*, ADMIN_MFA_REQUIRED, ENTITLEMENTS_ENFORCE,
#   ORIGIN_CHECK_MODE, PUBLISH_FLOOR_MODE (money, AI spend, secrets or an owner decision).
# Flag values live only in /etc/eusam/flags.env. No secret is read or printed.
# ======================================================================
MIN_TAG="${MIN_TAG:-release-20261206-3}"   # the live checkout must contain this tag
export PATH="/home/ubuntu/.local/bin:$PATH"
R=/home/ubuntu/.openclaw/workspace-architect/E-USAM
BE="$R/backend"
PY="$BE/.venv/bin/python"
UNIT=eusam-backend.service
BK="$HOME/eusam-backups"
DOM=https://edu.usamif.com
FLAGS_ENV=/etc/eusam/flags.env
DROPIN_DIR=/etc/systemd/system/eusam-backend.service.d
STAMP=$(date +%Y%m%d-%H%M%S)

OK=1; RES=(); DUMP=""; DBNAME=""; DBHOST=""; DBENG=""; UNITS=""; UGRP=""; CUR=""
N_ON=0; N_SKIP=0; N_BACK=0; BAD_FLAG=""
res()  { RES+=("$1|$2"); echo "[$1] $2"; }
stop() { echo "STOP: $*"; OK=0; }
code() { curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$1"; }
# mg runs manage.py with the same venv python and settings as the deploy block.
mg()   { ( cd "$BE" && DJANGO_SETTINGS_MODULE=config.settings.production "$PY" manage.py "$@" ); }
# mgf is mg with the values from the flags file loaded first (only flag lines live in that file).
mgf()  { ( set -a; if sudo test -f "$FLAGS_ENV"; then . <(sudo cat "$FLAGS_ENV"); fi; set +a; cd "$BE" && DJANGO_SETTINGS_MODULE=config.settings.production "$PY" manage.py "$@" ); }

DBPY='from django.conf import settings
d = settings.DATABASES["default"]
print("DB|ENGINE|" + str(d.get("ENGINE")))
print("DB|HOST|" + (str(d.get("HOST") or "") or "local"))
print("DB|NAME|" + str(d.get("NAME")))'

unit_wait() {
  local i
  for i in $(seq 1 12); do
    if [ "$(systemctl is-active $UNIT)" = "active" ]; then return 0; fi
    sleep 5
  done
  return 1
}
restart_units() {
  sudo systemctl restart $UNIT
  for u in $UNITS; do sudo systemctl restart "$u"; done
  sleep 5
}
# set_flag NAME VALUE : replace the NAME line in the flags file, never duplicate it. Prints nothing but the result.
set_flag() {
  local n="$1" v="$2" tmp
  tmp=$(mktemp) || return 1
  if sudo test -f "$FLAGS_ENV"; then sudo grep -v "^${n}=" "$FLAGS_ENV" > "$tmp"; fi
  printf '%s=%s\n' "$n" "$v" >> "$tmp"
  sudo install -m 0640 -o root -g "$UGRP" "$tmp" "$FLAGS_ENV" || { rm -f "$tmp"; return 1; }
  rm -f "$tmp"
  if [ "$(sudo grep -c "^${n}=" "$FLAGS_ENV")" != "1" ]; then return 1; fi
  sudo systemctl daemon-reload
}
# flag_is_on NAME : prints True or False from Django settings with the flags file loaded.
flag_is_on() {
  mgf shell -c "from django.conf import settings
print('FLAGVAL|' + str(bool(getattr(settings, '$1', False))))" 2>/dev/null </dev/null | grep '^FLAGVAL|' | cut -d'|' -f2
}
# health_ok : health 200 and database connected (retries for a slow start).
health_ok() {
  local i c b
  for i in 1 2 3 4 5 6; do
    c=$(code "$DOM/api/v1/health/")
    if [ "$c" = "200" ]; then
      b=$(curl -s --max-time 15 "$DOM/api/v1/health/")
      if printf '%s' "$b" | grep -Eq '"database": *"connected"'; then return 0; fi
    fi
    sleep 5
  done
  return 1
}

# recheck NAME URLPATH EXPECT_CODE : every check after a change. Returns 0 only when all pass.
recheck() {
  local n="$1" p="$2" want="$3" c
  if ! unit_wait; then res FAIL "$n: $UNIT not active"; return 1; fi
  if ! health_ok; then res FAIL "$n: health is not 200 with database connected"; return 1; fi
  if ! sudo systemctl show $UNIT -p EnvironmentFiles | grep -qF "$FLAGS_ENV"; then res FAIL "$n: $UNIT does not list $FLAGS_ENV"; return 1; fi
  if [ "$(flag_is_on "$n")" != "True" ]; then res FAIL "$n: settings do not read True with the flags file"; return 1; fi
  c=$(code "$DOM$p")
  if [ "$c" != "$want" ]; then res FAIL "$n: $p gave $c, expected $want"; return 1; fi
  echo "$n: unit active, health 200, database connected, $p = $c"
  return 0
}

# turn_on NAME STEP URLPATH CODE_WHEN_OFF CODE_WHEN_ON WHAT
turn_on() {
  local n="$1" step="$2" p="$3" off="$4" on="$5" what="$6" base
  echo "=== $step: $n ON ($what) ==="
  if [ "$(flag_is_on "$n")" = "True" ]; then N_SKIP=$((N_SKIP + 1)); res SKIP "$n already on, nothing changed"; return 0; fi
  base=$(code "$DOM$p")
  if [ "$base" != "$off" ]; then stop "$n baseline: $p gave $base, expected $off while off. Nothing changed for this flag."; res FAIL "$n baseline $base"; BAD_FLAG="$n"; return 0; fi
  if ! set_flag "$n" true; then stop "$n: could not write $FLAGS_ENV"; res FAIL "$n write failed"; BAD_FLAG="$n"; set_flag "$n" false; return 0; fi
  echo "flag line now: $n=true"
  restart_units
  if recheck "$n" "$p" "$on"; then
    N_ON=$((N_ON + 1)); res PASS "$n ON ($step, $what)"
  else
    echo "=== $n failed its re-check: turning it back OFF ==="
    set_flag "$n" false && restart_units
    BAD_FLAG="$n"; N_BACK=$((N_BACK + 1))
    if unit_wait && health_ok; then res FAIL "$n turned back OFF, health is 200 again"; else res FAIL "$n turned back OFF but health is NOT ok: tell the Lead now"; fi
    stop "$n failed after turning on. It is OFF again. Later flags were not touched."
  fi
}

# ---------- stage 0: checks, nothing is changed ----------
echo "=== 0. CHECKS ==="
echo "host: $(hostname)   utc: $(date -u +%FT%TZ)   stamp: $STAMP"
if [ "$(id -un)" = "$(stat -c %U "$R" 2>/dev/null)" ]; then res PASS "running as the repo owner ($(id -un))"
else stop "run this block as the repo owner, not root. Nothing was changed."; fi
if [ "$OK" = 1 ]; then
  if [ ! -x "$PY" ] || [ ! -d "$R/.git" ]; then stop "python or git repo not found under $R"; else echo "venv python: $PY ($("$PY" -V 2>&1))"; fi
fi
if [ "$OK" = 1 ]; then
  if [ "$(systemctl is-active $UNIT)" != "active" ]; then stop "$UNIT is not active"; else res PASS "$UNIT active"; fi
fi
if [ "$OK" = 1 ]; then
  CUR=$(git -C "$R" rev-parse HEAD 2>/dev/null)
  echo "live commit: ${CUR:-unknown}"
  MINSHA=$(git -C "$R" rev-parse -q --verify "refs/tags/$MIN_TAG^{commit}")
  if [ -z "$CUR" ] || [ -z "$MINSHA" ]; then stop "cannot read the live commit or tag $MIN_TAG (is the tag fetched?)"
  elif git -C "$R" merge-base --is-ancestor "$MINSHA" "$CUR"; then res PASS "live commit contains $MIN_TAG"
  else stop "live commit does not contain $MIN_TAG. These flags need that code. Nothing was changed."; fi
fi
if [ "$OK" = 1 ]; then
  if [ -f "$BE/api/courses/views_journey.py" ] && [ -f "$BE/api/simulations/views_v2.py" ] && [ -f "$BE/api/simulations/engine/fixtures/marketing_budget_v2.json" ]; then res PASS "journey and sim v2 code are on disk"
  else stop "journey or sim v2 code is missing on disk"; fi
fi
if [ "$OK" = 1 ]; then
  UGRP=$(systemctl show -p Group --value $UNIT 2>/dev/null)
  if [ -z "$UGRP" ]; then UUSR=$(systemctl show -p User --value $UNIT 2>/dev/null); if [ -n "$UUSR" ]; then UGRP=$(id -gn "$UUSR" 2>/dev/null); fi; fi
  if [ -z "$UGRP" ]; then stop "cannot find the group of $UNIT for $FLAGS_ENV (OWNER: which group runs the unit?)"; else echo "service group: $UGRP"; fi
fi
if [ "$OK" = 1 ]; then
  if health_ok; then res PASS "before: health 200, database connected"; else stop "before: health is not ok. Fix that first. Nothing was changed."; fi
fi

# ---------- stage 1: database dump (same method as the deploy block) ----------
if [ "$OK" = 1 ]; then
  echo "=== 1. DATABASE DUMP ==="
  DBOUT=$(mg shell -c "$DBPY" 2>&1 </dev/null | grep '^DB|')
  DBNAME=$(printf '%s\n' "$DBOUT" | grep '^DB|NAME|' | cut -d'|' -f3)
  DBHOST=$(printf '%s\n' "$DBOUT" | grep '^DB|HOST|' | cut -d'|' -f3)
  DBENG=$(printf '%s\n' "$DBOUT" | grep '^DB|ENGINE|' | cut -d'|' -f3)
  echo "engine: $DBENG   host: $DBHOST   name: $DBNAME"
  case "$DBENG" in *postgres*) : ;; *) stop "engine is not postgres. Tell the Lead." ;; esac
fi
if [ "$OK" = 1 ]; then
  case "$DBHOST" in local|localhost|127.0.0.1) : ;; *) stop "database host is not local ($DBHOST). Tell the Lead. Nothing was changed." ;; esac
  if [ "$DBNAME" != "eusam_db" ]; then stop "database name is ${DBNAME:-empty}, expected eusam_db. Tell the Lead. Nothing was changed."; fi
fi
if [ "$OK" = 1 ]; then
  mkdir -p "$BK" && chmod 700 "$BK"
  DUMP="$BK/eusam-PRE-flags-on-$STAMP.dump"
  ( umask 077; sudo -u postgres pg_dump -Fc "$DBNAME" > "$DUMP" )
  if [ ! -s "$DUMP" ]; then stop "dump missing or empty: $DUMP. No flag was changed."; fi
fi
if [ "$OK" = 1 ]; then
  sudo -u postgres pg_restore -l < "$DUMP" > /dev/null 2>&1 || stop "dump cannot be read back by pg_restore -l. No flag was changed."
fi
if [ "$OK" = 1 ]; then res PASS "database dump $(basename "$DUMP") ($(du -h "$DUMP" | cut -f1))"; fi

# ---------- stage 2: flags file and drop-in (one time, idempotent) ----------
if [ "$OK" = 1 ]; then
  echo "=== 2. FLAGS FILE AND DROP-IN ==="
  sudo mkdir -p /etc/eusam "$DROPIN_DIR" || stop "cannot create /etc/eusam or $DROPIN_DIR"
fi
if [ "$OK" = 1 ]; then
  if ! sudo test -f "$FLAGS_ENV"; then sudo install -m 0640 -o root -g "$UGRP" /dev/null "$FLAGS_ENV" || stop "cannot create $FLAGS_ENV"; fi
  sudo chown root:"$UGRP" "$FLAGS_ENV" && sudo chmod 640 "$FLAGS_ENV" || stop "cannot set owner or mode on $FLAGS_ENV"
fi
if [ "$OK" = 1 ]; then
  printf '[Service]\nEnvironmentFile=%s\n' "$FLAGS_ENV" | sudo tee "$DROPIN_DIR/flags.conf" > /dev/null || stop "cannot write the flags drop-in"
  sudo systemctl daemon-reload || stop "daemon-reload failed"
fi
if [ "$OK" = 1 ]; then
  UNITS=$(systemctl list-units --type=service --all --plain --no-legend 2>/dev/null | awk '{print $1}' | grep -E 'eusam.*(worker|rq|celery)' | grep -v "^$UNIT$")
  echo "extra units to restart: ${UNITS:-none}"
  res PASS "$FLAGS_ENV ready (0640 root:$UGRP), drop-in flags.conf written"
fi

# ---------- stage 3: the READY flags, one at a time, in plan order ----------
# S11: journey v2. Routes under /api/v1/courses/<slug>/journey/ answer 401 to anonymous users whether the flag is on or off
#      (auth is checked first), so the URL check proves no 5xx. The flag value itself is read from settings.
#      Only courses with structure_version=2 are affected: none exist until journeyize_courses is run.
if [ "$OK" = 1 ]; then
  turn_on JOURNEY_V2_ENABLED S11 /api/v1/courses/health-check-no-such-course/journey/outline/ 401 401 "learning journey for v2 courses"
fi
# S13: sim engine v2. Flag off: every route is 404 for everyone. Flag on: anonymous gets 401.
if [ "$OK" = 1 ]; then
  turn_on SIM_ENGINE_V2_ENABLED S13 /api/v1/simulations/sim/v2/sessions/1/ 404 401 "simulation engine v2 (marketing budget scenario)"
fi

# ---------- stage 4: final check ----------
if [ "$OK" = 1 ]; then
  echo "=== 4. FINAL CHECK ==="
  for P in /api/v1/courses/ /api/v1/bundles/ / /login; do
    C=$(code "$DOM$P")
    if [ "$C" = "200" ]; then res PASS "$P 200"; else res FAIL "$P $C"; OK=0; fi
  done
fi

# ---------- summary ----------
echo
echo "================= SUMMARY (paste back the lines that start with SUMMARY|) ================="
echo "SUMMARY|live_commit=${CUR:-none}"
if [ -n "$DUMP" ] && [ -s "$DUMP" ]; then echo "SUMMARY|dump=$(basename "$DUMP") size=$(du -h "$DUMP" | cut -f1)"; else echo "SUMMARY|dump=none"; fi
echo "SUMMARY|turned_on=$N_ON already_on=$N_SKIP turned_back_off=$N_BACK failed_flag=${BAD_FLAG:-none}"
for L in "${RES[@]}"; do echo "SUMMARY|RESULT|$L"; done
if [ "$OK" = 1 ]; then echo "SUMMARY|RESULT=PASS"; else echo "SUMMARY|RESULT=STOPPED (the flag named above is OFF again, or nothing was changed; the dump is the restore point)"; fi
echo "# Undo one flag: set its line in $FLAGS_ENV to false, run daemon-reload, restart $UNIT. DB restore is not needed: this block changes no table."
