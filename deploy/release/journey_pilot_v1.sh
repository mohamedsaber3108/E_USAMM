# journey_pilot_v1.sh (P01 T12). Owner-run block. Fetch-only: no code is changed, only pilot course rows.
# Run AFTER JOURNEY_V2_ENABLED is on (flags_on_v1.sh). Paste the whole block. It never uses exit.
# EDIT THIS ONE LINE (space-separated slugs). The two below are a suggestion.
PILOT_SLUGS="${PILOT_SLUGS:-content-marketing-strategy javascript-essentials python-for-data-analysis}"
# ==================================================================

export PATH="/home/ubuntu/.local/bin:$PATH"
R=/home/ubuntu/.openclaw/workspace-architect/E-USAM
BE="$R/backend"
PY="$BE/.venv/bin/python"
UNIT=eusam-backend.service
BK="$HOME/eusam-backups"
DOM=https://edu.usamif.com
STAMP=$(date +%Y%m%d-%H%M%S)

OK=1; RES=(); DUMP=""; DBNAME=""; DBHOST=""; DBENG=""; APPLIED=""; ROUTE=""
res()  { RES+=("$1|$2"); echo "[$1] $2"; }
stop() { echo "STOP: $*"; OK=0; }
code() { curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$1"; }
# The unit gets its flags from EnvironmentFile lines; this shell does not. Load the same files so
# manage.py sees what the site sees. Only lines like NAME=true, NAME=false or NAME=123 are used.
# Values of other shapes are skipped. Nothing is printed.
for EF in /etc/eusam/flags.env /etc/eusam/age-gate.env /etc/eusam/release.env; do
  while IFS= read -r EL; do export "$EL"; done < <(sudo cat "$EF" 2>/dev/null </dev/null | grep -E '^[A-Z0-9_]+=(true|false|[0-9]+)$')
done
mg()   { ( cd "$BE" && DJANGO_SETTINGS_MODULE=config.settings.production "$PY" manage.py "$@" ); }

DBPY='from django.conf import settings
d = settings.DATABASES["default"]
print("DB|ENGINE|" + str(d.get("ENGINE")))
print("DB|HOST|" + (str(d.get("HOST") or "") or "local"))
print("DB|NAME|" + str(d.get("NAME")))'

# Prints only on or off. Never a value of any other setting.
FLAGPY='from django.conf import settings
print("JFLAG|" + ("on" if getattr(settings, "JOURNEY_V2_ENABLED", False) else "off"))'

# CHECKPY reads one slug from the env var JP_SLUG and prints version, modules, lessons, cards placed.
CHECKPY='import os
from api.courses.models import Card, Course, CourseModule, Lesson
c = Course.objects.filter(slug=os.environ["JP_SLUG"]).first()
if c is None:
    print("JCHK|missing")
else:
    print("JCHK|v=%s|modules=%s|lessons=%s|cards_total=%s|cards_in_lessons=%s" % (
        c.structure_version,
        CourseModule.objects.filter(course=c).count(),
        Lesson.objects.filter(module__course=c).count(),
        Card.objects.filter(course=c).count(),
        Card.objects.filter(course=c, lesson__isnull=False).count()))'

echo "=== 0. INPUT ==="
echo "pilot slugs: $PILOT_SLUGS"
if [ -z "$PILOT_SLUGS" ]; then stop "PILOT_SLUGS is empty. Nothing was changed."; fi
for S in $PILOT_SLUGS; do
  if ! printf '%s' "$S" | grep -Eq '^[a-z0-9-]+$'; then stop "bad slug: $S. Nothing was changed."; fi
done

if [ "$OK" = 1 ]; then
  echo "=== 1. CHECKS ==="
  echo "host: $(hostname)   utc: $(date -u +%FT%TZ)"
  if [ "$(id -un)" = "$(stat -c %U "$R" 2>/dev/null)" ]; then res PASS "running as the repo owner ($(id -un))"
  else stop "run this block as the repo owner, not root. Nothing was changed."; fi
fi
if [ "$OK" = 1 ]; then
  if [ ! -x "$PY" ] || [ ! -d "$R/.git" ]; then stop "python or git repo not found under $R"; else echo "venv python: $("$PY" -V 2>&1)"; fi
fi
if [ "$OK" = 1 ]; then
  echo "checkout: $(git -C "$R" rev-parse HEAD 2>/dev/null)"
  if ! mg help 2>/dev/null </dev/null | grep -q pilot_journey; then stop "pilot_journey is not in this checkout. Deploy a release that has it first. Nothing was changed."; fi
fi
if [ "$OK" = 1 ]; then
  FL=$(mg shell -c "$FLAGPY" 2>/dev/null </dev/null | grep '^JFLAG|' | cut -d'|' -f2)
  echo "JOURNEY_V2_ENABLED in the live settings: ${FL:-unknown}"
  if [ "$FL" = "on" ]; then res PASS "JOURNEY_V2_ENABLED is on"
  else stop "JOURNEY_V2_ENABLED is not on (${FL:-unknown}). Run flags_on_v1.sh first. Nothing was changed."; fi
fi

if [ "$OK" = 1 ]; then
  echo "=== 2. DATABASE DUMP ==="
  DBOUT=$(mg shell -c "$DBPY" 2>&1 </dev/null | grep '^DB|')
  DBNAME=$(printf '%s\n' "$DBOUT" | grep '^DB|NAME|' | cut -d'|' -f3)
  DBHOST=$(printf '%s\n' "$DBOUT" | grep '^DB|HOST|' | cut -d'|' -f3)
  DBENG=$(printf '%s\n' "$DBOUT" | grep '^DB|ENGINE|' | cut -d'|' -f3)
  echo "engine: $DBENG   host: $DBHOST   name: $DBNAME"
  case "$DBENG" in *postgres*) : ;; *) stop "engine is not postgres. Nothing was changed." ;; esac
fi
if [ "$OK" = 1 ]; then
  case "$DBHOST" in local|localhost|127.0.0.1) : ;; *) stop "database host is not local ($DBHOST). Nothing was changed." ;; esac
  if [ "$DBNAME" != "eusam_db" ]; then stop "database name is $DBNAME, expected eusam_db. Nothing was changed."; fi
fi
if [ "$OK" = 1 ]; then
  mkdir -p "$BK" && chmod 700 "$BK"
  DUMP="$BK/eusam-pre-journey-pilot-$STAMP.dump"
  ( umask 077; sudo -u postgres pg_dump -Fc "$DBNAME" > "$DUMP" )
  if [ ! -s "$DUMP" ]; then stop "dump missing or empty: $DUMP"; fi
fi
if [ "$OK" = 1 ]; then
  sudo -u postgres pg_restore -l < "$DUMP" > /dev/null 2>&1 || stop "dump cannot be read back by pg_restore -l"
fi
if [ "$OK" = 1 ]; then res PASS "database dump $(basename "$DUMP") ($(du -h "$DUMP" | cut -f1))"; fi

# ---------- dry run for every slug, nothing is written ----------
if [ "$OK" = 1 ]; then
  echo "=== 3. DRY RUN ==="
  DR=$(mg pilot_journey --slugs $PILOT_SLUGS 2>&1 </dev/null); DRC=$?
  printf '%s\n' "$DR"
  if [ "$DRC" != 0 ]; then stop "dry run failed. Nothing was changed."
  elif printf '%s' "$DR" | grep -Eq "MISSING|ERROR"; then stop "a slug is missing or failed. Fix PILOT_SLUGS. Nothing was changed."
  elif printf '%s' "$DR" | grep -Eq "^SUMMARY\|[a-z0-9-]+\|unchanged"; then stop "a course has no card to place. Nothing was changed."
  else res PASS "dry run ok for: $PILOT_SLUGS"; fi
fi

# ---------- apply, one slug at a time ----------
if [ "$OK" = 1 ]; then
  echo "=== 4. APPLY ==="
  # one transaction per course; safe to run twice (a converted course is reported as "already")
  if mg pilot_journey --slugs $PILOT_SLUGS --apply --by "owner-pilot-$STAMP" </dev/null; then APPLIED="$PILOT_SLUGS"; res PASS "applied: $PILOT_SLUGS"
  else stop "apply failed. Each course is its own transaction, so no course is half done. Re-run the block to retry."; fi
fi
if [ -n "$APPLIED" ]; then
  echo "=== 5. CHECK THE ROWS ==="
  for S in $APPLIED; do
    JP_SLUG="$S" mg shell -c "$CHECKPY" 2>/dev/null </dev/null | grep '^JCHK|' | sed "s/^/$S: /"
  done
fi

# ---------- route check, anonymous ----------
# The journey views need login, so an anonymous call gives 401 on a live route whether the flag is on or off.
# A 404 means the route is not in this build. The flag was already proved on in step 1.
if [ "$OK" = 1 ]; then
  echo "=== 6. ROUTE CHECK (anonymous) ==="
  for S in $PILOT_SLUGS; do
    ROUTE=$(code "$DOM/api/v1/courses/$S/journey/outline/")
    case "$ROUTE" in
      401) res PASS "$S journey/outline/ 401 for anonymous (route live, needs login)" ;;
      404) res WARN "$S journey/outline/ 404: route not in this build. Tell the Lead." ;;
      *)   res WARN "$S journey/outline/ $ROUTE (expected 401). Tell the Lead." ;;
    esac
  done
  echo "=== 7. PAGE CHECK (anonymous, what curl can see) ==="
  # /learn/<slug> is a single-page app route: curl sees the app shell (200), not the cards. Open the URLs below in a browser.
  for S in $PILOT_SLUGS; do
    P=$(code "$DOM/learn/$S")
    if [ "$P" = 200 ]; then res PASS "$DOM/learn/$S answers 200 (app shell)"; else res WARN "$DOM/learn/$S answered $P"; fi
  done
  echo "OPEN AFTER (signed in, enrolled):"
  for S in $PILOT_SLUGS; do echo "  $DOM/learn/$S"; done
  echo "Scenes: a card plays its scene only if EXPERIENCE_ENGINE_ENABLED is on AND the card has a PUBLISHED scene. See the published_scenes numbers in the SUMMARY lines."
fi

echo
echo "================= SUMMARY (paste back the lines that start with SUMMARY|) ================="
echo "SUMMARY|pilot_slugs=$PILOT_SLUGS"
echo "SUMMARY|applied=${APPLIED:-none}"
if [ -n "$DUMP" ] && [ -s "$DUMP" ]; then echo "SUMMARY|dump=$(basename "$DUMP") size=$(du -h "$DUMP" | cut -f1)"; else echo "SUMMARY|dump=none"; fi
for L in "${RES[@]}"; do echo "SUMMARY|$L"; done
if [ "$OK" = 1 ]; then echo "SUMMARY|RESULT=PASS"; else echo "SUMMARY|RESULT=STOPPED (nothing applied after the stop; applied before it:${APPLIED:- none})"; fi

echo
echo "# ---- UNDO (NOT RUN). One line per slug. It sets structure_version back to 1 and un-places the cards. Card text, progress and enrollments are never touched. ----"
for S in $PILOT_SLUGS; do
  echo "( cd $BE && DJANGO_SETTINGS_MODULE=config.settings.production $PY manage.py journeyize_courses --revert --course $S )"
done
echo "# Re-running the undo is safe: it stops with 'no applied log to revert'. Re-running apply after an undo reuses the empty lessons."
echo "# Full undo (database): restore $DUMP only if the Lead agrees. Data written after the dump is lost."
