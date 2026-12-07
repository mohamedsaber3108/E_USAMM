# ======================= EDIT THIS ONE LINE =======================
TAG="release-20261208-8"
# ==================================================================
# Flags the owner turned on by decision: they pass whether on or off. Every other flag keeps its rule (must be off).
ALLOWED_ON="${ALLOWED_ON:-SIM_ENGINE_V2_ENABLED JOURNEY_V2_ENABLED PROGRAMS_ENABLED PRACTICE_V2_ENABLED LEADERBOARD_NEARBY_ENABLED EXPERIENCE_ENGINE_ENABLED}"
export ALLOWED_ON
ALLOW_ALTER="${ALLOW_ALTER:-no}"          # global switch stays no; see ALTER_OK for allowed migrations
ALTER_OK="ops.0002_pricing_approval_kind"   # choices-only AlterField, already applied live. Allowed by exact name only: any other AlterField, remove, rename, delete or drop stops the block. (Format: space-separated app.migration names.)
AGE_GATE_RESET="${AGE_GATE_RESET:-no}"    # yes = replace an existing AGE_GATE_EFFECTIVE_AT (moves the cutoff later; only with the Lead's OK)
AGE_ENV=/etc/eusam/age-gate.env
AGE_DROPIN_DIR=/etc/systemd/system/eusam-backend.service.d
AGE_AT=""
# Health reads the commit from env GIT_SHA first (backend/api/core/views.py). The release env file carries it.
REL_ENV=/etc/eusam/release.env
FLAGS_ENV=/etc/eusam/flags.env
SEEDS_RAN=""; SEEDS_SKIPPED=""
FLAGS_ON="${FLAGS_ON:-JOURNEY_V2_ENABLED SIM_ENGINE_V2_ENABLED PRACTICE_V2_ENABLED PROGRAMS_ENABLED LEADERBOARD_NEARBY_ENABLED EXPERIENCE_ENGINE_ENABLED}"   # turned on one at a time in stage 11, only after RESULT=PASS
FLAGS_ON_DONE=""; FLAGS_FAILED=""; UGRP=""
DOCKER_PRUNE="${DOCKER_PRUNE:-no}"        # yes = also run docker image and builder prune (dangling only)
# admin_ai mounts at /api/v1/admin/ (config/urls.py line 51). This route needs login.
ADMIN_P="${ADMIN_P:-/api/v1/admin/dashboard/}"
PRACTICE_P="${PRACTICE_P:-/api/v1/practice/problems/}"

export PATH="/home/ubuntu/.local/bin:$PATH"
UV=/home/ubuntu/.local/bin/uv
R=/home/ubuntu/.openclaw/workspace-architect/E-USAM
BE="$R/backend"
FE="$R/frontend"
PY="$BE/.venv/bin/python"
UNIT=eusam-backend.service
BK="$HOME/eusam-backups"
DOM=https://edu.usamif.com
STAMP=$(date +%Y%m%d-%H%M%S)

OK=1; VFAIL=0; CODE_MOVED=0; RES=(); RB_ST=""
DUMP=""; DBNAME=""; DBHOST=""; DBENG=""; OLD_SHA=""; NEW_SHA=""; WEB=""; USED_UV=no
FLAG_PASS=0; FLAG_TOTAL=0; FLAG_FAILS=""; PRE_PASS=0; PRE_TOTAL=0; PRE_FAILS=""
MIG_N="n/a"; REL_N="n/a"; UNITS=""; GIT_NOW=""; GIT_CMP="n/a"; DEPS_PATH="none"; CACHE_ST="unknown"
res()  { RES+=("$1|$2"); echo "[$1] $2"; }
stop() { echo "STOP: $*"; OK=0; }
code() { curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$1"; }
mg()   { ( cd "$BE" && DJANGO_SETTINGS_MODULE=config.settings.production "$PY" manage.py "$@" ); }
is5xx() { case "$1" in 5??|000|"") return 0 ;; *) return 1 ;; esac; }

DBPY='from django.conf import settings
d = settings.DATABASES["default"]
print("DB|ENGINE|" + str(d.get("ENGINE")))
print("DB|HOST|" + (str(d.get("HOST") or "") or "local"))
print("DB|NAME|" + str(d.get("NAME")))'

# Flags through Django settings, then os.environ. Prints only name, set or unset, PASS or FAIL. Never a value.
FLAGPY='import os
from django.conf import settings
OFF = ("", "0", "false", "no", "off")
ALLOWED = os.environ.get("ALLOWED_ON", "").split()
NAMES = ["PAYMENTS_ENABLED", "PAYMENTS_DEFAULT_PROVIDER", "ADMIN_MFA_REQUIRED", "AI_VAULT_ENABLED", "AI_VAULT_STRICT", "PROMO_ENGINE_V2", "RECEIPTS_ENABLED", "ORDER_REF_V2", "SIM_ENGINE_V2_ENABLED", "JOURNEY_V2_ENABLED", "KB_PUBLIC_LIBRARY_ENABLED", "CARD_QUALITY_BLOCKING", "PUBLISH_FLOOR_MODE"]
for n in NAMES:
    v = getattr(settings, n, None)
    if v is None:
        v = os.environ.get(n)
    if v is None:
        print("FLAG|" + n + "|unset|PASS" + ("|allowed" if n in ALLOWED else ""))
        continue
    l = str(v).lower()
    if n in ALLOWED:
        print("FLAG|" + n + "|set|PASS|allowed")
        continue
    if n == "PUBLISH_FLOOR_MODE":
        ok = l == "warn"
    elif n == "PAYMENTS_DEFAULT_PROVIDER":
        ok = l in ("", "manual")
    else:
        ok = l in OFF
    print("FLAG|" + n + "|set|" + ("PASS" if ok else "FAIL"))'

# flag_all PFX MODE : MODE pre = a FAIL calls stop() only (no rollback). MODE post = a FAIL sets VFAIL=1 (rollback).
flag_all() {
  local pfx="$1" mode="$2" out line n s r a allowed_seen=""
  FLAG_PASS=0; FLAG_TOTAL=0; FLAG_FAILS=""
  echo "flags allowed on (pass either way): ${ALLOWED_ON:-none}"
  out=$(mg shell -c "$FLAGPY" 2>/dev/null </dev/null | grep '^FLAG|')
  if [ -z "$out" ]; then res FAIL "${pfx}flag check printed nothing (settings did not load)"; if [ "$mode" = pre ]; then stop "flag check could not run; nothing was changed"; else VFAIL=1; fi; return 0; fi
  while IFS= read -r line; do
    n=$(printf '%s' "$line" | cut -d'|' -f2); s=$(printf '%s' "$line" | cut -d'|' -f3); r=$(printf '%s' "$line" | cut -d'|' -f4); a=$(printf '%s' "$line" | cut -d'|' -f5)
    FLAG_TOTAL=$((FLAG_TOTAL + 1)); echo "$n: $s"
    if [ "$a" = "allowed" ]; then allowed_seen="$allowed_seen $n"; fi
    if [ "$r" = "PASS" ]; then FLAG_PASS=$((FLAG_PASS + 1)); res PASS "${pfx}$n $s"
    else
      FLAG_FAILS="$FLAG_FAILS $n"; res FAIL "${pfx}$n is set and not off: tell the Lead now"
      if [ "$mode" = pre ]; then stop "flag $n is on in the live env; nothing was changed; tell the Lead"; else VFAIL=1; fi
    fi
  done <<< "$out"
  echo "flags allowed on and checked here:${allowed_seen:- none}"
  FLAG_ALLOWED="${allowed_seen:-none}"
}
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
# seed_cmd NAME : run a management command only if manage.py help lists it. A failure is WARN, never a blocker.
seed_cmd() {
  local c="$1"
  if mg help "$c" >/dev/null 2>&1 </dev/null; then
    if mg "$c" </dev/null; then res PASS "$c ran"; SEEDS_RAN="$SEEDS_RAN $c"; else res WARN "$c failed (not a release blocker, tell the Lead)"; SEEDS_SKIPPED="$SEEDS_SKIPPED $c(failed)"; fi
  else
    echo "SKIP|$c|command not in this release"; res SKIP "$c not present at this tag"; SEEDS_SKIPPED="$SEEDS_SKIPPED $c"
  fi
}
# set_release_sha SHA : replace the GIT_SHA line in the release env file (never duplicate it). Health reads env GIT_SHA first.
set_release_sha() {
  local v="$1" tmp
  tmp=$(mktemp) || return 1
  if sudo test -f "$REL_ENV"; then sudo grep -v '^GIT_SHA=' "$REL_ENV" > "$tmp"; fi
  printf 'GIT_SHA=%s\n' "$v" >> "$tmp"
  sudo install -m 0640 -o root -g "$UGRP" "$tmp" "$REL_ENV" || { rm -f "$tmp"; return 1; }
  rm -f "$tmp"
  if [ "$(sudo grep -c '^GIT_SHA=' "$REL_ENV")" != "1" ]; then return 1; fi
}
# set_flag NAME VALUE : replace the NAME line in the flags file, never duplicate it.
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
# mgf is mg with the flags file loaded first (only flag lines live in that file).
mgf() { ( set -a; if sudo test -f "$FLAGS_ENV"; then . <(sudo cat "$FLAGS_ENV"); fi; set +a; cd "$BE" && DJANGO_SETTINGS_MODULE=config.settings.production "$PY" manage.py "$@" ); }
# flag_is_on NAME : prints True or False from Django settings with the flags file loaded.
flag_is_on() {
  mgf shell -c "from django.conf import settings
import os
if hasattr(settings, '$1'):
    print('FLAGVAL|' + str(bool(getattr(settings, '$1'))))
else:
    v = os.getenv('$1')
    print('FLAGVAL|' + ('UNKNOWN' if v is None else str(v.strip().lower() in ('1', 'true', 'yes', 'on'))))" 2>/dev/null </dev/null | grep '^FLAGVAL|' | cut -d'|' -f2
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
# flag_url NAME : prints "URLPATH EXPECTED_CODE_WHEN_ON" for flags with a known anonymous URL check, else nothing.
flag_url() {
  case "$1" in
    JOURNEY_V2_ENABLED) echo "/api/v1/courses/health-check-no-such-course/journey/outline/ 401 401" ;;
    SIM_ENGINE_V2_ENABLED) echo "/api/v1/simulations/sim/v2/sessions/ 401 404" ;;
    PRACTICE_V2_ENABLED) echo "/api/v1/practice/v2/templates/ 401,200 404" ;;
    PROGRAMS_ENABLED) echo "/api/v1/programs/ 200 404" ;;
    LEADERBOARD_NEARBY_ENABLED) echo "/api/v1/gamification/leaderboard/nearby/ 401 404" ;;
  esac   # EXPERIENCE_ENGINE_ENABLED: settings read only (no URL)
}
# flag_in_code NAME : the flag must be in base.py, or in an app flags.py, or in backend/services/*.py, else it is skipped.
flag_in_code() { grep -qE "^${1}\b" "$BE/config/settings/base.py" 2>/dev/null || grep -rqs -w "$1" --include=flags.py "$BE"/api/*/ 2>/dev/null || grep -qs -w "$1" "$BE"/services/*.py 2>/dev/null; }
# flag_recheck NAME : unit active, health 200 with database connected, flags file listed, setting True, own URL check.
flag_recheck() {
  local n="$1" spec p want c rest
  if ! unit_wait; then res FAIL "$n: $UNIT not active"; return 1; fi
  if ! health_ok; then res FAIL "$n: health is not 200 with database connected"; return 1; fi
  if ! sudo systemctl show $UNIT -p EnvironmentFiles | grep -qF "$FLAGS_ENV"; then res FAIL "$n: $UNIT does not list $FLAGS_ENV"; return 1; fi
  # flags.py-style flags are not settings attributes: flag_is_on then reads the env (flags file lines) like the app does.
  local fv; fv=$(flag_is_on "$n")
  if [ "$fv" = "UNKNOWN" ]; then res SKIP-UNKNOWN "$n: not a settings attribute and not in the env after restart; left as is, not set back to false"; return 2; fi
  if [ "$fv" != "True" ]; then res FAIL "$n: neither settings nor the flags file env read True"; return 1; fi
  spec=$(flag_url "$n")
  if [ -n "$spec" ]; then
    p="${spec%% *}"; rest="${spec#* }"; want="${rest%% *}"; c=$(code "$DOM$p")
    case ",$want," in *",$c,"*) : ;; *) res FAIL "$n: $p gave $c, expected $want"; return 1 ;; esac
    echo "$n: unit active, health 200, database connected, $p = $c"
  else
    echo "$n: unit active, health 200, database connected, setting True (no URL check defined for this flag)"
  fi
  return 0
}
print_restore() {
cat <<EOS
# ---- DB RESTORE: NOT RUN. Data written after $DUMP is lost. Paste only if the Lead agrees. ----
read -r -p "Type RESTORE to restore $DUMP : " W
if [ "\$W" = "RESTORE" ]; then
  sudo systemctl stop $UNIT $UNITS
  ( umask 077; sudo -u postgres pg_dump -Fc "$DBNAME" > "$BK/eusam-before-restore-$STAMP.dump" )
  test -s "$BK/eusam-before-restore-$STAMP.dump" && sudo -u postgres pg_restore --clean --if-exists --no-owner -d "$DBNAME" < "$DUMP"
  sudo systemctl start $UNIT $UNITS
else
  echo "not restored"
fi
EOS
}
rollback() {
  echo "=== ROLLBACK to $OLD_SHA ==="
  git -C "$R" checkout --detach "$OLD_SHA" || echo "WARN: git checkout of the old commit failed"
  if [ "$USED_UV" = yes ] && [ -f "$BE/uv.lock" ] && [ -x "$UV" ]; then
    ( cd "$BE" && UV_PROJECT_ENVIRONMENT=.venv "$UV" sync --frozen ) || echo "WARN: uv sync at the old commit failed"
  elif [ -s "$BK/freeze-$TAG.txt" ]; then
    "$PY" -m pip install -r "$BK/freeze-$TAG.txt" || echo "WARN: pip reinstall from the saved freeze failed"
  fi
  # health must show the old commit again: put the old sha in the release env before the restart (only if stage 6d got that far)
  if [ -n "$UGRP" ] && sudo test -f "$REL_ENV"; then set_release_sha "$OLD_SHA" || echo "WARN: could not reset GIT_SHA in $REL_ENV"; fi
  restart_units
  if [ -n "$WEB" ] && [ -d "$WEB.rollback-$TAG" ]; then sudo rsync -a --delete "$WEB.rollback-$TAG/" "$WEB/"; fi
  if unit_wait; then RB_ST="active"; else RB_ST="not active"; fi
  RB_H=$(code "$DOM/api/v1/health/"); RB_C=$(code "$DOM/api/v1/courses/")
  if [ "$RB_H" = "200" ]; then res PASS "after rollback: health 200"; else res FAIL "after rollback: health $RB_H"; fi
  echo "after rollback: /api/v1/courses/ = $RB_C (500 is the old problem if the migration was not applied)"
  echo "after rollback: $UNIT is $RB_ST"
}

# ---------- stage 0: input check, tag line, cleanup ----------
if ! printf '%s' "$TAG" | grep -Eq '^release-[0-9]{8}-[0-9]+$'; then
  stop "TAG must look like release-20261206-1 (edit the first line of the block)"
fi
if [ "$OK" = 1 ]; then
  echo "=== 0. CLEANUP (safe) ==="
  echo "--- disk before"; df -h /
  sudo apt-get clean || echo "WARN: apt-get clean failed"
  sudo journalctl --vacuum-time=7d || echo "WARN: journalctl vacuum failed"
  if [ "$DOCKER_PRUNE" = "yes" ]; then
    sudo docker builder prune -f || echo "WARN: builder prune failed"
    sudo docker image prune -f || echo "WARN: image prune failed"
  else
    echo "docker prune skipped (DOCKER_PRUNE=no). Volumes are never touched."
  fi
  echo "--- disk after"; df -h /
fi

# ---------- stage 1: diagnosis (read-only) ----------
if [ "$OK" = 1 ]; then
  echo "=== 1. DIAGNOSIS ==="
  echo "host: $(hostname)   utc: $(date -u +%FT%TZ)   tag: $TAG"
  # the user running this block must own the repo, otherwise git refuses (dubious ownership) or files get root owner
  if [ "$(id -un)" = "$(stat -c %U "$R" 2>/dev/null)" ]; then res PASS "running as the repo owner ($(id -un))"
  else stop "run this block as the repo owner, not root. Nothing was changed."; fi
fi
if [ "$OK" = 1 ]; then
  if [ ! -x "$PY" ] || [ ! -d "$R/.git" ]; then stop "python or git repo not found under $R"; else echo "venv python: $("$PY" -V 2>&1)"; fi
fi
if [ "$OK" = 1 ]; then
  MAINPID=$(systemctl show -p MainPID --value $UNIT)
  LISTEN=$(sudo ss -ltnp 'sport = :8002' 2>/dev/null)
  echo "$LISTEN"
  if [ -z "$MAINPID" ] || [ "$MAINPID" = "0" ]; then stop "$UNIT has no main pid (is it running?)"
  elif printf '%s' "$LISTEN" | grep -q "pid=$MAINPID[,)]"; then res PASS "port 8002 is owned by $UNIT (pid $MAINPID)"
  else stop "port 8002 is not owned by $UNIT main pid $MAINPID. Tell the Lead. Nothing was changed."; fi
fi
if [ "$OK" = 1 ]; then
  CUR=$(git -C "$R" rev-parse HEAD 2>/dev/null)
  if [ -z "$CUR" ]; then stop "git cannot read $R"; else echo "current commit: $CUR"; fi
fi
if [ "$OK" = 1 ]; then
  if [ -n "$(git -C "$R" status --porcelain --untracked-files=no)" ]; then stop "the checkout has local changes to tracked files; look at them first"; fi
fi
if [ "$OK" = 1 ]; then
  echo "--- disk"; df -h /
  FREE=$(df --output=avail -BG / | tail -1 | tr -dc 0-9)
  if [ "${FREE:-0}" -lt 5 ]; then stop "only ${FREE:-0} GB free on /, need 5 GB. Delete old dumps in $BK once the Lead agrees. Never remove volumes."; fi
fi
if [ "$OK" = 1 ]; then
  echo "--- unapplied migrations (before)"
  UN0=$(mg showmigrations --plan 2>/dev/null </dev/null | grep -F '[ ]')
  if [ -z "$UN0" ]; then echo "none (or the command printed nothing)"; else printf '%s\n' "$UN0"; fi
fi
if [ "$OK" = 1 ]; then
  echo "--- flags in the live settings (before the dump)"
  flag_all "pre: " pre
  PRE_PASS=$FLAG_PASS; PRE_TOTAL=$FLAG_TOTAL; PRE_FAILS="$FLAG_FAILS"
fi

# ---------- stage 2: host database dump ----------
if [ "$OK" = 1 ]; then
  echo "=== 2. DATABASE DUMP ==="
  DBOUT=$(mg shell -c "$DBPY" 2>&1 </dev/null | grep '^DB|')
  DBNAME=$(printf '%s\n' "$DBOUT" | grep '^DB|NAME|' | cut -d'|' -f3)
  DBHOST=$(printf '%s\n' "$DBOUT" | grep '^DB|HOST|' | cut -d'|' -f3)
  DBENG=$(printf '%s\n' "$DBOUT" | grep '^DB|ENGINE|' | cut -d'|' -f3)
  echo "engine: $DBENG   host: $DBHOST   name: $DBNAME"
  case "$DBENG" in *postgres*) : ;; *) stop "engine is not postgres. Tell the Lead." ;; esac
fi
if [ "$OK" = 1 ]; then
  case "$DBHOST" in local|localhost|127.0.0.1) : ;; *) stop "database host is not local ($DBHOST). Tell the Lead. Nothing was changed." ;; esac
  if [ -z "$DBNAME" ]; then stop "database name not found"; fi
  if [ "$DBNAME" != "eusam_db" ]; then stop "database name is $DBNAME, expected eusam_db. Tell the Lead. Nothing was changed."; fi
fi
if [ "$OK" = 1 ]; then
  mkdir -p "$BK" && chmod 700 "$BK"
  DUMP="$BK/eusam-LIVE-pre-$TAG-$STAMP.dump"
  ( umask 077; sudo -u postgres pg_dump -Fc "$DBNAME" > "$DUMP" )
  if [ ! -s "$DUMP" ]; then stop "dump missing or empty: $DUMP"; fi
fi
if [ "$OK" = 1 ]; then
  sudo -u postgres pg_restore -l < "$DUMP" > /dev/null 2>&1 || stop "dump cannot be read back by pg_restore -l"
fi
if [ "$OK" = 1 ]; then
  res PASS "database dump $(basename "$DUMP") ($(du -h "$DUMP" | cut -f1))"
fi

# ---------- stage 3: rollback points ----------
if [ "$OK" = 1 ]; then
  echo "=== 3. ROLLBACK POINTS ==="
  RBF="$BK/rollback-$TAG.env"
  if [ ! -f "$RBF" ]; then printf 'OLD_SHA=%s\n' "$CUR" > "$RBF"; fi
  . "$RBF"
  if [ -z "$OLD_SHA" ]; then stop "rollback record incomplete: $RBF"; fi
fi
if [ "$OK" = 1 ]; then
  WEB=$(sudo grep -E '^\s*root ' /etc/nginx/sites-enabled/eusam | head -1 | awk '{print $2}' | tr -d ';')
  if [ -z "$WEB" ] || [ ! -d "$WEB" ]; then stop "web root not found from /etc/nginx/sites-enabled/eusam (the owner says it is /var/www/eusam; check the site file name)"; else echo "web root: $WEB"; fi
fi
if [ "$OK" = 1 ]; then
  if [ "$WEB" != "/var/www/eusam" ]; then echo "WARN: web root is $WEB, the owner confirmed /var/www/eusam"; res WARN "web root is $WEB, expected /var/www/eusam"; fi
fi
if [ "$OK" = 1 ]; then
  if [ ! -d "$WEB.rollback-$TAG" ]; then sudo cp -a "$WEB" "$WEB.rollback-$TAG" || stop "web root copy failed"; fi
fi
if [ "$OK" = 1 ]; then
  if [ ! -s "$BK/freeze-$TAG.txt" ]; then
    ( "$PY" -m pip freeze 2>/dev/null || "$UV" pip freeze --python "$PY" 2>/dev/null ) > "$BK/freeze-$TAG.txt"
  fi
  if [ -s "$BK/freeze-$TAG.txt" ]; then res PASS "pip freeze saved ($(wc -l < "$BK/freeze-$TAG.txt") packages)"; else res WARN "pip freeze is empty (rollback will rely on uv.lock at the old commit)"; fi
  echo "rollback commit : $OLD_SHA"
  echo "rollback web    : $WEB.rollback-$TAG"
  echo "rollback freeze : $BK/freeze-$TAG.txt"
fi

# ---------- stage 4: get the tag ----------
if [ "$OK" = 1 ]; then
  echo "=== 4. CHECKOUT $TAG ==="
  git -C "$R" fetch --tags origin || stop "git fetch failed"
fi
if [ "$OK" = 1 ]; then
  NEW_SHA=$(git -C "$R" rev-parse -q --verify "refs/tags/$TAG^{commit}")
  if [ -z "$NEW_SHA" ]; then stop "tag $TAG not found after fetch (Lead must push the tag)"; fi
fi
if [ "$OK" = 1 ]; then
  if ! git -C "$R" merge-base --is-ancestor "$OLD_SHA" "$NEW_SHA"; then echo "WARN: the live commit is not an ancestor of the tag. Ask the Lead if this is expected."; fi
  CODE_MOVED=1
  git -C "$R" checkout --detach "$TAG" || stop "checkout of $TAG failed"
fi
if [ "$OK" = 1 ]; then
  if [ "$(git -C "$R" rev-parse HEAD)" = "$NEW_SHA" ]; then echo "checked out: $NEW_SHA"; else stop "HEAD is not $NEW_SHA after checkout"; fi
fi

# ---------- stage 5: install deps (the running service is not restarted yet) ----------
if [ "$OK" = 1 ]; then
  echo "=== 5. INSTALL DEPS ==="
  if [ -f "$BE/uv.lock" ] && [ -x "$UV" ]; then
    USED_UV=yes; DEPS_PATH=uv
    ( cd "$BE" && UV_PROJECT_ENVIRONMENT=.venv "$UV" sync --frozen ) || stop "uv sync --frozen failed"
  elif [ -f "$BE/requirements.txt" ]; then
    DEPS_PATH=pip
    "$PY" -m pip install -r "$BE/requirements.txt" || stop "pip install failed"
  else
    stop "no uv.lock with $UV, and no requirements.txt (OWNER: how are deps installed?)"
  fi
fi

# ---------- stage 5b: duplicate reference check, then the plan ----------
if [ "$OK" = 1 ]; then
  echo "=== 5b. DUPLICATE payments_order.reference CHECK ==="
  DUPOUT=$(sudo -u postgres psql -d "$DBNAME" -At -c "SELECT count(*) FROM (SELECT reference FROM payments_order WHERE reference <> '' GROUP BY reference HAVING count(*) > 1) d" 2>&1); DUP_RC=$?
  DUPN=""
  if [ "$DUP_RC" = 0 ]; then DUPN="$DUPOUT"
  elif printf '%s' "$DUPOUT" | grep -qi 'does not exist'; then echo "payments_order table does not exist yet: counted as 0"; DUPN=0
  else stop "duplicate reference check could not run (psql said: $DUPOUT)"; fi
fi
if [ "$OK" = 1 ]; then
  case "$DUPN" in
    ""|*[!0-9]*) stop "duplicate reference check gave a non-number answer: $DUPN" ;;
    0) echo "duplicate non-empty references: 0"; res PASS "payments_order duplicate references: 0" ;;
    *) res FAIL "payments_order duplicate references: $DUPN"; stop "$DUPN duplicate non-empty payments_order.reference values. Send this number to the Lead. Nothing was migrated." ;;
  esac
fi
if [ "$OK" = 1 ]; then
  echo "=== 5b. MIGRATE PLAN ==="
  PLANF="$BK/plan-$TAG-$STAMP.txt"
  mg migrate --plan -v 2 </dev/null > "$PLANF" 2>&1 || stop "migrate --plan failed, see $PLANF"
  cat "$PLANF"
fi
if [ "$OK" = 1 ]; then
  PATTERN='remove field|delete model|rename field|rename model|remove index|remove constraint|raw sql'
  if [ "$ALLOW_ALTER" != "yes" ]; then PATTERN="$PATTERN|alter field"; fi
  BAD=$(awk -v ok=" $ALTER_OK " -v pat="$PATTERN" '/^[a-z_]+[.][0-9][0-9][0-9][0-9]_/{m=$1} tolower($0) ~ pat { if (tolower($0) ~ /alter field/ && index(ok, " " m " ") > 0) next; print NR ": " m ": " $0 }' "$PLANF")
  for M in $(grep -oE '^[a-z_]+\.[0-9]{4}_[A-Za-z0-9_]+' "$PLANF" | sort -u); do
    N="${M#*.}"
    F=$(find "$R/backend/api" -path "*/migrations/$N.py" | head -1)
    if [ -n "$F" ] && grep -q 'RunSQL' "$F"; then
      D=$(grep -n -i -E '\bdrop\b' "$F")
      if [ -n "$D" ]; then BAD="$BAD"$'\n'"$N (RunSQL with drop): $D"; fi
    fi
  done
  if [ -n "$BAD" ]; then
    echo "MATCHED LINES:"; printf '%s\n' "$BAD"
    stop "the plan has a delete, remove, rename, alter or RunSQL-with-drop step. Send these lines to the Lead. Nothing was migrated."
  else
    res PASS "migrate plan is additive"
    MIGS=$(grep -oE '^[a-z_]+\.[0-9]{4}_[A-Za-z0-9_]+' "$PLANF" | sort -u)
    MIG_N=$(printf '%s\n' "$MIGS" | grep -c .)
    echo "--- planned migrations ($MIG_N)"; printf '%s\n' "$MIGS"
    REL_N=$MIG_N
    echo "release migrations (new in this tag): $REL_N"
    res PASS "planned migrations: $MIG_N total"
  fi
fi

# ---------- stage 6: migrate ----------
if [ "$OK" = 1 ]; then
  echo "=== 6. MIGRATE ==="
  mg migrate --noinput </dev/null || stop "migrate failed (each migration is one transaction). The dump is $DUMP"
fi
if [ "$OK" = 1 ]; then
  LEFT=$(mg showmigrations --plan 2>/dev/null </dev/null | grep -cF '[ ]')
  if [ "$LEFT" = "0" ]; then res PASS "no unapplied migrations"; else res FAIL "$LEFT unapplied migrations remain"; VFAIL=1; fi
fi

# ---------- stage 6b: seed commands, only if they exist at this tag ----------
if [ "$OK" = 1 ]; then
  echo "=== 6b. SEED COMMANDS ==="
  seed_cmd seed_approval_policies
  seed_cmd seed_access_roles
  seed_cmd seed_xp_rules
  seed_cmd seed_sim_v2_presentation
  seed_cmd seed_sim_v2_advisors
  seed_cmd seed_practice_pilot
  seed_cmd seed_entitlement_registry
fi

# ---------- stage 6c: age-gate cutoff (after migrate, BEFORE the restart) ----------
# Rollback note: the drop-in and env file stay in place and are harmless on old code, which ignores AGE_GATE_EFFECTIVE_AT.
# A rerun keeps the first cutoff. Moving it later would let users who signed up in between skip the age check.
if [ "$OK" = 1 ]; then
  echo "=== 6c. AGE GATE ENV ==="
  UGRP=$(systemctl show -p Group --value $UNIT 2>/dev/null)
  if [ -z "$UGRP" ]; then UUSR=$(systemctl show -p User --value $UNIT 2>/dev/null); if [ -n "$UUSR" ]; then UGRP=$(id -gn "$UUSR" 2>/dev/null); fi; fi
  if [ -z "$UGRP" ]; then stop "cannot find the group of $UNIT for $AGE_ENV (OWNER: which group runs the unit?)"; fi
fi
if [ "$OK" = 1 ]; then
  OLDLINE=$(sudo grep -m1 -E '^AGE_GATE_EFFECTIVE_AT=' "$AGE_ENV" 2>/dev/null)
  if [ -n "$OLDLINE" ] && [ "$AGE_GATE_RESET" != "yes" ]; then
    echo "kept: $OLDLINE"
    AGE_AT="${OLDLINE#AGE_GATE_EFFECTIVE_AT=}"
    # a kept value must be ISO UTC with Z and not in the future, else STOP before the restart
    if ! printf '%s' "$AGE_AT" | grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$'; then
      stop "kept AGE_GATE_EFFECTIVE_AT is not ISO UTC with Z ($AGE_AT). Not restarting. Tell the Lead."
    else
      AGE_EP=$(date -u -d "$AGE_AT" +%s 2>/dev/null); NOW_EP=$(date -u +%s)
      if [ -z "$AGE_EP" ]; then stop "kept AGE_GATE_EFFECTIVE_AT does not parse as a date ($AGE_AT). Not restarting. Tell the Lead."
      elif [ "$AGE_EP" -gt "$NOW_EP" ]; then stop "kept AGE_GATE_EFFECTIVE_AT ($AGE_AT) is later than now. Not restarting. Tell the Lead."; fi
    fi
  else
    AGE_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    sudo mkdir -p /etc/eusam || stop "cannot create /etc/eusam"
    printf 'AGE_GATE_EFFECTIVE_AT=%s\n' "$AGE_AT" | sudo tee "$AGE_ENV" > /dev/null || stop "cannot write $AGE_ENV"
  fi
fi
if [ "$OK" = 1 ]; then
  sudo chown root:"$UGRP" "$AGE_ENV" && sudo chmod 640 "$AGE_ENV" || stop "cannot set owner or mode on $AGE_ENV"
  sudo mkdir -p "$AGE_DROPIN_DIR" || stop "cannot create $AGE_DROPIN_DIR"
  printf '[Service]\nEnvironmentFile=%s\n' "$AGE_ENV" | sudo tee "$AGE_DROPIN_DIR/age-gate.conf" > /dev/null || stop "cannot write the age-gate drop-in"
  sudo systemctl daemon-reload || stop "daemon-reload failed"
fi
if [ "$OK" = 1 ]; then
  # prove the unit sees the file. Only the file list is read: never -p Environment, which could show other values.
  if sudo systemctl show $UNIT -p EnvironmentFiles | grep -qF "$AGE_ENV"; then res PASS "$UNIT lists $AGE_ENV in EnvironmentFiles"
  else stop "$UNIT does not list $AGE_ENV in EnvironmentFiles. Not restarting. Tell the Lead."; fi
fi
if [ "$OK" = 1 ]; then
  echo "final line: $(sudo grep -E '^AGE_GATE_EFFECTIVE_AT=' "$AGE_ENV")"
  if [ "$(sudo grep -c -E '^AGE_GATE_EFFECTIVE_AT=' "$AGE_ENV")" = "1" ]; then res PASS "age gate env written: AGE_GATE_EFFECTIVE_AT=$AGE_AT (restart below picks it up)"; else stop "$AGE_ENV does not hold exactly one AGE_GATE_EFFECTIVE_AT line"; fi
fi

# ---------- stage 6d: deployed commit for health (BEFORE the restart) ----------
# views.py reads env GIT_SHA once at process start, so the file must be in place before the restart.
if [ "$OK" = 1 ]; then
  echo "=== 6d. RELEASE ENV (GIT_SHA for health) ==="
  sudo mkdir -p /etc/eusam "$AGE_DROPIN_DIR" || stop "cannot create /etc/eusam or $AGE_DROPIN_DIR"
fi
if [ "$OK" = 1 ]; then
  set_release_sha "$NEW_SHA" || stop "cannot write exactly one GIT_SHA line in $REL_ENV"
fi
if [ "$OK" = 1 ]; then
  printf '[Service]\nEnvironmentFile=%s\n' "$REL_ENV" | sudo tee "$AGE_DROPIN_DIR/release.conf" > /dev/null || stop "cannot write the release drop-in"
  sudo systemctl daemon-reload || stop "daemon-reload failed"
fi
if [ "$OK" = 1 ]; then
  if sudo systemctl show $UNIT -p EnvironmentFiles | grep -qF "$REL_ENV"; then res PASS "$UNIT lists $REL_ENV in EnvironmentFiles"
  else stop "$UNIT does not list $REL_ENV in EnvironmentFiles. Not restarting. Tell the Lead."; fi
fi
if [ "$OK" = 1 ]; then
  echo "final line: $(sudo grep -E '^GIT_SHA=' "$REL_ENV")"
  res PASS "release env written: GIT_SHA=$NEW_SHA (restart below picks it up)"
fi

# ---------- stage 7: collectstatic, frontend, restart ----------
if [ "$OK" = 1 ]; then
  echo "=== 7. COLLECTSTATIC, FRONTEND BUILD, RESTART ==="
  mg collectstatic --noinput </dev/null > /dev/null 2>&1 || stop "collectstatic failed"
fi
if [ "$OK" = 1 ]; then
  if ! command -v npm > /dev/null 2>&1; then stop "npm not found on this host (OWNER: where is the frontend built?)"; fi
fi
if [ "$OK" = 1 ]; then
  npm --prefix "$FE" ci && npm --prefix "$FE" run build || stop "frontend build failed (old files stay live)"
fi
if [ "$OK" = 1 ]; then
  if [ ! -f "$FE/dist/index.html" ]; then stop "frontend/dist/index.html missing after build"; fi
fi
if [ "$OK" = 1 ]; then
  sudo rsync -a --delete "$FE/dist/" "$WEB/" || stop "frontend publish failed"
fi
if [ "$OK" = 1 ]; then
  # the owner says there is no worker unit: this finds none and skips
  UNITS=$(systemctl list-units --type=service --all --plain --no-legend 2>/dev/null | awk '{print $1}' | grep -E 'eusam.*(worker|rq|celery)' | grep -v "^$UNIT$")
  echo "extra units to restart: ${UNITS:-none}"
  restart_units
  if unit_wait; then res PASS "$UNIT active"; else res FAIL "$UNIT not active"; VFAIL=1; fi
  for u in $UNITS; do
    if [ "$(systemctl is-active "$u")" = "active" ]; then res PASS "$u active"; else res FAIL "$u not active"; VFAIL=1; fi
  done
fi

# ---------- stage 8: flags, after the deploy ----------
if [ "$OK" = 1 ]; then
  echo "=== 8. FLAGS (after the deploy) ==="
  # SKILL_TREE_ENABLED may be on by owner decision, but only when its code is in this tag. It stays out of FLAGS_ON.
  if flag_in_code SKILL_TREE_ENABLED && ! printf '%s' " $ALLOWED_ON " | grep -q ' SKILL_TREE_ENABLED '; then ALLOWED_ON="$ALLOWED_ON SKILL_TREE_ENABLED"; export ALLOWED_ON; fi
  flag_all "" post
fi

# ---------- stage 9: (the seed commands moved to stage 6b) ----------

# ---------- stage 10: verify ----------
if [ "$OK" = 1 ]; then
  echo "=== 10. VERIFY ==="
  for i in 1 2 3 4 5 6; do
    HC1=$(code "$DOM/api/v1/health/"); CC1=$(code "$DOM/api/v1/courses/")
    if [ "$HC1" = "200" ] && [ "$CC1" = "200" ]; then break; fi
    sleep 5
  done
  if [ "$HC1" = "200" ]; then res PASS "health 200"; else res FAIL "health $HC1"; VFAIL=1; fi
  if [ "$CC1" = "200" ]; then res PASS "/api/v1/courses/ 200 (the 500 is fixed)"; else res FAIL "/api/v1/courses/ $CC1"; VFAIL=1; fi
  for P in /api/v1/bundles/ /api/v1/categories/ / /login "/?lang=ar"; do
    C=$(code "$DOM$P")
    if [ "$C" = "200" ]; then res PASS "$P 200"; else res FAIL "$P $C"; VFAIL=1; fi
  done
  # admin_ai route, no login: 401 or 403 passes. Any 5xx (or no answer) is FAIL. Other codes are WARN (the Lead confirms the path).
  C=$(code "$DOM$ADMIN_P")
  case "$C" in
    401|403|302) res PASS "$ADMIN_P $C (needs login, no 5xx)" ;;
    *) if is5xx "$C"; then res FAIL "$ADMIN_P $C (5xx; expected 401 or 403)"; VFAIL=1; else res WARN "$ADMIN_P $C (expected 401 or 403; Lead confirms the path)"; fi ;;
  esac
  # practice: 200, 401 or 403 passes. Any 5xx (or no answer) is FAIL.
  C=$(code "$DOM$PRACTICE_P")
  case "$C" in
    200|401|403) res PASS "$PRACTICE_P $C (no 5xx)" ;;
    *) if is5xx "$C"; then res FAIL "$PRACTICE_P $C (5xx; expected 200, 401 or 403)"; VFAIL=1; else res WARN "$PRACTICE_P $C (expected 200, 401 or 403)"; fi ;;
  esac
  # age gate: a register call without age_confirmed must be refused with 400 (no account is created on a 400)
  RTS=$(date +%s)
  RREG=$(curl -s --max-time 15 -w '\n%{http_code}' -X POST -H 'Content-Type: application/json' -d "{\"email\":\"deploy-check-$RTS@example.com\",\"username\":\"deploy-check-$RTS@example.com\",\"password\":\"x\"}" "$DOM/api/v1/auth/register/")
  RCODE="${RREG##*$'\n'}"; RBODY="${RREG%$'\n'*}"
  if [ "$RCODE" = "400" ]; then res PASS "register without age_confirmed: 400"; else res FAIL "register without age_confirmed gave $RCODE (expected 400)"; VFAIL=1; fi
  if printf '%s' "$RBODY" | grep -q 'age_confirmed'; then echo "register body: $(printf '%s' "$RBODY" | cut -c1-200)"; else res WARN "register 400 body does not mention age_confirmed (the 400 may come from another check)"; fi
  HB=$(curl -s --max-time 15 "$DOM/api/v1/health/")
  # cache or redis status from the health JSON (key cache, redis, or checks.cache). Informational only: never a FAIL (PR 139 falls back when Redis is down).
  CACHE_ST=$(printf '%s' "$HB" | grep -oE '"(cache|redis)": *("[^"]*"|[A-Za-z0-9_.]+|\{[^}]*\})' | head -1 | sed -E 's/^"[a-z]+": *//' | tr -d '"\n' | cut -c1-80)
  if [ -z "$CACHE_ST" ]; then CACHE_ST="unknown"; fi
  echo "cache status from health: $CACHE_ST (informational)"
  HCOM=$(printf '%s' "$HB" | grep -oE '"commit": *"[^"]*"' | head -1 | sed -E 's/.*: *"([^"]*)"/\1/')
  # health must show the real commit: a missing or different commit is a FAIL, so the rollback runs
  if [ -z "$HCOM" ]; then res FAIL "health does not report a commit"; VFAIL=1
  else case "$NEW_SHA" in "$HCOM"*) res PASS "health commit matches $NEW_SHA" ;; *) res FAIL "health commit is $HCOM, expected the tag sha $NEW_SHA"; VFAIL=1 ;; esac; fi
  GIT_NOW=$(git -C "$R" rev-parse HEAD 2>/dev/null)
  if [ -n "$GIT_NOW" ] && [ "$GIT_NOW" = "$NEW_SHA" ]; then GIT_CMP=PASS; res PASS "git HEAD $GIT_NOW equals the tag sha"
  else GIT_CMP=FAIL; res FAIL "git HEAD (${GIT_NOW:-none}) differs from the tag sha $NEW_SHA"; VFAIL=1; fi
  VP="$R/scripts/verify_production.sh"
  if [ -f "$VP" ] && command -v jq > /dev/null 2>&1 && command -v openssl > /dev/null 2>&1; then
    VOUT=$(bash "$VP" "$DOM" 2>&1); VRC=$?; printf '%s\n' "$VOUT"; VFN=$(printf '%s\n' "$VOUT" | grep -c '❌'); VFL=$(printf '%s\n' "$VOUT" | grep '❌' | head -20)
    if [ "$VRC" = 0 ]; then res PASS "verify_production.sh"
    else
      # The /admin/* direct-load and /django-admin/ 302 checks pass only after the nginx block. Old nginx = no django-admin location.
      NGX_OLD=no; if ! sudo nginx -T 2>/dev/null | grep -q 'django-admin'; then NGX_OLD=yes; fi
      VADM=$(printf '%s\n' "$VFL" | grep -ciE 'admin')
      VOTH=$((VFN - VADM))
      if [ "$NGX_OLD" = yes ] && [ "$VOTH" -le 0 ]; then
        res WARN "verify_production.sh: only the /admin/ and /django-admin/ checks failed and nginx still proxies /admin/ to Django: run the nginx block, then verify again. (/django-admin/ must answer 302 to login.)"
      else
        res FAIL "verify_production.sh had $VFN failure(s) ($VOTH not about admin; nginx old=$NGX_OLD). /django-admin/ must answer 302 to login. Read its lines above."; VFAIL=1
      fi
    fi
  else
    res WARN "verify_production.sh skipped (script, jq or openssl missing). The curl checks above ran."
  fi
fi

# ---------- stage 10b: rollback (code, deps, web root). The DB is NOT touched. ----------
if [ "$CODE_MOVED" = 1 ] && { [ "$VFAIL" = 1 ] || [ "$OK" = 0 ]; }; then
  echo "=== 10b. FAILURE: rolling back code, deps, units and web root ==="
  # The age-gate drop-in and $AGE_ENV are left in place on purpose: the -4 code ignores AGE_GATE_EFFECTIVE_AT, so they are harmless.
  rollback
  print_restore
fi

# ---------- stage 11: flags ON, only when the result is PASS (method of flags_on_v1.sh) ----------
# One flag at a time: replace its line in $FLAGS_ENV, restart, re-check health and the flag's own URL.
# A failed flag is set back to false, restarted, printed as FLAG_FAIL|name, and the next flag goes on.
# Nothing from the env files is printed except the flag line.
if [ "$OK" = 1 ] && [ "$VFAIL" = 0 ]; then
  echo "=== 11. FLAGS ON: $FLAGS_ON ==="
  sudo mkdir -p /etc/eusam "$AGE_DROPIN_DIR" || echo "WARN: cannot create /etc/eusam or $AGE_DROPIN_DIR"
  if ! sudo test -f "$FLAGS_ENV"; then sudo install -m 0640 -o root -g "$UGRP" /dev/null "$FLAGS_ENV" || echo "WARN: cannot create $FLAGS_ENV"; fi
  sudo chown root:"$UGRP" "$FLAGS_ENV" && sudo chmod 640 "$FLAGS_ENV" || echo "WARN: cannot set owner or mode on $FLAGS_ENV"
  printf '[Service]\nEnvironmentFile=%s\n' "$FLAGS_ENV" | sudo tee "$AGE_DROPIN_DIR/flags.conf" > /dev/null || echo "WARN: cannot write the flags drop-in"
  sudo systemctl daemon-reload || echo "WARN: daemon-reload failed"
  for FN in $FLAGS_ON; do
    echo "--- $FN ON"
    if ! flag_in_code "$FN"; then
      echo "SKIP|$FN|code not in this release"; res SKIP "$FN code not in this release"; continue
    fi
    if [ "$(flag_is_on "$FN")" = "True" ]; then
      FLAGS_ON_DONE="$FLAGS_ON_DONE $FN"; res SKIP "$FN already on, nothing changed"; continue
    fi
    if set_flag "$FN" true; then
      echo "flag line now: $FN=true"
      restart_units
      flag_recheck "$FN"; FRC=$?
      if [ "$FRC" = 0 ]; then FLAGS_ON_DONE="$FLAGS_ON_DONE $FN"; res PASS "$FN ON"; continue; fi
      if [ "$FRC" = 2 ]; then echo "SKIP-UNKNOWN|$FN"; continue; fi
    else
      res FAIL "$FN: could not write $FLAGS_ENV"
    fi
    echo "FLAG_FAIL|$FN"
    set_flag "$FN" false && restart_units
    FLAGS_FAILED="$FLAGS_FAILED $FN"
    if unit_wait && health_ok; then res FAIL "$FN set back to false, health is 200 again"; else res FAIL "$FN set back to false but health is NOT ok: tell the Lead now"; fi
  done
fi

# ---------- stage 12: summary ----------
echo
echo "================= SUMMARY (paste back the lines that start with SUMMARY|) ================="
echo "SUMMARY|tag=$TAG"
echo "SUMMARY|deployed_commit=$(git -C "$R" rev-parse HEAD 2>/dev/null)  expected=${NEW_SHA:-none}  previous=${OLD_SHA:-none}"
echo "SUMMARY|deployed_commit_git=${GIT_NOW:-none} tag_sha=${NEW_SHA:-none} compare=$GIT_CMP"
if [ -n "$DUMP" ] && [ -s "$DUMP" ]; then echo "SUMMARY|dump=$(basename "$DUMP") size=$(du -h "$DUMP" | cut -f1)"; else echo "SUMMARY|dump=none"; fi
echo "SUMMARY|deps_path=$DEPS_PATH"
echo "SUMMARY|cache=$CACHE_ST"
echo "SUMMARY|age_gate_effective_at=${AGE_AT:-none}"
echo "SUMMARY|verify_failures=${VFN:-n/a}"
if [ -n "$VFL" ]; then printf '%s\n' "$VFL" | sed 's/^/SUMMARY|verify_fail|/'; fi
echo "SUMMARY|migrations_applied=$MIG_N"
echo "SUMMARY|migrations_release=$REL_N"
echo "SUMMARY|seeds=${SEEDS_RAN# }|skipped=${SEEDS_SKIPPED# }"
echo "SUMMARY|flags_allowed_on_list=$ALLOWED_ON"
echo "SUMMARY|flags_allowed_on_seen=${FLAG_ALLOWED:-none}"
echo "SUMMARY|flags_on=${FLAGS_ON_DONE# }"
echo "SUMMARY|flags_failed=${FLAGS_FAILED# }"
echo "SUMMARY|flags_pre=$PRE_PASS/$PRE_TOTAL fail_names=${PRE_FAILS:-none}"
echo "SUMMARY|flags=$FLAG_PASS/$FLAG_TOTAL fail_names=${FLAG_FAILS:-none}"
for L in "${RES[@]}"; do echo "SUMMARY|$L"; done
if [ -n "$RB_ST" ]; then echo "SUMMARY|rollback_unit=$RB_ST"; fi
if [ "$OK" = 1 ] && [ "$VFAIL" = 0 ]; then echo "SUMMARY|RESULT=PASS"; else echo "SUMMARY|RESULT=FAIL (rolled back: $([ "$CODE_MOVED" = 1 ] && echo yes || echo no-nothing-had-changed))"; fi
