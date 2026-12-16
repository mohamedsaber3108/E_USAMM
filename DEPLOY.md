# DEPLOY.md: owner deploy guide (handover, updated 2026-12-16 07:15 UTC; PR states from chat-3/accept_eval, 2026-12-16 morning)

The owner deploys alone. No one else deploys. Nothing here runs by itself. No merge and no deploy happened tonight.

## Live state (what is checked and what is not)

| Fact | Value | How it was checked |
|---|---|---|
| Live on the host now | r15, `29d17ac2c65eafb8ba0e32036ce7a1a69f76dd3d` | Supervisor statement. NOT re-checked: no server or network access in this task |
| r16 | tag `release-20261215-16`, sha `925afb88c28ab41ac553c7f2c9e8c28626c36b6c`, already on `origin/main` (PR 431), NOT live | `git rev-parse origin/main` in `/home/ec2-user/projects/E_USAMM` printed this sha. The local `origin/main` ref was not fetched, so GitHub may be ahead |
| Next step | Retry the r16 paste (section 1, resume path R, R2) | The earlier run rolled back code only; the 19 r16 migrations are already in the database |
| Sheet files unchanged since | r16 files dated 03:05 to 03:22, rg1b files 06:48 | `ls -l` of the sheet folder. The `bash` blocks of parts 01 to 06, R, R2, 09 to 20 below were compared by reading with `DEPLOY-release-16-parts/part-NN.md` (no script run is recorded). Rollback A is not in the sheet `DEPLOY-release-16.md`: it comes from `DEPLOY-release-16-flags-and-urls.md`, section B1. Parts 07 and 08 are not used and not copied |

## Connect

```bash
ssh ubuntu@ip-172-31-34-239
```

Use the key you normally use for this host. One SSH session per release. Do not close it between parts of one release.

Host: `ubuntu@ip-172-31-34-239`. Repo on the host: `/home/ubuntu/.openclaw/workspace-architect/E-USAM`. Backups: `/home/ubuntu/eusam-backups`. Web root: `/var/www/eusam`. Service: `eusam-backend`. Database: `eusam_db`. Health: `https://edu.usamif.com/api/v1/health/`.

## Order (one release at a time)

| # | Release | State | Open PR or branch (merge order) | What to do |
|---|---|---|---|---|
| 1 | r16 (`release-20261215-16`, `925afb88`) | READY. Sheet r16 fix-3. Section 1 | PR 431, merged | Paste now (parts 01 to 06, R, R2, 09 to 16) |
| 2 | RG1 part 1 (sheet rg1 fix-2) | **PENDING** (tag and sha not made) | PR 432, branch `eusam/release-rg1-batch`, head `2966be85`. Open, mergeable, checks GREEN (GREEN 3/3, chat-3/accept_eval; not re-read from GitHub). Not merged. Merge first | **Do not paste until the sha is filled** |
| 3 | RG0 (sheet rg0 fix-1) | **PENDING** | Branches `eusam/feat-wt01-sitemap` (`32ff4667`) and `eusam/fix-wt03-dark-404` (`3e10db3b`). Both are on GitHub (pushed by chat-3, live result, same heads). No PR is open for them (not in chat-3's map 432 to 447), so no CI result. Needs a PR, then merge after PR 432 | **Do not paste** |
| 4 | RG1 part 2 (sheet rg1b fix-1) | **PENDING** (sheet written and approved; four tag and sha lines are PENDING) | PR 434, branch `eusam/release-rg1b-batch`, head `ffa81cc8`. Open, mergeable, checks GREEN (GREEN 3/3, chat-3/accept_eval; not re-read from GitHub). Not merged. Merge after RG0; then merge main into it and re-judge the conflicts | **Do not paste** |
| 5 | Later releases (E3, E4, G1a, G1j, G2, G4, H1, I1, J04b, J05, J07b, J13a, J15 and others) | **PENDING**, no sheet, no tag, no sha | Own open PRs 435 to 447 (see PROGRESS.md section 1). All GREEN 3/3 (the 8 red ones were fixed): 435 (E4, `fcb0b2ad`), 436 (G2, `ba489a03`), 437 (G4, `4547f0a8`), 438 (J05, `af961847`), 439 (I1, `63a8384f`), 440 (J15, `d59a27ed`), 441 (H1, `e74368f1`), 442 (J13a, `041a18e6`), 443 (E3, `0db54b55`), 444 (J04b, `4674809c`), 445 (J07b, `7b66224d`), 446 (G1a, `43bbe291`), 447 (G1j, `86efd55c`). None merged (chat-3) | Nothing to paste |

Merge order that matches the sheets: r16 (done) -> PR 432 -> RG0 -> PR 434. A sheet with a PENDING line refuses to run. No sha is made up here for any unmerged PR.

Rules for every release:
- One release at a time. Finish release 1 (PASS and flags) before you start release 2.
- **Paste each part ONCE; wait for the prompt; never paste a part twice.**
- If a part prints `STOP`, do not paste the next part. Send the `STOP` line to chat-3.
- Never close the SSH session between parts of one release (unless the sheet says to open a new one).
- No secret value is ever printed by these sheets. Do not paste secret values into chat.

Source of every command below (copied, not rewritten): `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY-release-16.md`, `DEPLOY-release-16-parts/`, `DEPLOY-release-16-flags-and-urls.md`, `reports/r16-what-owner-sees.md`, `DEPLOY-release-rg1.md`, `DEPLOY-release-rg1-parts/`, `DEPLOY-release-rg0.md`.

---

# 1. Release 16 (sheet r16 fix-3)

Starting state: live is r15 (`29d17ac2`) and the database already holds the 19 r16 migrations. So the order is parts 01, 02, 03, 04, 05, 06, then R, R2 (resume), then 09 to 16. Parts 07 and 08 are not used here. R and R2 replace the old 04 to 08 check and take a fresh backup.

If part 04 prints `r16 is already live`, there is nothing to deploy: stop.

## Before you start (r16)

- SSH as `ubuntu` to `ip-172-31-34-239`. Use ONE session for parts 01 to 16. Do not close it.
- Repo: `/home/ubuntu/.openclaw/workspace-architect/E-USAM`. Backup folder: `/home/ubuntu/eusam-backups`.
- At least 5000 MB free disk (part 05 cleans apt cache and old journal logs, nothing else).
- `AI_CREDENTIALS_MASTER_KEY` must be present in `backend/.env` (part 05 stops if it is missing or empty; the value is never shown).
- Part 01 is filled in. It refuses any other tag or sha.
- Never paste parts 17 to 20 unless you want the undo.

## Steps (r16)

Paste 01, 02, 03 first, in order, in ONE session. 02 and 03 print nothing but one LOADED line; that is normal. You must see: `SHEET r16 fix-3 PART 01 LOADED`, `PART 02 LOADED`, `PART 03 LOADED`.

| Parts | What it does | Send back |
|---|---|---|
| 01 | Saves the r16 tag and sha | line `SUMMARY\|part=0` |
| 02, 03 | Helpers | none |
| 04, 05, 06 | Live commit, disk, database dump, migration scan. Changes nothing live | none |
| R, R2 | RESUME. Live is r15 and all 19 r16 migrations are already in the database. Takes a fresh backup | line `SUMMARY\|part=R` (after R2) |
| 09 to 16 | Deploy: migrate, build, restart, live checks, auto rollback | line `SUMMARY\|final` (after 16) |

- Install: this sheet installs no Python package. If a dependency or runtime file changed, part 06 stops and prints the list; nothing is installed for you. Tell chat-3. The frontend `npm ci` and build run inside part 13.
- Part R and R2 must end with `PART R PASS` before part 09.
- Parts 09 to 16 must end with `PART 2 PASS`.
- Part 13 changes the server and stops by itself if pasted a second time. When it prints `PART 13 DONE`, paste 14. Never paste 13 again.

Expected lines:
- After 01: `SUMMARY|part=0|result=PASS|r16_tag=release-20261215-16|r16_sha=925afb88c28ab41ac553c7f2c9e8c28626c36b6c`
- After R2: `PART R PASS. Dump: <name>. Next: paste 09.` then `SUMMARY|part=R|result=PASS|...`
- After 14: `health: 200, healthy, commit 925afb8, migrations_pending false` and `live checks PASS`
- After 16: `PART 2 PASS: deployed 925afb88c28ab41ac553c7f2c9e8c28626c36b6c` then `SUMMARY|final|result=PASS|start=...|end=925afb88...|live_checks=PASS|verify_production=...`
- If the last line says `verify_production=FAIL(...)` but `result=PASS`, that is not a rollback reason. `scripts/verify_production.sh` still calls old paths (`/api/health/`, `/api/courses/`, `/static/css/main.css`). The gate uses the real `/api/v1` paths. Send the line to chat-3.
- On failure: part 16 rolls back by itself, prints `ROLLED BACK` and `SUMMARY|final|result=FAIL|reason=...|rollback=done`.

### PART 01 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

First part. Open a new SSH session on ubuntu@ip-172-31-34-239. Values are filled in. Paste as is.

```bash
R16_TAG=release-20261215-16
R16_SHA=925afb88c28ab41ac553c7f2c9e8c28626c36b6c
BK=/home/ubuntu/eusam-backups
S=""
if [ "$R16_TAG" = "release-PENDING" ] || [ "$R16_SHA" = "PENDING" ]; then S="r16 tag is still PENDING. Run nothing else."
elif ! echo "$R16_SHA" | grep -Eq '^[0-9a-f]{40}$'; then S="R16_SHA is not a full 40-character sha"
elif ! echo "$R16_TAG" | grep -Eq '^release-[0-9]{8}-[0-9]+$'; then S="R16_TAG does not look like release-YYYYMMDD-N"
elif [ "$R16_TAG" != "release-20261215-16" ] || [ "$R16_SHA" != "925afb88c28ab41ac553c7f2c9e8c28626c36b6c" ]; then S="tag or sha is not the r16 release (release-20261215-16, 925afb88)"
fi
echo "SHEET r16 fix-3 PART 01 LOADED"
if [ -z "$S" ]; then
  mkdir -p "$BK"
  printf 'R16_TAG=%s\nR16_SHA=%s\n' "$R16_TAG" "$R16_SHA" > "$BK/r16-config.txt"
  rm -f "$BK/r16-part1-ok.txt" "$BK/r16-part2-ok.txt"
  echo "CONFIG SAVED: $R16_TAG $R16_SHA"
  echo "SUMMARY|part=0|result=PASS|r16_tag=$R16_TAG|r16_sha=$R16_SHA"
else
  echo "STOP: $S"
  echo "SUMMARY|part=0|result=FAIL|reason=$S"
fi
```

### PART 02 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

Paste in the SAME SSH session after part 01. Starts the checks.

```bash
S=""
stop() { S="$1"; echo "STOP: $1"; }
R13SHA=935622a57980d938e060cb7b9aad724716df2334
R14SHA=4e5b16c082a1dcad5acaed2e38426b9aa086af06
R15SHA=29d17ac2c65eafb8ba0e32036ce7a1a69f76dd3d
T14=release-20261214-14
T15=release-20261215-15
R=/home/ubuntu/.openclaw/workspace-architect/E-USAM
BK=/home/ubuntu/eusam-backups
PY="$R/backend/.venv/bin/python"
MG="env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY DJANGO_SETTINGS_MODULE=config.settings.production $PY manage.py"
HURL=https://edu.usamif.com/api/v1/health/
CFG="$BK/r16-config.txt"
CQ="from django.contrib.auth import get_user_model; from api.courses.models import Course, CourseEnrollment; print('COUNTS|users=%d|courses=%d|enrolments=%d' % (get_user_model().objects.count(), Course.objects.count(), CourseEnrollment.objects.count()))"
TS=$(date +%Y%m%d-%H%M%S)
DUMP="$BK/eusam-LIVE-pre-release-16-$TS.dump"
R16_TAG=$(grep '^R16_TAG=' "$CFG" 2>/dev/null | cut -d= -f2)
R16_SHA=$(grep '^R16_SHA=' "$CFG" 2>/dev/null | cut -d= -f2)
CUR=""; START=""; STAGES=""; HC=""; F0=0; F1=0; CB=""; FLAGFAIL=0; DUPS=""; BAD=""

sha_of() { case "$1" in r13) echo "$R13SHA";; r14) echo "$R14SHA";; r15) echo "$R15SHA";; r16) echo "$R16_SHA";; esac; }
tag_of() { case "$1" in r14) echo "$T14";; r15) echo "$T15";; r16) echo "$R16_TAG";; esac; }
prev_of() { case "$1" in r14) echo r13;; r15) echo r14;; r16) echo r15;; esac; }
disk_free() { A1=$(df -Pm / | awk 'NR==2{print $4}'); A2=$(df -Pm "$BK" | awk 'NR==2{print $4}'); if [ "$A1" -lt "$A2" ]; then echo "$A1"; else echo "$A2"; fi; }
echo "SHEET r16 fix-3 PART 02 LOADED"
```

### PART 03 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

Paste in the SAME SSH session after part 02. Defines the flag helper and the step check function.

```bash
fstate() {
  L=$( (sudo grep -h "^$1=" "$R/backend/.env" /etc/eusam/flags.env 2>/dev/null) | tail -1 | cut -d= -f2- | tr -d ' \042\047\015' | tr 'A-Z' 'a-z')
  if [ -z "$L" ]; then echo unset; return; fi
  case "$1" in
    PAYMENTS_DEFAULT_PROVIDER) if [ "$L" = "manual" ]; then echo set-ok; else echo set-BAD; fi;;
    PUBLISH_FLOOR_MODE) if [ "$L" = "warn" ]; then echo set-ok; else echo set-BAD; fi;;
    *) case "$L" in 1|true|yes|on) echo set-ON;; *) echo set-off;; esac;;
  esac
}
chk_stage() {
  ST="$1"; A=$(sha_of "$(prev_of "$ST")"); B=$(sha_of "$ST")
  echo "--- step $ST: $(prev_of "$ST") to $ST ($A to $B)"
  if ! git -C "$R" merge-base --is-ancestor "$A" "$B"; then stop "$ST commit does not contain the previous release"; return; fi
  DEP=$(git -C "$R" diff --name-only "$A" "$B" -- backend/uv.lock backend/pyproject.toml backend/requirements.txt frontend/package.json frontend/package-lock.json ':(glob)**/Dockerfile*' ':(glob)**/.nvmrc' ':(glob)**/.node-version' ':(glob)**/.python-version' ':(glob)**/.tool-versions')
  if [ -n "$DEP" ]; then echo "$DEP"; stop "dependency or runtime files changed in step $ST (listed above). Nothing is installed by this sheet. Tell the Lead."; return; fi
  echo "no dependency or runtime change"
  EDITED=$(git -C "$R" diff --name-only --diff-filter=MDR "$A" "$B" -- 'backend/api/*/migrations/*.py')
  if [ -n "$EDITED" ]; then echo "$EDITED"; stop "an old migration file was edited, deleted or renamed in step $ST (listed above)"; return; fi
  git -C "$R" diff --name-only --diff-filter=A "$A" "$B" -- 'backend/api/*/migrations/*.py' | grep -v '/__init__\.py$' | sort > "$BK/r16-added-$ST.txt"
  echo "new migration files in step $ST: $(grep -c . "$BK/r16-added-$ST.txt")"
  cat "$BK/r16-added-$ST.txt"
  BAD=$(for f in $(cat "$BK/r16-added-$ST.txt"); do git -C "$R" show "$B:$f" | grep -H --label="$f" -E 'RemoveField|DeleteModel|RunSQL|RemoveConstraint|RemoveIndex|RenameField|RenameModel|AlterModelTable'; done)
  if [ -n "$BAD" ]; then echo "$BAD"; stop "a new migration in step $ST has a remove, delete, rename or raw SQL operation (listed above)"; return; fi
  echo "no remove, delete, rename or raw SQL in step $ST"
  for f in $(cat "$BK/r16-added-$ST.txt"); do git -C "$R" show "$B:$f" | grep -H --label="$f" -E 'AlterField|RunPython|AlterUniqueTogether' | sed 's/^/REVIEW|/'; done
}
echo "SHEET r16 fix-3 PART 03 LOADED"
```

### PART 04 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

Paste in the SAME SSH session after part 03. Finds the live commit.

```bash
P04RAN=; P05RAN=; P06RAN=; P07RAN=; FLAGRAN=; P10RAN=; P11RAN=; P12RAN=; P13RAN=; ALREADY=; RR1=; WEBSAVED=
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
if [ -z "$S" ]; then
  echo "SHEET: release 16"; rm -f "$BK/r16-p13-done.txt"
  if [ -s "$CFG" ] && [ -n "$R16_TAG" ] && [ "$R16_SHA" != "PENDING" ] && [ "$R16_TAG" != "release-PENDING" ] && echo "$R16_SHA" | grep -Eq '^[0-9a-f]{40}$'; then echo "r16 config: $R16_TAG ${R16_SHA:0:8}"; else stop "r16 tag is PENDING or Part 0 was not run. Run Part 0 first."; fi
fi
if [ -z "$S" ]; then
  if [ -d "$R/.git" ] && [ -x "$PY" ]; then echo "repo and venv found"; else stop "repo or venv not found under $R"; fi
fi
if [ -z "$S" ]; then
  CUR=$(git -C "$R" rev-parse HEAD)
  HC=$(curl -s --max-time 10 "$HURL" | grep -o '"commit": *"[^"]*"' | cut -d'"' -f4)
  echo "LIVE COMMIT (git): $CUR"
  echo "LIVE COMMIT (health): $HC"
  case "$CUR" in
    "$R13SHA") START=r13;;
    "$R14SHA") START=r14;;
    "$R15SHA") START=r15;;
    "$R16_SHA") START=r16;;
    *) START="";;
  esac
  if [ -z "$START" ]; then stop "live commit $CUR is not 935622a, 4e5b16c0, 29d17ac2 or the r16 sha. Nothing was done."
  elif [ "$START" = "r16" ]; then stop "r16 is already live ($CUR). Nothing to deploy."
  elif [ -z "$HC" ]; then stop "health shows no commit field"
  else case "$CUR" in "$HC"*) echo "health commit matches git HEAD";; *) stop "health commit $HC does not match git HEAD $CUR";; esac
  fi
fi
if [ -z "$S" ]; then P04RAN=yes; fi
```

### PART 05 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

Paste in the SAME SSH session after part 04. Local edits, key check, disk, dump.

```bash
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
if [ -z "$S" ]; then
  case "$START" in r13) STAGES="r14 r15 r16";; r14) STAGES="r15 r16";; r15) STAGES="r16";; esac
  echo "LIVE IS $START. STEPS TO RUN: $STAGES"
  if git -C "$R" diff --quiet; then echo "no local edits to tracked files"; else stop "tracked files in $R have local edits; tell the Lead"; fi
fi
if [ -z "$S" ]; then
  if sudo grep -q '^AI_CREDENTIALS_MASTER_KEY=.\+' "$R/backend/.env"; then echo "AI_CREDENTIALS_MASTER_KEY: present (value not shown)"; else stop "AI_CREDENTIALS_MASTER_KEY is missing or empty in backend/.env"; fi
fi
if [ -z "$S" ]; then
  echo "eusam-asgi is $(systemctl is-active eusam-asgi 2>/dev/null) (this sheet never starts it)"
  mkdir -p "$BK"
  F0=$(disk_free); echo "DISK before: ${F0} MB free"; df -h / "$BK" | sed 's/^/DF|/'
  if [ "$F0" -lt 5000 ]; then
    echo "less than 5000 MB free: safe cleanup (apt cache and old journal logs only)"
    sudo apt-get clean
    sudo journalctl --vacuum-size=200M
    F1=$(disk_free); echo "DISK after cleanup: ${F1} MB free"; df -h / "$BK" | sed 's/^/DF|/'
    if [ "$F1" -lt 5000 ]; then stop "only ${F1} MB free, need 5000. Free space by hand, then paste Part 1 again."; fi
  else F1=$F0; echo "disk ok, no cleanup needed"; fi
fi
if [ -z "$S" ]; then
  if ( umask 077; sudo -u postgres pg_dump -Fc eusam_db > "$DUMP" ); then echo "dump written"; else stop "pg_dump failed"; fi
fi
if [ -z "$S" ]; then
  if [ -s "$DUMP" ]; then echo "dump size: $(stat -c %s "$DUMP") bytes"; else stop "dump file is empty"; fi
fi
if [ -z "$S" ]; then P05RAN=yes; fi
```

### PART 06 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

Paste in the SAME SSH session after part 05. Dump check, counts, tags, migration scan. It writes the record that part R reads.

```bash
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
if [ -z "$S" ]; then
  if pg_restore -l "$DUMP" > /dev/null; then echo "dump reads back (as ubuntu)"; echo "DUMP FILE: $(basename "$DUMP")"; else stop "pg_restore cannot read the dump"; fi
fi
if [ -z "$S" ]; then
  CB=$(cd "$R/backend" && $MG shell -c "$CQ" 2>/dev/null | grep '^COUNTS|' | tail -1)
  if [ -n "$CB" ]; then echo "$CB"; else stop "could not read the before counts"; fi
fi
if [ -z "$S" ]; then
  if git -C "$R" fetch --tags origin; then echo "fetched tags"; else stop "git fetch failed"; fi
fi
if [ -z "$S" ]; then
  for ST in $STAGES; do
    if [ -z "$S" ]; then
      TS2=$(git -C "$R" rev-parse "$(tag_of "$ST")^{commit}" 2>/dev/null)
      if [ "$TS2" = "$(sha_of "$ST")" ]; then echo "tag $(tag_of "$ST") = $TS2"; else stop "tag $(tag_of "$ST") is '$TS2', expected $(sha_of "$ST"). The Lead must push the tag."; fi
    fi
  done
fi
if [ -z "$S" ]; then
  for ST in $STAGES; do
    if [ -z "$S" ]; then chk_stage "$ST"; fi
  done
fi
if [ -z "$S" ]; then
  echo "expected r16 migrations (check only):"
  for X in access/0003 access/0004 admin_ai/0016 admin_ai/0017 analytics/0005 bundles/0003 notifications/0006 notifications/0007 payments/0017 knowledge/0013 knowledge/0014 courses/0128 programs/0019 core/0010 core/0011 users/0018 decks/0004 people/0005 people/0006; do
    if [ -s "$BK/r16-added-r16.txt" ] && grep -q "/${X%%/*}/migrations/${X##*/}" "$BK/r16-added-r16.txt"; then echo "EXPECT|$X|FOUND"; else echo "EXPECT|$X|NOT FOUND (warning)"; fi
  done
fi
if [ -z "$S" ]; then P06RAN=yes; fi
```

### PART R (sheet r16 fix-3)

RESUME, step 1 of 2 (then paste R2). Use it when live code is r15 `29d17ac2` and all 19 r16 migrations are already in the database. Paste 01, 02, 03, 04, 05, 06 first, then R, R2, then 09 to 16. **Paste this part ONCE. Wait for the prompt.** R changes nothing. If it says the record is missing, paste 04, 05, 06 and then R.

```bash
S=""; P10RAN=; P11RAN=; P12RAN=; P13RAN=; ALREADY=; WEBSAVED=; RR1=; MISS=0; HARDF=0; F0=""; DUPS=""; NREC=0
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && type disk_free >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
REC="$BK/r16-added-r16.txt"
if [ -z "$S" ]; then
  if [ -s "$REC" ]; then NREC=$(grep -c . "$REC"); else stop "record $REC is missing. Paste 04, 05, 06 (06 writes it), then R."; fi
fi
if [ -z "$S" ] && [ "$NREC" != "19" ]; then stop "the record lists $NREC files, expected 19. Paste 04, 05, 06 again, then R."; fi
if [ -z "$S" ]; then
  CUR=$(git -C "$R" rev-parse HEAD)
  HC=$(curl -s --max-time 10 "$HURL" | grep -o '"commit": *"[^"]*"' | cut -d'"' -f4)
  if [ "$CUR" != "$R15SHA" ]; then stop "HEAD is $CUR, not r15. R is only for live r15. Use parts 04 to 08."
  elif [ -z "$HC" ]; then stop "health shows no commit field"
  else case "$CUR" in "$HC"*) echo "live r15 ${CUR:0:8}, health matches";; *) stop "health commit $HC does not match HEAD";; esac; fi
fi
if [ -z "$S" ]; then
  APPL=$(sudo -u postgres psql -d eusam_db -At -c "select app || '.' || name from django_migrations" 2>/dev/null)
  if [ -z "$APPL" ]; then stop "could not read django_migrations"; fi
fi
if [ -z "$S" ]; then
  for f in $(cat "$REC"); do
    if ! echo "$APPL" | grep -Fqx "$(echo "$f" | cut -d/ -f3).$(basename "$f" .py)"; then MISS=$((MISS+1)); echo "NOT APPLIED|$f"; fi
  done
  if [ "$MISS" != "0" ]; then stop "$MISS of $NREC r16 migrations are NOT applied. R is not for this state. Use parts 04 to 08."; else echo "all $NREC r16 migrations are applied"; fi
fi
if [ -z "$S" ]; then
  for F in ADMIN_MFA_REQUIRED LIVE_REALTIME_ENABLED PAYMENTS_ENABLED PAYMENTS_DEFAULT_PROVIDER PROMO_ENGINE_V2 RECEIPTS_ENABLED ORDER_REF_V2 ORDER_BUNDLE_V2_ENABLED ENTITLEMENTS_ENFORCE PUBLISH_FLOOR_MODE; do
    V=$(fstate "$F"); echo "FLAG|$F|hard|$V"; case "$V" in set-ON|set-BAD) HARDF=$((HARDF+1));; esac
  done
  if [ "$HARDF" -gt 0 ]; then stop "$HARDF hard-stop flag(s) ON or bad (listed above)"; fi
fi
if [ -z "$S" ]; then
  DUPS=$(sudo -u postgres psql -d eusam_db -At -c "select count(*) from (select reference from payments_order where reference is not null and reference <> '' group by reference having count(*) > 1) t" 2>/dev/null | tail -1)
  if [ "$DUPS" != "0" ]; then stop "duplicate reference check is '$DUPS', not 0"; fi
  F0=$(disk_free); echo "DISK: ${F0} MB free"
  if ! echo "$F0" | grep -Eq '^[0-9]+$' || [ "$F0" -lt 5000 ]; then stop "less than 5000 MB free. Free space, paste R again."; fi
fi
if [ -z "$S" ]; then RR1=yes; echo "PART R OK. Next: paste R2."; else rm -f "$BK/r16-part1-ok.txt" "$BK/r16-part2-ok.txt"; echo "PART R FAIL: $S"; fi
```

### PART R2 (sheet r16 fix-3)

RESUME, step 2 of 2. Paste right after R printed `PART R OK`, in the SAME session. It takes a fresh backup now and writes the records that part 09 needs. **Paste this part ONCE. Wait for the prompt.** Send back the `SUMMARY|part=R` line. Next: paste 09.

```bash
if [ "$RR1" = yes ] && type stop >/dev/null 2>&1 && [ -n "$BK" ] && [ -n "$CUR" ]; then S=""; else S="part R did not pass in this session"; echo "STOP: paste 01, 02, 03, then R first."; fi
DUMP=""; CB=""
if [ -z "$S" ]; then
  DUMP="$BK/eusam-LIVE-pre-release-16-resume-$(date +%Y%m%d-%H%M%S).dump"
  if ( umask 077; sudo -u postgres pg_dump -Fc eusam_db > "$DUMP" ) && [ -s "$DUMP" ]; then echo "dump size: $(stat -c %s "$DUMP") bytes"; else stop "pg_dump failed or file is empty"; fi
fi
if [ -z "$S" ]; then
  if pg_restore -l "$DUMP" > /dev/null; then echo "dump reads back (as ubuntu)"; else stop "pg_restore cannot read the dump"; fi
fi
if [ -z "$S" ]; then
  CB=$(cd "$R/backend" && $MG shell -c "$CQ" 2>/dev/null | grep '^COUNTS|' | tail -1)
  if [ -z "$CB" ]; then stop "could not read the counts"; fi
fi
if [ -z "$S" ]; then
  echo "$CUR" > "$BK/r16-start-sha.txt"; echo "r16" > "$BK/r16-stages.txt"; echo "$DUMP" > "$BK/r16-dump-path.txt"; echo "$CB" > "$BK/r16-counts-before.txt"
  echo "dump=$(basename "$DUMP")|disk_before_mb=$F0|disk_after_mb=$F0|flags=PASS|dups=$DUPS|resume=yes|$CB" > "$BK/r16-p1-summary.txt"
  rm -f "$BK/r16-part2-ok.txt" "$BK/r16-p13-done.txt"
  date +%s > "$BK/r16-part1-ok.txt"; RR1=
  echo "PART R PASS. Dump: $(basename "$DUMP"). Next: paste 09."
  echo "SUMMARY|part=R|result=PASS|start=$CUR|steps=r16|r16_migrations_already_applied=$NREC|dump=$(basename "$DUMP")|disk_mb=$F0|flags=PASS|dup_refs=$DUPS|$CB"
else
  rm -f "$BK/r16-part1-ok.txt" "$BK/r16-part2-ok.txt"
  echo "PART R FAIL: $S"
  echo "SUMMARY|part=R|result=FAIL|reason=$S"
fi
```

### PART 09 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

Start of the deploy. Paste in the SAME SSH session after R2 (only if it printed `PART R PASS`).

```bash
S=""
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
stop() { S="$1"; echo "STOP: $1"; }
R13SHA=935622a57980d938e060cb7b9aad724716df2334
R14SHA=4e5b16c082a1dcad5acaed2e38426b9aa086af06
R15SHA=29d17ac2c65eafb8ba0e32036ce7a1a69f76dd3d
T14=release-20261214-14
T15=release-20261215-15
R=/home/ubuntu/.openclaw/workspace-architect/E-USAM
BK=/home/ubuntu/eusam-backups
PY="$R/backend/.venv/bin/python"
MG="env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY DJANGO_SETTINGS_MODULE=config.settings.production $PY manage.py"
WEB=/var/www/eusam
WEBBK="$BK/web-pre-r16"
HURL=https://edu.usamif.com/api/v1/health/
DOM=https://edu.usamif.com
CFG="$BK/r16-config.txt"
CQ="from django.contrib.auth import get_user_model; from api.courses.models import Course, CourseEnrollment; print('COUNTS|users=%d|courses=%d|enrolments=%d' % (get_user_model().objects.count(), Course.objects.count(), CourseEnrollment.objects.count()))"
R16_TAG=$(grep '^R16_TAG=' "$CFG" 2>/dev/null | cut -d= -f2)
R16_SHA=$(grep '^R16_SHA=' "$CFG" 2>/dev/null | cut -d= -f2)
START=$(cat "$BK/r16-start-sha.txt" 2>/dev/null)
STAGES=$(cat "$BK/r16-stages.txt" 2>/dev/null)
DUMP=$(cat "$BK/r16-dump-path.txt" 2>/dev/null)
ARMED=""; WEBSAVED=""; RELSAVED=""; HCODE=0; RBF=""; MIGS=""; NTOTAL=0; NALR=0; CB=""; CA=""; VERIFY="not-run"; LIVECHK="not-run"; ENDSHA=""

sha_of() { case "$1" in r13) echo "$R13SHA";; r14) echo "$R14SHA";; r15) echo "$R15SHA";; r16) echo "$R16_SHA";; esac; }
tag_of() { case "$1" in r14) echo "$T14";; r15) echo "$T15";; r16) echo "$R16_TAG";; esac; }
if [ -z "$S" ]; then
  if [ -s "$BK/r16-part1-ok.txt" ] && [ -s "$BK/r16-p1-summary.txt" ] && echo "$START" | grep -Eq '^[0-9a-f]{40}$' && [ -n "$STAGES" ] && [ -n "$DUMP" ] && [ -s "$DUMP" ]; then echo "Part 1 record ok: dump $(basename "$DUMP"), start ${START:0:8}"; else stop "Part 1 did not pass (r16-part1-ok.txt, saved start sha or dump is missing or empty). Paste 01, 02, 03, then 04 to 08 again."; fi
fi
```

### PART 10 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

Paste in the SAME SSH session after part 09. Defines the health wait and the automatic rollback.

```bash
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
health_wait() {
  HCODE=0
  for i in $(seq 1 20); do
    HB=$(curl -s --max-time 10 -w '\n%{http_code}' "$HURL")
    HCODE=$(echo "$HB" | tail -n 1)
    if [ "$HCODE" = "200" ] && echo "$HB" | grep -Eq '"status": *"healthy"' && echo "$HB" | grep -Eq "\"commit\": *\"$1"; then
      if [ "$2" = "nopend" ]; then
        if echo "$HB" | grep -Eq '"migrations_pending": *false'; then return 0; fi
      else return 0; fi
    fi
    sleep 3
  done
  return 1
}

rollback() {
  RBF=""; RWARN=""; WST=""
  echo "AUTO ROLLBACK because: $S"
  echo "It will: stop workers and eusam-backend, check out $START, restore release.env and the web root, start the services, check health. The database is NOT restored (migrations are additive). Part 3 restores it by hand."
  for U in eusam-rq-worker eusam-rq-email-worker; do
    if systemctl list-unit-files "$U.service" --no-legend 2>/dev/null | grep -q "$U"; then WST="$WST $U"; sudo systemctl stop "$U" || RWARN="$RWARN could not stop $U;"; fi
  done
  sudo systemctl stop eusam-backend || RBF="could not stop eusam-backend"
  if [ -z "$RBF" ]; then git -C "$R" checkout --detach "$START" || RBF="checkout of $START failed"; fi
  if [ -z "$RBF" ]; then echo "$START" > "$R/backend/.git_sha"; fi
  if [ -z "$RBF" ] && [ -n "$RELSAVED" ]; then sudo cp -p "$BK/release.env.pre-r16" /etc/eusam/release.env || RBF="release.env restore failed"; fi
  if [ -z "$RBF" ] && [ -n "$WEBSAVED" ]; then sudo rsync -a --delete "$WEBBK/" "$WEB/" || RBF="web root restore failed"; fi
  if [ -z "$RBF" ]; then sudo systemctl start eusam-backend || RBF="eusam-backend did not start"; fi
  if [ -z "$RBF" ]; then
    for U in $WST; do sudo systemctl start "$U" || RWARN="$RWARN could not start $U;"; done
    if health_wait "${START:0:7}"; then echo "health ok on old commit ${START:0:7}"; else RBF="health not healthy on old commit (HTTP $HCODE)"; fi
  fi
  for U in eusam-backend $WST; do echo "UNIT|$U|$(systemctl is-active "$U")"; done
  if [ -z "$RBF" ] && [ -n "$RWARN" ]; then RBF="$RWARN"; fi
  if [ -z "$RBF" ]; then echo "ROLLED BACK"; echo "ROLLBACK DONE"; else echo "ROLLBACK FAILED: $RBF"; fi
}
if type health_wait >/dev/null 2>&1 && type rollback >/dev/null 2>&1 && [ -z "$S" ]; then P10RAN=yes; fi
```

### PART 11 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

Paste in the SAME SSH session after part 10. Defines the per-release migrate step. It continues when all new migrations are already applied (resume).

```bash
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
run_stage() {
  ST="$1"; SHA=$(sha_of "$ST"); TG=$(tag_of "$ST")
  echo "=== step $ST: $TG ($SHA)"
  TS2=$(git -C "$R" rev-parse "$TG^{commit}" 2>/dev/null)
  if [ "$TS2" != "$SHA" ]; then stop "tag $TG is '$TS2', expected $SHA"; return; fi
  ARMED=yes
  if ! git -C "$R" checkout --detach "$SHA"; then stop "git checkout of $SHA failed"; return; fi
  echo "$SHA" > "$R/backend/.git_sha"
  if ! (cd "$R/backend" && $MG check); then stop "manage.py check failed at $ST"; return; fi
  if ! PLAN=$(cd "$R/backend" && $MG migrate --plan -v 2 2>&1); then echo "$PLAN" | tail -n 20; stop "migrate --plan failed at $ST"; return; fi
  echo "MIGRATIONS TO APPLY in step $ST:"
  echo "$PLAN" | grep -E '^[a-z_0-9]+\.[0-9]{4}_' | sed 's/^/PLAN|/'
  HIT=$(echo "$PLAN" | grep -i -E 'Remove field|Delete model|Remove constraint|Remove index|Rename field|Rename model|Raw SQL|Alter model table')
  if [ -n "$HIT" ]; then echo "$HIT"; stop "the plan for $ST has a remove, delete, rename or raw SQL operation (listed above)"; return; fi
  NP=$(echo "$PLAN" | grep -c -E '^[a-z_0-9]+\.[0-9]{4}_')
  NA=$(grep -v '/__init__\.py$' "$BK/r16-added-$ST.txt" | grep -c .)
  echo "plan has $NP migrations, git shows $NA new files"
  if [ "$NP" = "0" ] && [ "$NA" != "0" ]; then
    SM=$(cd "$R/backend" && $MG showmigrations 2>/dev/null | awk '/^[^ ]/{a=$1} /^ \[/{print a "." $2 " " $1}')
    MISS=0
    for f in $(grep -v '/__init__\.py$' "$BK/r16-added-$ST.txt"); do
      if ! echo "$SM" | grep -Fqx "$(echo "$f" | cut -d/ -f3).$(basename "$f" .py) [X]"; then MISS=$((MISS+1)); echo "NOT APPLIED|$f"; fi
    done
    if [ "$MISS" != "0" ]; then stop "plan is 0 but $MISS of $NA new migration file(s) are not applied (listed above)"; return; fi
    echo "already applied (resume): all $NA new migration(s) of $ST are applied. Applied in this run: 0"
    NAPP=0; MIGS="$MIGS $ST=0"; NALR=$((NALR+NA))
  else
    if [ "$NP" != "$NA" ]; then stop "plan count $NP differs from new file count $NA at $ST"; return; fi
    if ! MOUT=$(cd "$R/backend" && $MG migrate --noinput 2>&1); then echo "$MOUT" | tail -n 20; stop "migrate failed at $ST"; return; fi
    NAPP=$(echo "$MOUT" | grep -c 'Applying')
    echo "migrate ok at $ST: $NAPP applied (plan said $NP)"
    MIGS="$MIGS $ST=$NAPP"; NTOTAL=$((NTOTAL+NAPP))
    if [ "$NAPP" != "$NP" ]; then stop "applied $NAPP at $ST, plan said $NP"; return; fi
  fi
  LEFT=$(cd "$R/backend" && $MG showmigrations --plan 2>/dev/null | grep -c '\[ \]')
  if [ "$LEFT" != "0" ]; then stop "$LEFT migration(s) still unapplied after step $ST"; return; fi
}

livechk() {
  LC=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$@")
}
if type run_stage >/dev/null 2>&1 && type livechk >/dev/null 2>&1 && [ -z "$S" ]; then P11RAN=yes; fi
```

### PART 12 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

Paste in the SAME SSH session after part 11. Pre-checks and saving copies. Nothing live changes yet.

```bash
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
if [ -z "$S" ]; then
  if [ -s "$BK/r16-part1-ok.txt" ] && [ -n "$START" ] && [ -n "$STAGES" ] && [ -s "$DUMP" ]; then
    if [ $(( $(date +%s) - $(cat "$BK/r16-part1-ok.txt") )) -lt 7200 ]; then echo "Part 1 passed earlier. Dump: $(basename "$DUMP"). Start: $START. Steps: $STAGES"; else stop "Part 1 is older than 2 h, run Part 1 again"; fi
  else stop "Part 1 has not passed (no dump, start or step record). Run Part 0 and Part 1 first."; fi
fi
if [ -z "$S" ]; then
  if [ -n "$R16_TAG" ] && [ "$R16_SHA" != "PENDING" ] && [ "$R16_TAG" != "release-PENDING" ] && echo "$R16_SHA" | grep -Eq '^[0-9a-f]{40}$'; then echo "r16: $R16_TAG"; else stop "r16 tag is PENDING"; fi
fi
if [ -z "$S" ]; then
  CUR=$(git -C "$R" rev-parse HEAD)
  if [ "$CUR" = "$START" ]; then echo "still on $START"; else stop "repo is on $CUR, not $START. Run Part 1 again."; fi
fi
if [ -z "$S" ]; then
  if git -C "$R" fetch --tags origin; then echo "fetched tags"; else stop "git fetch failed"; fi
fi
if [ -z "$S" ] && sudo test -f /etc/eusam/release.env; then
  if sudo grep -q '^GIT_SHA=' /etc/eusam/release.env; then echo "release.env has a GIT_SHA line"; else stop "/etc/eusam/release.env has no GIT_SHA= line. Nothing was changed."; fi
fi
if [ -z "$S" ]; then
  if command -v npm > /dev/null 2>&1 && [ -d "$WEB" ]; then echo "npm and web root found"; else stop "npm or $WEB missing"; fi
fi
if [ -z "$S" ] && sudo test -f /etc/eusam/release.env; then
  if sudo cp -p /etc/eusam/release.env "$BK/release.env.pre-r16"; then RELSAVED=yes; echo "release.env copy saved"; else stop "could not save release.env"; fi
fi
if [ -z "$S" ]; then
  if sudo mkdir -p "$WEBBK" && sudo rsync -a --delete "$WEB/" "$WEBBK/"; then WEBSAVED=yes; echo "web root copy saved"; else stop "could not save a copy of the web root"; fi
fi
if [ -z "$S" ] && [ "$WEBSAVED" = yes ]; then P12RAN=yes; fi
```

### PART 13 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.** Paste in the SAME SSH session after part 12. This changes the server: migrate, build, publish, restart. A second paste stops by itself.

```bash
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
if [ -z "$S" ]; then
  if [ "$P10RAN" = yes ] && [ "$P11RAN" = yes ] && [ "$P12RAN" = yes ] && [ "$WEBSAVED" = yes ] && type rollback >/dev/null 2>&1 && type run_stage >/dev/null 2>&1; then :; else S="parts 09-12 missing"; echo "STOP: paste 09-12 first in this session."; fi
fi
if [ -z "$S" ] && [ -s "$BK/r16-p13-done.txt" ] && [ "$(git -C "$R" rev-parse HEAD)" = "$R16_SHA" ]; then ALREADY=yes; S="part 13 already ran"; echo "STOP: Part 13 already ran, paste 14"; fi
if [ -z "$S" ]; then
  CB=$(cat "$BK/r16-counts-before.txt")
  for ST in $STAGES; do
    if [ -z "$S" ]; then run_stage "$ST"; fi
  done
fi
if [ -z "$S" ]; then
  ENDSHA=$(git -C "$R" rev-parse HEAD)
  if [ "$ENDSHA" = "$R16_SHA" ]; then echo "code is on r16 $ENDSHA"; else stop "HEAD is $ENDSHA after the steps, expected $R16_SHA"; fi
fi
if [ -z "$S" ]; then
  if (cd "$R/backend" && $MG makemigrations --check --dry-run > /dev/null && $MG collectstatic --noinput > /dev/null); then echo "no missing migrations, collectstatic ok"; else stop "makemigrations --check or collectstatic failed"; fi
fi
if [ -z "$S" ]; then
  if npm --prefix "$R/frontend" ci && npm --prefix "$R/frontend" run build; then echo "frontend build ok"; else stop "frontend build failed"; fi
fi
if [ -z "$S" ] && sudo test -f /etc/eusam/release.env; then
  if sudo sed -i "s/^GIT_SHA=.*/GIT_SHA=$R16_SHA/" /etc/eusam/release.env; then echo "release.env GIT_SHA updated"; else stop "could not update release.env"; fi
fi
if [ -z "$S" ]; then
  if sudo rsync -a "$R/frontend/dist/" "$WEB/"; then echo "frontend published"; else stop "rsync to $WEB failed"; fi
fi
if [ -z "$S" ]; then
  if sudo systemctl restart eusam-backend; then echo "eusam-backend restarted"; else stop "restart of eusam-backend failed"; fi
fi
if [ -z "$S" ]; then P13RAN=yes; echo "$R16_SHA $(date +%Y%m%d-%H%M%S)" > "$BK/r16-p13-done.txt"; echo "PART 13 DONE. Next: paste 14 (never 13 again)."; fi
if [ -n "$ALREADY" ]; then S=""; ALREADY=; fi
```

### PART 14 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.** Paste in the SAME SSH session after part 13. Restarts workers, checks health and the live pages.

```bash
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
if [ -z "$S" ]; then
  if [ "$P13RAN" = yes ] && type health_wait >/dev/null 2>&1 && type livechk >/dev/null 2>&1; then :; else S="part 13 or parts 10-11 did not run"; echo "STOP: paste 09-13 first in this session."; fi
fi
if [ -z "$S" ]; then
  for U in eusam-rq-worker eusam-rq-email-worker; do
    if systemctl list-unit-files "$U.service" --no-legend 2>/dev/null | grep -q "$U"; then
      if systemctl is-active --quiet "$U"; then sudo systemctl restart "$U" && echo "$U restarted"; else echo "$U installed but not active, left alone"; fi
    else echo "$U not installed, skipped"; fi
  done
  echo "eusam-asgi left alone: $(systemctl is-active eusam-asgi 2>/dev/null)"
  if health_wait "${R16_SHA:0:7}" nopend; then echo "health: 200, healthy, commit ${R16_SHA:0:7}, migrations_pending false"; else stop "health is not healthy with commit ${R16_SHA:0:7} and migrations_pending false after 60 s (HTTP $HCODE)"; fi
fi
if [ -z "$S" ]; then
  FAILC=0
  livechk "$DOM/"; echo "$LC (want 200) /"; if [ "$LC" != "200" ]; then FAILC=$((FAILC+1)); fi
  livechk -H 'Accept-Language: ar' "$DOM/"; echo "$LC (want 200) / Arabic"; if [ "$LC" != "200" ]; then FAILC=$((FAILC+1)); fi
  livechk -H 'Accept-Language: en' "$DOM/"; echo "$LC (want 200) / English"; if [ "$LC" != "200" ]; then FAILC=$((FAILC+1)); fi
  livechk "$DOM/api/v1/courses/"; echo "$LC (want 200) courses"; if [ "$LC" != "200" ]; then FAILC=$((FAILC+1)); fi
  livechk -X POST "$DOM/api/v1/auth/login/"; echo "$LC (want 400, 401 or 429) login, empty POST"; case "$LC" in 400|401|429) ;; *) FAILC=$((FAILC+1));; esac
  livechk "$DOM/admin/"; echo "$LC (want 200, 301, 302, 401 or 403) admin page"; case "$LC" in 200|301|302|401|403) ;; *) FAILC=$((FAILC+1));; esac
  livechk "$DOM/api/v1/admin/ai-control/budgets/"; echo "$LC (want 401) admin API signed out"; if [ "$LC" != "401" ]; then FAILC=$((FAILC+1)); fi
  if [ "$FAILC" = "0" ]; then LIVECHK=PASS; echo "live checks PASS"; else LIVECHK=FAIL; stop "$FAILC live check(s) failed (listed above)"; fi
fi
```

### PART 15 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.**

Paste in the SAME SSH session after part 14. Verify script and before/after counts.

```bash
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
if [ -z "$S" ]; then
  if [ -f "$R/scripts/verify_production.sh" ]; then
    VOUT=$(bash "$R/scripts/verify_production.sh" 2>&1)
    echo "$VOUT" | tail -n 14
    VRES=$(echo "$VOUT" | grep 'Results:' | tail -1)
    if echo "$VRES" | grep -q ' 0 failed'; then VERIFY=PASS; else VERIFY="FAIL(${VRES})"; fi
    echo "verify_production.sh: $VERIFY"
    echo "note: scripts/verify_production.sh still calls the old paths /api/health/, /api/courses/ and /static/css/main.css. A failure there only on those lines is a script problem. The gate above uses the real /api/v1 paths, so this result is printed, not used to roll back."
  else VERIFY="missing"; echo "scripts/verify_production.sh not found at $R/scripts"; fi
fi
if [ -z "$S" ]; then
  CA=$(cd "$R/backend" && $MG shell -c "$CQ" 2>/dev/null | grep '^COUNTS|' | tail -1)
  echo "before: $CB"; echo "after:  $CA"
  if [ -z "$CA" ]; then stop "could not read the after counts"; fi
fi
if [ -z "$S" ]; then
  for K in users courses enrolments; do
    VB=$(echo "$CB" | tr '|' '\n' | grep "^$K=" | cut -d= -f2); VA=$(echo "$CA" | tr '|' '\n' | grep "^$K=" | cut -d= -f2)
    if [ -n "$VA" ] && [ -n "$VB" ] && [ "$VA" -lt "$VB" ]; then S="count of $K dropped from $VB to $VA"; fi
  done
  if [ -n "$S" ]; then echo "STOP: $S"; fi
fi
```

### PART 16 (sheet r16 fix-3)

**Paste this part ONCE. Wait for the prompt.** Paste in the SAME SSH session after part 15. Final result. On a fail it rolls back by itself. Send back the `SUMMARY|final` line.

```bash
if type stop >/dev/null 2>&1 && type chk_stage >/dev/null 2>&1 && type fstate >/dev/null 2>&1 && [ -n "$R" ] && [ -n "$BK" ] && [ -n "$CFG" ]; then :; else S="parts 02/03 missing"; echo "STOP: parts 02 and 03 were not pasted in this session. Paste 01, 02, 03 first."; fi
if [ -z "$S" ] && { [ "$LIVECHK" != "PASS" ] || [ -z "$CA" ] || [ "$ENDSHA" != "$R16_SHA" ]; }; then S="parts 13 to 15 did not all finish (live checks, counts or end sha missing)"; echo "STOP: $S"; fi
P1=$(cat "$BK/r16-p1-summary.txt" 2>/dev/null)
if [ -z "$S" ]; then
  echo "$R16_SHA" > "$BK/r16-part2-ok.txt"
  echo "PART 2 PASS: deployed $(git -C "$R" rev-parse HEAD)"
  echo "SUMMARY|final|result=PASS|start=$START|end=$(git -C "$R" rev-parse HEAD)|migrations_applied=$NTOTAL ($MIGS )|migrations_already_applied=$NALR|health=$HCODE+commit+migrations_pending_false|live_checks=$LIVECHK|verify_production=$VERIFY|$P1|before=$CB|after=$CA"
else
  RBR=none
  rm -f "$BK/r16-part1-ok.txt" "$BK/r16-p13-done.txt"
  if [ -n "$ARMED" ]; then rollback; if [ -z "$RBF" ]; then RBR=done; else RBR=failed; fi; else echo "Nothing was changed on the server, so there is nothing to roll back."; fi
  echo "LIVE NOW: commit $(git -C "$R" rev-parse --short HEAD)"
  HJ=$(curl -s --max-time 10 "$HURL")
  echo "HEALTH NOW|status=$(echo "$HJ" | grep -o '"status": *"[^"]*"' | head -1 | cut -d'"' -f4)|commit=$(echo "$HJ" | grep -o '"commit": *"[^"]*"' | head -1 | cut -d'"' -f4)|migrations_pending=$(echo "$HJ" | grep -o '"migrations_pending": *[a-z]*' | head -1 | cut -d: -f2 | tr -d ' ')"
  echo "SUMMARY|final|result=FAIL|reason=$S|start=$START|end=$(git -C "$R" rev-parse HEAD)|migrations_applied=$NTOTAL ($MIGS )|migrations_already_applied=$NALR|live_checks=$LIVECHK|verify_production=$VERIFY|$P1|rollback=$RBR"
fi
```

## Verify (r16)

After `PART 2 PASS`, run this in the same session (or any shell). Expect `"status": "healthy"`, a `commit` starting `925afb8`, and `"migrations_pending": false`.

```bash
curl -s https://edu.usamif.com/api/v1/health/
```

Commit to expect: `925afb88c28ab41ac553c7f2c9e8c28626c36b6c`.

## Switch flags ON (r16, only after PART 2 PASS)

One flag at a time. Source: `DEPLOY-release-16-flags-and-urls.md`. The helper refuses to run before `PART 2 PASS`.

First paste the helper block once per SSH session (it only defines functions):

```bash
R=/home/ubuntu/.openclaw/workspace-architect/E-USAM
BK=/home/ubuntu/eusam-backups
PY="$R/backend/.venv/bin/python"
FE=/etc/eusam/flags.env
DROP=/etc/systemd/system/eusam-backend.service.d/flags.conf
HURL=https://edu.usamif.com/api/v1/health/
DJ="DJANGO_SETTINGS_MODULE=config.settings.production"

flag_set() {
  NAME="$1"; VAL="$2"
  sudo mkdir -p /etc/eusam /etc/systemd/system/eusam-backend.service.d
  sudo touch "$FE"; sudo chmod 644 "$FE"
  if sudo grep -q "^${NAME}=" "$FE"; then sudo sed -i "s/^${NAME}=.*/${NAME}=${VAL}/" "$FE"; else echo "${NAME}=${VAL}" | sudo tee -a "$FE" > /dev/null; fi
  if ! systemctl show eusam-backend -p EnvironmentFiles | grep -q "$FE"; then
    printf '[Service]\nEnvironmentFile=-%s\n' "$FE" | sudo tee "$DROP" > /dev/null
  fi
  sudo systemctl daemon-reload && sudo systemctl restart eusam-backend
}

flag_read() {
  PF=$(sudo grep -E '^[A-Z][A-Z0-9_]*(_ENABLED|_MODE|_MINUTES|_CONCURRENT|_LIVE)=[A-Za-z0-9]+$' "$FE" 2>/dev/null | tr '\n' ' ')
  ( cd "$R/backend" && env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY $PF $DJ FLAGN="$1" "$PY" manage.py shell -c "import os; from django.conf import settings as s; n=os.environ['FLAGN']; v=getattr(s,n,None); v=os.environ.get(n) if v is None else v; print('FLAGVALUE', str(v).strip().lower() in ('1','true','yes','on'))" 2>/dev/null | grep '^FLAGVALUE' | tail -1 )
}

dbflag_read() {
  ( cd "$R/backend" && env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY $DJ "$PY" manage.py shell -c "from api.admin_ai.flags import is_enabled; print('FLAGVALUE', bool(is_enabled('$1')))" 2>/dev/null | grep '^FLAGVALUE' | tail -1 )
}

dbflag_set() {
  ( cd "$R/backend" && env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY $DJ "$PY" manage.py shell -c "from api.admin_ai.models import FeatureFlag as F; F.objects.update_or_create(key='$1', defaults={'enabled': $2, 'kill_switch': False, 'rollout_pct': 100, 'reason': 'r16 flag on after PASS'})" )
}

health_ok() {
  OKH=""
  for i in $(seq 1 20); do
    CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$HURL")
    if [ "$CODE" = "200" ]; then OKH=yes; break; fi
    sleep 3
  done
  [ "$OKH" = "yes" ]
}

# flag_on NAME [PARENT_ENV_NAME]   (env flag)
flag_on() {
  NAME="$1"; PARENT="$2"
  S=""; WROTE=""; ALREADY=""
  stop() { S="$1"; echo "STOP: $1"; }
  if [ -s "$BK/r16-part2-ok.txt" ]; then echo "Part 2 passed earlier"; else stop "Part 2 has not passed"; fi
  if [ -z "$S" ] && [ -n "$PARENT" ]; then
    if [ "$(flag_read "$PARENT")" = "FLAGVALUE True" ]; then echo "$PARENT is on (parent)"; else stop "$PARENT is not on. Switch it first. Nothing changed."; fi
  fi
  if [ -z "$S" ]; then
    if [ "$(flag_read "$NAME")" = "FLAGVALUE True" ]; then ALREADY=yes; echo "$NAME is already on"; fi
  fi
  if [ -z "$S" ] && [ -z "$ALREADY" ]; then
    if flag_set "$NAME" true; then WROTE=yes; echo "$NAME=true written, service restarted"; else stop "could not write the flag"; fi
  fi
  if [ -z "$S" ] && [ -z "$ALREADY" ]; then
    if health_ok; then echo "health 200"; else stop "health returned $CODE after the switch"; fi
  fi
  if [ -z "$S" ]; then
    if [ "$(flag_read "$NAME")" = "FLAGVALUE True" ]; then echo "FLAGCHECK|$NAME|OK"; else echo "FLAGCHECK|$NAME|FAIL"; stop "$NAME does not read True"; fi
  fi
  if [ -z "$S" ]; then
    echo "FLAG_ON_PASS|$NAME"; echo "SUMMARY|part=flags|flag=$NAME|result=PASS"
  else
    if [ "$WROTE" = "yes" ]; then flag_set "$NAME" false && echo "$NAME set back to false and service restarted"; else echo "Nothing changed"; fi
    echo "FLAG_FAIL|$NAME"; echo "SUMMARY|part=flags|flag=$NAME|result=FAIL|reason=$S"
  fi
}

# dbflag_on key [PARENT_DB_KEY]   (DB flag, no restart)
dbflag_on() {
  KEY="$1"; PARENT="$2"
  S=""; WROTE=""; ALREADY=""
  stop() { S="$1"; echo "STOP: $1"; }
  if [ -s "$BK/r16-part2-ok.txt" ]; then echo "Part 2 passed earlier"; else stop "Part 2 has not passed"; fi
  if [ -z "$S" ] && [ -n "$PARENT" ]; then
    if [ "$(dbflag_read "$PARENT")" = "FLAGVALUE True" ]; then echo "$PARENT is on (parent)"; else stop "$PARENT is not on. Nothing changed."; fi
  fi
  if [ -z "$S" ]; then
    if [ "$(dbflag_read "$KEY")" = "FLAGVALUE True" ]; then ALREADY=yes; echo "$KEY is already on"; fi
  fi
  if [ -z "$S" ] && [ -z "$ALREADY" ]; then
    if dbflag_set "$KEY" True; then WROTE=yes; echo "$KEY written"; else stop "could not write the flag"; fi
  fi
  if [ -z "$S" ]; then
    if health_ok; then echo "health 200"; else stop "health returned $CODE"; fi
  fi
  if [ -z "$S" ]; then
    if [ "$(dbflag_read "$KEY")" = "FLAGVALUE True" ]; then echo "FLAGCHECK|$KEY|OK"; else echo "FLAGCHECK|$KEY|FAIL"; stop "$KEY does not read True"; fi
  fi
  if [ -z "$S" ]; then
    echo "FLAG_ON_PASS|$KEY"; echo "SUMMARY|part=flags|flag=$KEY|result=PASS"
  else
    if [ "$WROTE" = "yes" ]; then dbflag_set "$KEY" False && echo "$KEY set back to off"; else echo "Nothing changed"; fi
    echo "FLAG_FAIL|$KEY"; echo "SUMMARY|part=flags|flag=$KEY|result=FAIL|reason=$S"
  fi
}
```

Check only (changes nothing). Run first and after each group. Expected: every line `FLAGVALUE True`. A line with `False` means the name differs or the flag is off: tell chat-3, do not switch it.

```bash
for N in PROGRAMS_ENABLED EMAIL_UNSUBSCRIBE_LIVE PEOPLE_IMPORT_ENABLED MAILBOX_ADMIN_API_ENABLED JOURNEY_V2_ENABLED SIM_ENGINE_V2_ENABLED PRACTICE_V2_ENABLED; do echo "CHECK|$N|$(flag_read $N)"; done
for K in masar.programs masar.staff_assistant ai.agent; do echo "CHECK|$K|$(dbflag_read $K)"; done
```

**Group 1. Programs (env, parents first). Paste one line, wait for `FLAG_ON_PASS`, then the next:**

```bash
flag_on PROGRAMS_COHORTS_ENABLED PROGRAMS_ENABLED
flag_on PROGRAMS_VERSIONS_ENABLED PROGRAMS_ENABLED
flag_on PROGRAMS_MATERIALS_ENABLED PROGRAMS_COHORTS_ENABLED
flag_on PROGRAMS_LEARNER_PATH_ENABLED PROGRAMS_MATERIALS_ENABLED
flag_on PROGRAMS_LEARNER_STATE_ENABLED PROGRAMS_COHORTS_ENABLED
flag_on PROGRAMS_DASHBOARD_ENABLED PROGRAMS_COHORTS_ENABLED
flag_on PROGRAMS_SPONSORS_ENABLED PROGRAMS_COHORTS_ENABLED
```

Undo one flag, same shell: `flag_set PROGRAMS_SPONSORS_ENABLED false` (use the flag name; it restarts the service).

**Group 2. Staff pages and r16 features:**

```bash
flag_on OPS_LIVE_TRACKING_ENABLED
dbflag_on ops_live_tracking_enabled
dbflag_on ops_mailboxes_enabled
dbflag_on people_import_enabled
dbflag_on admin_session_list
dbflag_on integrations_rotation
flag_on PROMO_BATCH_TOOLS_ENABLED
flag_on SIM_PUBLISH_GATE_ENABLED
flag_on SIM_DAILY_ENABLED SIM_ENGINE_V2_ENABLED
flag_on OPS_AT_RISK_ENABLED
flag_on EMAIL_AI_TEMPLATE_DRAFTS_ENABLED
```

Undo (same shell): env `flag_set NAME false`; DB `dbflag_set key False`.

**Group 3. Course access gate (money-adjacent, own gate).** Read-only check first:

```bash
( cd "$R/backend" && env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY $DJ "$PY" manage.py check_course_access_readiness 2>&1 | tail -30 )
```

Only if the last line is `READY|yes`:

```bash
dbflag_on entitlements.course_access
```

Undo (instant, no restart): `dbflag_set entitlements.course_access False`. If learners report a 403 on a course they paid for: run the undo first, then tell chat-3. If the check prints `READY|no`, do not switch. If it says the feature is MISSING, run `manage.py seed_entitlement_registry` first (per the flags file).

**Group 4. AI spend.** Open `https://edu.usamif.com/admin/ai-control` first and look at "Budgets & Limits": it must show the cap. Then:

```bash
flag_on DECKS_ENABLED
flag_on PROGRAMS_MASAR_CONTEXT_ENABLED PROGRAMS_COHORTS_ENABLED
```

After each: look at the live spend on the same page. If it moves wrong, undo: `flag_set NAME false`.

**Candidates (all IN the r16 tag).** Each stops by itself if a parent is off:

```bash
flag_on ADMIN_ACCESS_ENABLED
dbflag_on admin_access_enabled
dbflag_on kb.embeddings
```

Do NOT run `kb.url_fetch` (not reviewed for SSRF).

**After the last flag**, restart the workers once so they read the new env file:

```bash
for U in eusam-rq-worker eusam-rq-email-worker; do if systemctl list-unit-files "$U.service" --no-legend 2>/dev/null | grep -q "$U"; then sudo systemctl restart "$U" && echo "$U restarted"; fi; done
```

Then send the `SUMMARY|part=flags|...` lines to chat-3, plus the health and live checks again.

Must stay OFF (each has a named blocker): `ADMIN_MFA_REQUIRED`, `PAYMENTS_ENABLED`, `PAYMENTS_DEFAULT_PROVIDER` (anything but `manual`), `PROGRAMS_AUTOMATIONS_ENABLED`, `MAILBOX_POOLS_ENABLED`, `LIVE_REALTIME_ENABLED`, `ORDER_REF_V2`, `PROMO_ENGINE_V2`, `RECEIPTS_ENABLED`, `ORDER_BUNDLE_V2_ENABLED`, `ENTITLEMENTS_ENFORCE`, `PUBLISH_FLOOR_MODE` (unset or `warn`), `PROGRAMS_ASSIGNMENTS_ENABLED`, `PROGRAMS_ASSESSMENT_GATE_ENABLED`, `PROGRAMS_DISPUTES_ENABLED`, `PROGRAMS_INTEGRITY_ENABLED`, `PROGRAMS_AI_GRADING_ENABLED`, `AI_VAULT_STRICT`, `AI_VAULT_ENABLED`, `KB_PUBLIC_LIBRARY_ENABLED`, `CARD_QUALITY_BLOCKING`, `PROGRAMS_CERT_RULES_ENABLED`, `SIM_V3_KINDS_ENABLED`, `CHANNEL_REDIS_URL` (leave unset). Never start `eusam-asgi`.

## What you will see after r16 (شوف دلوقتي)

Base: `https://edu.usamif.com`. Sign in first. Counts before: users 46, courses 70, enrolments 38. They must not drop. Source: `reports/r16-what-owner-sees.md`.

Visible now (no flag):

| Feature | URL |
|---|---|
| AI Control (budgets, live spend, primary credential) | `/admin/ai-control` |
| Feature flags list | `/admin/feature-flags` |
| SQL and expression practice | `/practice` |
| Checkout page (promo link does not work yet) | `/checkout/<course-slug>` |
| Landing page | `/` |

Visible after the flag (flag in brackets):

| Feature | URL | Flag |
|---|---|---|
| Live now | `/admin/ops/live` | `OPS_LIVE_TRACKING_ENABLED`, `ops_live_tracking_enabled` |
| Mailboxes | `/admin/ops/mailboxes` | `ops_mailboxes_enabled` |
| People import | `/admin/users` (button "Import people") | `people_import_enabled` |
| Staff sessions | `/admin/security/sessions` | `admin_session_list` |
| Integrations rotation | `/admin/integrations` | `integrations_rotation` |
| Promo codes | `/admin/promo-codes` | `PROMO_BATCH_TOOLS_ENABLED` |
| Daily challenge (admin) | `/admin/simulations/daily` | `SIM_DAILY_ENABLED` |
| Scenario publish gate | `/admin/simulations/scenarios` | `SIM_PUBLISH_GATE_ENABLED` |
| Cohort dashboard | `/admin/programs/cohorts` | `PROGRAMS_DASHBOARD_ENABLED` |
| Programs admin | `/admin/programs` | `PROGRAMS_VERSIONS_ENABLED`, `PROGRAMS_MATERIALS_ENABLED` |
| Sponsors (API, no page) | `/api/v1/programs/admin/sponsors/` | `PROGRAMS_SPONSORS_ENABLED` |
| At-risk score (API, no page) | `/api/v1/admin/learner-risk/` | `OPS_AT_RISK_ENABLED` |
| Email template AI drafts (API, no page) | `/api/v1/notifications/admin/templates/ai-draft/` | `EMAIL_AI_TEMPLATE_DRAFTS_ENABLED` |
| Course access gate | `/courses` then a paid course | `entitlements.course_access` |
| Programs and cohorts | `/programs` | `PROGRAMS_COHORTS_ENABLED` |
| Learner path | `/programs/<slug>/cohorts/<cohortId>/path` | `PROGRAMS_LEARNER_PATH_ENABLED` |
| Teach page | `/teach/cohorts/<cohortId>` | `PROGRAMS_COHORTS_ENABLED` |
| Decks | `/decks/<deckId>` | `DECKS_ENABLED` |
| Live class | `/join`, `/join/<code>`; presenter `/present/<deckId>/console` | `DECKS_ENABLED` |
| Masar coach | `/ai-coach` | `PROGRAMS_MASAR_CONTEXT_ENABLED` |

## Rollback (r16)

The deploy parts roll back by themselves on a failed check (they print `ROLLED BACK`). The database is not restored by the automatic rollback because the r16 migrations are additive. You do not need to undo flags first.

### Rollback A: code only (no data loss). Use this first.

Same as the automatic rollback, by hand. Uses the commit saved before the deploy. It stops if the saved commit is not r15.

```bash
S=""
stop() { S="$1"; echo "STOP: $1"; }
R=/home/ubuntu/.openclaw/workspace-architect/E-USAM
BK=/home/ubuntu/eusam-backups
WEB=/var/www/eusam
WEBBK="$BK/web-pre-r16"
HURL=https://edu.usamif.com/api/v1/health/
OLD=$(cat "$BK/r16-start-sha.txt" 2>/dev/null)
if [ "$OLD" = "29d17ac2c65eafb8ba0e32036ce7a1a69f76dd3d" ]; then echo "return to r15: $OLD"; else stop "r16-start-sha.txt says '$OLD', not the r15 sha. Nothing changed."; fi
if [ -z "$S" ]; then
  if sudo systemctl stop eusam-backend; then echo "service stopped"; else stop "could not stop eusam-backend"; fi
fi
if [ -z "$S" ]; then
  if git -C "$R" checkout --detach "$OLD"; then echo "$OLD" > "$R/backend/.git_sha"; echo "code back on $OLD"; else stop "checkout failed. The service is stopped; start it with: sudo systemctl start eusam-backend"; fi
fi
if [ -z "$S" ]; then
  if sudo test -f "$BK/release.env.pre-r16"; then sudo cp -p "$BK/release.env.pre-r16" /etc/eusam/release.env && echo "release.env restored"; fi
  if [ -d "$WEBBK" ]; then sudo rsync -a --delete "$WEBBK/" "$WEB/" && echo "web root restored"; fi
  if sudo systemctl start eusam-backend; then echo "service started"; else stop "service did not start"; fi
fi
if [ -z "$S" ]; then
  for U in eusam-rq-worker eusam-rq-email-worker; do if systemctl list-unit-files "$U.service" --no-legend 2>/dev/null | grep -q "$U"; then sudo systemctl restart "$U" && echo "$U restarted"; fi; done
  OKH=""
  for i in $(seq 1 20); do
    CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$HURL")
    if [ "$CODE" = "200" ]; then OKH=yes; break; fi
    sleep 3
  done
  if [ "$OKH" = "yes" ]; then echo "health 200, code on $(git -C "$R" rev-parse --short HEAD)"; else stop "health returned $CODE"; fi
fi
if [ -z "$S" ]; then echo "ROLLBACK PASS"; else echo "ROLLBACK FAILED: $S"; fi
```

### Rollback B: database restore (loses data written since the backup)

Only if the owner decides, and only after Rollback A or `ROLLBACK FAILED`. Paste parts 17, 18, 19, 20 in the SAME session, in order, each ONCE. Part 17 needs you to type `RESTORE`. Send back `SUMMARY|part=3`. Expected last line: `SUMMARY|part=3|result=PASS|code=...|dump=...`.

#### PART 17 (UNDO)

Do NOT paste unless something broke and you want the old release back (this replaces the database and loses new data). Paste this one line alone, type RESTORE, press Enter.

```bash
read -r -p "Type RESTORE to replace the database with the Part 1 dump: " ANS
```

#### PART 18 (UNDO)

Paste in the SAME SSH session after part 17. Stops services and saves a safety dump.

```bash
S=""
stop() { S="$1"; echo "STOP: $1"; }
R=/home/ubuntu/.openclaw/workspace-architect/E-USAM
BK=/home/ubuntu/eusam-backups
WEB=/var/www/eusam
WEBBK="$BK/web-pre-r16"
HURL=https://edu.usamif.com/api/v1/health/
RWARN=""; WST=""; RERRS=0
DUMP=$(cat "$BK/r16-dump-path.txt" 2>/dev/null)
OLD=$(cat "$BK/r16-start-sha.txt" 2>/dev/null)

if [ -n "$DUMP" ] && [ -s "$DUMP" ] && [ -n "$OLD" ]; then echo "dump: $(basename "$DUMP")"; echo "return to commit: $OLD"; else stop "no dump or start-commit record in $BK. Find the newest eusam-LIVE-pre-release-16-*.dump by hand."; fi
if [ -z "$S" ]; then
  if [ "$ANS" = "RESTORE" ]; then echo "confirmed"; else stop "not confirmed. Nothing changed."; fi
fi
if [ -z "$S" ]; then
  for U in eusam-rq-worker eusam-rq-email-worker; do
    if systemctl list-unit-files "$U.service" --no-legend 2>/dev/null | grep -q "$U"; then WST="$WST $U"; sudo systemctl stop "$U" && echo "$U stopped"; fi
  done
  if sudo systemctl stop eusam-backend; then echo "service stopped"; else stop "could not stop eusam-backend"; fi
fi
if [ -z "$S" ]; then
  if ( umask 077; sudo -u postgres pg_dump -Fc eusam_db > "$BK/eusam-before-undo-$(date +%Y%m%d-%H%M%S).dump" ); then echo "safety dump of the current state saved"; else stop "could not save a safety dump. Start the service again with: sudo systemctl start eusam-backend"; fi
fi
```

#### PART 19 (UNDO)

Paste in the SAME SSH session after part 18. Old code, database restore, service start.

```bash
if [ -z "$S" ]; then
  if git -C "$R" checkout --detach "$OLD"; then echo "$OLD" > "$R/backend/.git_sha"; echo "code back on $OLD"; else stop "checkout of $OLD failed. The service is stopped."; fi
fi
if [ -z "$S" ]; then
  sudo -u postgres pg_restore --clean --if-exists -d eusam_db < "$DUMP" 2> "$BK/r16-restore-errors.txt"
  RERRS=$(grep -c '^pg_restore: error' "$BK/r16-restore-errors.txt")
  echo "pg_restore errors: $RERRS (see $BK/r16-restore-errors.txt)"
  if [ "$RERRS" -gt 0 ]; then RWARN="$RWARN pg_restore reported $RERRS errors;"; fi
fi
if [ -z "$S" ]; then
  if sudo test -f "$BK/release.env.pre-r16"; then sudo cp -p "$BK/release.env.pre-r16" /etc/eusam/release.env && echo "release.env restored"; fi
  if [ -d "$WEBBK" ]; then sudo rsync -a --delete "$WEBBK/" "$WEB/" && echo "web root restored"; fi
  if sudo systemctl start eusam-backend; then echo "service started"; else stop "service did not start"; fi
fi
```

#### PART 20 (UNDO)

Paste in the SAME SSH session after part 19. Health check and result. Send back the `SUMMARY|part=3` line.

```bash
if [ -z "$S" ]; then
  for U in $WST; do sudo systemctl start "$U" && echo "$U started"; done
  OKH=""
  for i in $(seq 1 20); do
    CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$HURL")
    if [ "$CODE" = "200" ]; then OKH=yes; break; fi
    sleep 3
  done
  if [ "$OKH" = "yes" ]; then echo "health 200, code on $(git -C "$R" rev-parse --short HEAD)"; else stop "health returned $CODE after undo"; fi
  for U in eusam-backend $WST; do echo "UNIT|$U|$(systemctl is-active "$U")"; done
fi
if [ -z "$S" ] && [ -n "$RWARN" ]; then stop "$RWARN The service is running on the old commit, but read the lines above."; fi
if [ -z "$S" ]; then
  echo "UNDO PASS"
  rm -f "$BK/r16-part2-ok.txt" "$BK/r16-part1-ok.txt"
  echo "SUMMARY|part=3|result=PASS|code=$(git -C "$R" rev-parse HEAD)|dump=$(basename "$DUMP")"
else
  echo "Undo did not finish. Tell the Lead what was printed above."
  echo "SUMMARY|part=3|result=FAIL|reason=$S"
fi
```

## Set by hand (r16)

Names only. Never paste or print values.

| What | Where | Note |
|---|---|---|
| `SECRET_KEY`, `POSTGRES_PASSWORD` (also read: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_HOST`, `POSTGRES_PORT`) | `backend/.env` on the host | Names read in `backend/config` settings. Values never printed. Both are on the rotation list (OA-03, OA-33) |
| `AWS_REGION`, `AWS_SES_REGION`, `AWS_BEDROCK_REGION`, `AWS_COGNITO_USER_POOL_ID`, `AWS_COGNITO_APP_CLIENT_ID`, `AWS_COGNITO_APP_CLIENT_SECRET`; the AWS key pair `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` | `backend/.env` or the host role | The first six names are read in settings. The key pair names are the standard AWS names, not found in settings, so unverified here. The two leaked key ids end `7LON` and `JKLB` (OA-03) |
| AI model key | Admin `/admin/ai-control`, stored by the vault | No AI model key name was found in settings. Keys are kept by the vault and need `AI_CREDENTIALS_MASTER_KEY`. If a plain env name exists, it was not found |
| `GIT_SHA` | `/etc/eusam/release.env` | Written by the helpers. Must be present |
| `AI_CREDENTIALS_MASTER_KEY` | `backend/.env` on the host | Must be present before r16 (part 05 checks it, value not shown). Needed before `AI_VAULT_ENABLED` can ever be switched |
| Env flags (Group 1 to 4, candidates) | `/etc/eusam/flags.env` | Written by `flag_on` / `flag_set`. Do not edit by hand |
| DB flags (`ops_live_tracking_enabled`, `ops_mailboxes_enabled`, `people_import_enabled`, `admin_session_list`, `integrations_rotation`, `entitlements.course_access`, `admin_access_enabled`, `kb.embeddings`) | Admin page `/admin/feature-flags` or `dbflag_on` | Page also writes the audit entry; the helper does not |
| AI budget cap and the All-AI 20 USD/day limit | `/admin/ai-control`, "Budgets & Limits" | Check it is shown before Group 4 |
| Disk space (5000 MB free) | host | Free it by hand if part 05 stops |
| Decision on `CARD_QUALITY_BLOCKING` | owner | Keep OFF |
| `PROGRAMS_CERT_RULES_ENABLED` | env, owner | Not switched in this run. Goes ON only after the owner tests with one cohort. Needs `PROGRAMS_ENABLED` and `PROGRAMS_COHORTS_ENABLED` ON first. ON: `flag_on PROGRAMS_CERT_RULES_ENABLED PROGRAMS_COHORTS_ENABLED`. Undo: `flag_set PROGRAMS_CERT_RULES_ENABLED false` |
| READY check before `entitlements.course_access` (the code-switch part) | owner, host | Run the read-only check first: `manage.py check_course_access_readiness`. Switch `entitlements.course_access` ON only if the last line is `READY\|yes`. If it prints `READY\|no`, do not switch; it lists who would get a 403 and the fix. If it says the feature is MISSING, run `manage.py seed_entitlement_registry` first. Undo: `dbflag_set entitlements.course_access False` |
| `manage.py sync_learner_states` | owner, host | After the learner-state flag is switched ON (flags file, Group 1 undo paragraph): this is a separate owner step and is not run by any part here. Ask chat-3 before you run it |
| Decision to restore the database | owner | Rollback B only |

---

# 2. RG1 part 1 (sheet rg1 fix-2)

**Do not paste until chat-3 fills the sha.** `RG1_TAG=release-PENDING` and `RG1_SHA=PENDING` in part 01 until PR 432 merges and is tagged. While PENDING, part 01 stops, deletes any saved config, and every later part refuses to run. Do not edit those lines yourself.

Where the sheet is (do not copy code from here; chat-3 sends the filled sheet):
- Full sheet: `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY-release-rg1.md`
- Paste parts: `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY-release-rg1-parts/part-00.md` to `part-25.md`
- Flags and URLs: `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY-release-rg1-flags-and-urls.md`

What it does: takes the host from live r16 (`925afb88`) to the RG1 batch. It does nothing if live is any other commit. Two migrations, both additive: `users 0019_userprofile_language_set` and `decks 0005_program_deck_settings`.

## Before you start (RG1)

- r16 is live and `PART 2 PASS` was printed for it. Health shows commit `925afb8`.
- SSH as `ubuntu` to `ip-172-31-34-239`. ONE session for parts 01 to 16 (and 21 to 25 after PASS).
- Repo: `/home/ubuntu/.openclaw/workspace-architect/E-USAM`. Backups: `/home/ubuntu/eusam-backups`.
- chat-3 has sent the filled sheet with the real tag and sha.
- At least 5000 MB free disk.

## Paste order (RG1)

| Parts | What | Send back |
|---|---|---|
| 01 | Save the RG1 tag and sha | `SUMMARY\|part=0` |
| 02, 03 | Helpers (print LOADED) | none |
| 04 to 08 | Checks and backup. Nothing live changes | `SUMMARY\|part=1` after 08 |
| 09 to 16 | Deploy: 2 migrations, build, restart, live checks, auto rollback | `SUMMARY\|final` after 16 |
| 17 to 20 | UNDO by hand (needs `RESTORE`) | `SUMMARY\|part=3` |
| 21 to 25 | After PASS only: flag helpers (21, 22), email line (23, paste ALONE), seed and AR3 (24), flag check (25) | `SUMMARY\|part=post`, `SUMMARY\|part=flags` |

Part 13 refuses a second paste. After any `STOP`, open a new SSH session and start at 01.

## Verify (RG1)

Expect `"status": "healthy"`, `commit` starting with the first 7 characters of the RG1 sha that chat-3 sends, and `"migrations_pending": false`.

```bash
curl -s https://edu.usamif.com/api/v1/health/
```

## Rollback (RG1)

Automatic on a failed check (prints `ROLLED BACK`, restores the old commit, `release.env` and web root; the database is not restored). By hand: parts 17 to 20 (type `RESTORE`). Migrations are additive, so r16 code runs on the new schema.

## Set by hand (RG1)

| What | Where | Note |
|---|---|---|
| `AR3_ACCOUNT_EMAIL` | Part 23, **hidden prompt** | Paste part 23 ALONE, type the account email (typing is hidden), press Enter. Part 24 reads it through `set_account_language --email-env AR3_ACCOUNT_EMAIL`. It is never printed and is unset after part 24 |
| RG1 tag and sha | chat-3 fills part 01 | You do not edit |
| `DECKS_ENABLED` | part 25 check, then `flag_on DECKS_ENABLED` | Only if part 25 prints `FLAGVALUE False` and you want decks (spends AI money). Undo: `flag_set DECKS_ENABLED false` |
| `QUALITY_BAR_MODE` | read by part 25 | If it is `enforce`, do not switch `DECK_GRAMMAR_ENABLED`; tell chat-3 |
| Hard-stop flags (must be OFF) | `/etc/eusam/flags.env`, `backend/.env` | `ADMIN_MFA_REQUIRED`, `LIVE_REALTIME_ENABLED`, `PAYMENTS_ENABLED`, `PROMO_ENGINE_V2`, `RECEIPTS_ENABLED`, `ORDER_REF_V2`, `ORDER_BUNDLE_V2_ENABLED`, `ENTITLEMENTS_ENFORCE`, `CAMPAIGNS_ENABLED`, `CAMPAIGN_SEND_ENABLED`; `PAYMENTS_DEFAULT_PROVIDER` unset or `manual`; `PUBLISH_FLOOR_MODE` unset or `warn`. Part 07 stops if one is ON |

No new flag is switched ON for RG1 (the other RG1 flags have no reader yet). The new screens show as soon as the deploy passes.

---

# 3. RG0 (sheet rg0 fix-1)

**Do not paste until chat-3 fills the sha.** All four lines (`RG1_TAG`, `RG1_SHA`, `RG0_TAG`, `RG0_SHA`) are `release-PENDING` or `PENDING` in part 01. RG0 goes live only after RG1 is live. `WT03_ON=no`: the dark 404 ships OFF. Do not change it.

Where the sheet is:
- Full sheet (it holds the parts inside): `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY-release-rg0.md`
- Paste parts: `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY-release-rg0-parts/`
- Flags and URLs: `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY-release-rg0-flags-and-urls.md`

What it does: real `/sitemap.xml`, the dark-mode 404 (build switch `VITE_WT_DARK_404_ENABLED`, OFF for this release), `/robots.txt` check, and a sync of the live nginx file with `deploy/nginx-eusam.conf`. Migrations expected: 0 (part 06 stops if any migration file differs, part 12 stops if the plan is not empty).

## Before you start (RG0)

- RG1 is live and its `SUMMARY|final` was PASS. Health shows the RG1 commit.
- SSH as `ubuntu` to `ip-172-31-34-239`. ONE session.
- Repo: `/home/ubuntu/.openclaw/workspace-architect/E-USAM`. Backups: `/home/ubuntu/eusam-backups`.
- chat-3 has sent the filled sheet with the four real values.
- At least 5000 MB free disk.

## Paste order (RG0)

| Parts | What | Send back |
|---|---|---|
| 01 | Save the four tags and shas, and `WT03_ON` | `SUMMARY\|part=0` |
| 02, 03 | Helpers (print LOADED) | none |
| 04 to 09 | Checks, database backup, nginx backup and diff. Nothing live changes | `SUMMARY\|diff_lines`, `SUMMARY\|part=1` after 09 |
| 10 to 19 | Deploy, nginx sync, health, live checks, auto rollback | `SUMMARY\|part=nginx`, `SUMMARY\|final` after 19 |
| 20 to 22 | UNDO by hand (type `UNDO`): code, web root, nginx | `SUMMARY\|part=3` |
| 23 | UNDO nginx only (stand-alone) | `SUMMARY\|part=nginx-undo` |

Part 14 (the code switch) is run-once: a second paste prints `STOP: Part 14 already ran` and does nothing.

## nginx diff STOP rule

Part 08 copies the live nginx file to `/home/ubuntu/eusam-backups/nginx-eusam-live-pre-rg0-<date>.conf` and prints the diff against the repo file. It removes only the `location = /sitemap.xml` and `location = /robots.txt` blocks, then compares the rest. **If anything else differs, it prints `STOP: ... Send this diff to chat-3 first`. Do not paste the next part. Send the diff to chat-3.** The live file may hold hand fixes or certbot lines that must not be overwritten. A live `robots.txt` block that the repo lacks also stops it. If the rest is equal, part 16 copies the repo file, runs `nginx -t`, and reloads. If `nginx -t` fails or `/sitemap.xml` is not XML with `<urlset>`, the backup is put back and nginx reloads by itself, and part 19 rolls the code back.

## Verify (RG0)

Expect `"status": "healthy"`, `commit` starting with the first 7 characters of the RG0 sha that chat-3 sends, and `"migrations_pending": false`. Also check the sitemap answers XML.

```bash
curl -s https://edu.usamif.com/api/v1/health/
```

## Rollback (RG0)

Automatic on a failed check (`ROLLED BACK`; nginx file and code restored; the database is not touched because RG0 has no migration). By hand: parts 20 to 22 (type `UNDO`). Nginx only: part 23.

## Set by hand (RG0)

| What | Where | Note |
|---|---|---|
| RG1 and RG0 tags and shas | chat-3 fills part 01 | You do not edit |
| `WT03_ON` | part 01 | Stays `no`. The build switch `VITE_WT_DARK_404_ENABLED` stays OFF until EN/AR screenshots are approved in a later tag |
| nginx diff beyond sitemap and robots | owner and chat-3 | If part 08 stops, send the diff; do not force |
| Hard-stop flags (must be OFF) | `/etc/eusam/flags.env`, `backend/.env` | Same list as RG1. Part 07 stops if one is ON |

---

# 4. RG1 part 2

**Do not paste until the Lead fills the four lines.** `RG0_TAG`, `RG0_SHA`, `RG1B_TAG`, `RG1B_SHA` are all `PENDING` in part 01. While any says PENDING, part 01 stops and every later part refuses to run.

Where the sheet is:
- Full sheet: `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY-release-rg1b.md` (version rg1b fix-1)
- Paste parts: `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY-release-rg1b-parts/part-01.md` to `part-25.md`
- Flags and URLs: `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY-release-rg1b-flags-and-urls.md`

What it does: takes the host from live RG0 to the RG1b batch (PR 434, branch `eusam/release-rg1b-batch`). It does nothing if live is any other commit. Five migrations, all additive: `notifications 0008_campaign_models`, `payments 0018_partner_attribution`, `programs 0020_program_builder`, `learning 0002_hintuse_conceptmasteryshadow`, `courses 0129_h5p_package_xapi_event`. Part 15 runs the wiring audit. Parts 17 to 20 are the undo (type `RESTORE`). Parts 21 to 25 run only after `PART 2 PASS`.

The sheet's own rules, copied from its text: paste each part ONCE; part 13 refuses a second paste; after a `STOP` open a new SSH session and start at part 01. Rollback is automatic on a failed check (code, `release.env`, web root; the database is kept). `eusam-asgi` is never started.

Flags: all stay OFF after the deploy. The sheet allows two switches after verify, one at a time: `flag_on LIA_IMPORT_ENABLED` (part 24) and `flag_on PROGRAM_BUILDER_ENABLED PROGRAMS_ENABLED` (part 25; AI spend). Undo: `flag_set NAME false`. Every other RG1b flag has a written reason to stay OFF in the flags file (mail rule, money data, missing privacy rule, no real-model run, no approved hint content, nginx step for H5P not in the sheet).

Show now (no flag, staff login, base `https://edu.usamif.com`): `/admin/notifications` and `/admin/bundles` in Arabic, `/admin/programs/cohorts`, `/admin/courses` (request status words translated).

Not in this PR (chat-3/accept_eval): E3 (PR 443), E4 (435), G2 (436), G4 (437), J05 (438), I1 (439), J15 (440), H1 (441), J13a (442), J04b (444), J07b (445), G1a (446), G1j (447), all GREEN 3/3, open, not merged. E5, B1b, B1c, C9 and REG-2 have no PR of their own in the map (REG-2 is a commit inside PR 439). They need their own release sheet after PR 434.

---

# Manual items for the owner (names only, never paste values)

| Item | Where | When | Source |
|---|---|---|---|
| SSH access to `ubuntu@ip-172-31-34-239` | your key | every release | sheets |
| `AI_CREDENTIALS_MASTER_KEY` present and not empty | `backend/.env` on the host | before r16 (part 05 stops without it) | r16 sheet |
| `/etc/eusam/flags.env` (env flags) and `/etc/eusam/release.env` (must hold a `GIT_SHA=` line) | host | written by the helpers; do not edit flags by hand | r16 sheet |
| `AR3_ACCOUNT_EMAIL` (typed at a hidden prompt, part 23) | one SSH session | RG1, after PASS | rg1 sheet |
| Hard-stop flags that must be OFF or unset: `ADMIN_MFA_REQUIRED`, `LIVE_REALTIME_ENABLED`, `PAYMENTS_ENABLED`, `PROMO_ENGINE_V2`, `RECEIPTS_ENABLED`, `ORDER_REF_V2`, `ORDER_BUNDLE_V2_ENABLED`, `ENTITLEMENTS_ENFORCE`, `CAMPAIGNS_ENABLED`, `CAMPAIGN_SEND_ENABLED`; `PAYMENTS_DEFAULT_PROVIDER` unset or `manual`; `PUBLISH_FLOOR_MODE` unset or `warn` | `/etc/eusam/flags.env`, `backend/.env` | every release | sheets |
| `CHANNEL_REDIS_URL`: leave unset. Never start `eusam-asgi` | host | always (OA-36 not approved) | r16 sheet |
| SES: Easy DKIM identity for `usamif.com` (3 CNAME records in Hostinger DNS), then production access; then `SES_PRODUCTION_READY=yes` | AWS SES console (eu-north-1), Hostinger DNS | before any mail flag (OA-01, OA-02) | PROGRESS.md section 4 |
| Rotate leaked keys (AWS key ids ending `7LON` and `JKLB`; env names `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `SECRET_KEY`, `POSTGRES_PASSWORD`). Type the new key only at a hidden server prompt | IAM console, host | OA-03, OA-33 | PROGRESS.md section 4 |
| Test accounts env names: `E2E_FREE_EMAIL`, `E2E_FREE_PASSWORD`, and the same for `PLUS`, `PRO`, `ORG`, `ADMIN` | server env file | OA-05, for Playwright | PROGRESS.md section 4 |
| Disk: root volume near full (about 3 GB free at 11:50). Grow it by snapshot first, then resize in the EC2 console | EC2 console, host | OA-04. Each sheet needs 5000 MB free and stops without it | PROGRESS.md section 4 |
| Ports and security groups | none | No r16, RG1, RG0 or RG1b sheet changes a port or a security group (searched the sheets and flag files: no match). Live class over WebSocket would need ASGI and a new rule; it is not approved (OA-36) | grep of the sheet folder |
| DNS | Hostinger | Only the SES DKIM CNAMEs above. No sheet changes `edu.usamif.com` records | grep of the sheet folder |
| nginx | host | RG0 syncs the live nginx file with `deploy/nginx-eusam.conf`. If part 08 prints a diff beyond sitemap and robots, send it to chat-3 | rg0 sheet |
| Not needed yet, listed so they are not forgotten: `/h5p-content/` nginx proxy and `H5P_LIBRARY_ALLOWLIST` (H5P), DejaVu font package (E5 Arabic PDF), `VITE_DECK_OFFLINE` build switch (E3), VAPID key names (OA-WT3) | host | only with later releases | build reports |

Show now after RG1 (staff login, base `https://edu.usamif.com`): the language toggle in the admin side bar, the cohort page under `/admin/programs/cohorts`, and `/admin/programs/<programId>/deck-settings` (needs `DECKS_ENABLED`). After RG0: `/sitemap.xml` (XML with `<urlset>`) and `/robots.txt` (last line `Sitemap: https://edu.usamif.com/sitemap.xml`).

---

# After each release

1. Send every `SUMMARY|...` line to chat-3.
2. Check the health URL shows the new commit.
3. Only then switch flags (one at a time), where the section above lists them.
4. Never start the next release before the current one printed PASS.
