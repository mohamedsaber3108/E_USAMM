#!/bin/bash
# Email worker cutover v1. Owner-run on the live server as ubuntu (sudo needed).
# Run AFTER the release-11 code is deployed (the manage.py commands below must exist).
# Usage:  RELEASE_TAG=<release-11 tag> bash deploy/release/email_worker_cutover_v1.sh
# Optional switches (all default to no):
#   START_DEFAULT_WORKER=yes  start eusam-rq-worker (it runs the waiting create_notification and
#                             translate_course jobs; translate_course jobs may spend AI credits)
#   SES_PRODUCTION_READY=yes  start the email worker. With SES ready, its first start sends the
#                             moved completion emails at once.
# Steps: 0 checks and deployed-commit check, 1 queue report before (abort on unknown mail job names),
# 2 stop eusam-rq-worker if running, then move email jobs (dry run, then real), 3 install the email
# worker unit (stopped unless SES_PRODUCTION_READY=yes; stopped if running without it), 4 check the
# default worker serves only non-email queues, daemon-reload, restart it (only with
# START_DEFAULT_WORKER=yes), 5 install and enable the email monitor timer (it may email the owner
# one alert per hour), 6 queue report after, 7 resend dry run (counts only, nothing is ever sent).
# Prints SUMMARY| lines (PASS or FAIL per step). On FAIL it stops and prints the undo for what
# this run changed. Safe to run twice. Changed unit files are copied to $HOME/eusam-backups first.
# manage.py loads backend/.env itself (settings call load_dotenv); this script never sources it.
# The shell's old AWS variables are removed for each manage.py call. No secrets are read or printed.
# Never calls exit.

REPO="${REPO:-/home/ubuntu/.openclaw/workspace-architect/E-USAM}"
BACKEND="$REPO/backend"
PY="$BACKEND/.venv/bin/python"
UNIT_DIR="${UNIT_DIR:-/etc/systemd/system}"
SUDO="${SUDO-sudo}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
WAIT_SECS="${WAIT_SECS:-3}"
RELEASE_ENV="${RELEASE_ENV:-/etc/eusam/release.env}"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP_DIR="${BACKUP_DIR:-$HOME/eusam-backups}"
SERVE_UNIT="eusam-rq-worker"
EMAIL_UNIT="eusam-rq-email-worker"
TIMER="eusam-email-monitor.timer"
KNOWN_MAIL_JOBS="tasks.notification_tasks.send_course_completion_email tasks.notification_tasks.send_streak_reminder tasks.notification_tasks.send_daily_digest tasks.notification_tasks.send_reengagement_email tasks.notification_tasks.send_new_course_announcement api.core.tasks.send_email_in_background"

# What this run changed (drives the undo text).
SERVE_STOPPED_BY_RUN=0
SERVE_STARTED_BY_RUN=0
SERVE_RESTARTED_BY_RUN=0
EMAIL_STARTED_BY_RUN=0
EMAIL_STOPPED_BY_RUN=0
TIMER_ENABLED_BY_RUN=0
JOBS_MOVED=0
REPLACED=""
JOBS_LINES=""

say() { echo "SUMMARY| $*"; }
pass() { say "PASS $*"; }

print_undo() {
    say "UNDO (only what this run changed):"
    local n=0 item name bak
    if [ "$EMAIL_STARTED_BY_RUN" = "1" ]; then
        say "  sudo systemctl disable --now $EMAIL_UNIT"
        n=1
    fi
    if [ "$EMAIL_STOPPED_BY_RUN" = "1" ]; then
        say "  (this run stopped $EMAIL_UNIT because SES_PRODUCTION_READY was not yes; start it again only if you want it: sudo systemctl start $EMAIL_UNIT)"
        n=1
    fi
    if [ "$TIMER_ENABLED_BY_RUN" = "1" ]; then
        say "  sudo systemctl disable --now $TIMER"
        n=1
    fi
    for item in $REPLACED; do
        name="${item%%=*}"
        bak="${item#*=}"
        say "  sudo cp $bak $UNIT_DIR/$name"
        n=1
    done
    if [ -n "$REPLACED" ]; then
        say "  sudo systemctl daemon-reload"
    fi
    if [ "$SERVE_STARTED_BY_RUN" = "1" ]; then
        say "  sudo systemctl stop $SERVE_UNIT"
        n=1
    elif [ "$SERVE_RESTARTED_BY_RUN" = "1" ] && [ -n "$REPLACED" ]; then
        say "  sudo systemctl restart $SERVE_UNIT"
        n=1
    fi
    if [ "$SERVE_STOPPED_BY_RUN" = "1" ] && [ "$SERVE_RESTARTED_BY_RUN" = "0" ]; then
        say "  This run stopped $SERVE_UNIT and it is still stopped. Start it when ready: sudo systemctl start $SERVE_UNIT"
        n=1
    fi
    if [ "$JOBS_MOVED" -gt 0 ]; then
        say "  $JOBS_MOVED moved email job(s) stay safe on the email queue. No command moves them back."
        n=1
    fi
    if [ "$n" = "0" ]; then
        say "  nothing to undo, this run changed nothing yet"
    fi
}

fail() {
    say "FAIL $*"
    print_undo
    return 1
}

# Run a manage.py command. Settings load backend/.env themselves. Stale shell AWS variables are removed.
mg() {
    (
        cd "$BACKEND" && env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY -u AWS_SESSION_TOKEN \
            DJANGO_SETTINGS_MODULE=config.settings.production "$PY" manage.py "$@"
    )
}

show() { printf '%s\n' "$1" | sed 's/^/    /'; }

# Value of KEY in the RESULT| line of command output.
field() { printf '%s\n' "$1" | grep -E '^RESULT\|' | head -1 | sed -n "s/.*[|]$2=\([0-9]*\).*/\1/p"; }

# Copy one unit file from the repo to the unit dir, backing up a different old copy.
install_unit() {
    local name="$1" src="$REPO/deploy/systemd/$1" dst="$UNIT_DIR/$1"
    if [ ! -f "$src" ]; then
        say "missing repo file $src"
        return 1
    fi
    if [ -f "$dst" ] && cmp -s "$src" "$dst"; then
        say "unit $name already installed, unchanged"
        return 0
    fi
    if [ -f "$dst" ]; then
        cp "$dst" "$BACKUP_DIR/$name.$STAMP" || { say "could not back up $dst"; return 1; }
        say "old $name saved as $BACKUP_DIR/$name.$STAMP"
        REPLACED="$REPLACED $name=$BACKUP_DIR/$name.$STAMP"
    fi
    $SUDO cp "$src" "$dst" || { say "could not copy $name"; return 1; }
    say "unit $name installed"
    return 0
}

is_active() { $SYSTEMCTL is-active --quiet "$1"; }

# Deployed commit must be the release-11 tag passed as RELEASE_TAG.
check_release() {
    local want have="" f
    if [ -z "$RELEASE_TAG" ]; then
        say "RELEASE_TAG is not set. Run: RELEASE_TAG=<release-11 tag> bash $0"
        return 1
    fi
    want="$(git -C "$REPO" rev-parse "$RELEASE_TAG^{commit}" 2>/dev/null)"
    if [ -z "$want" ]; then
        say "tag $RELEASE_TAG not found in $REPO"
        return 1
    fi
    f="$BACKEND/.git_sha"
    if [ -r "$f" ]; then
        have="$(head -1 "$f" | tr -d '[:space:]')"
    elif [ -r "$RELEASE_ENV" ]; then
        have="$(grep -E '^GIT_SHA=' "$RELEASE_ENV" | head -1 | cut -d= -f2 | tr -d '[:space:]"')"
    fi
    if [ -z "$have" ]; then
        say "cannot read the deployed commit ($f or GIT_SHA in $RELEASE_ENV)"
        return 1
    fi
    case "$want" in
        "$have"*) return 0 ;;
    esac
    case "$have" in
        "$want"*) return 0 ;;
    esac
    say "deployed commit $have is not $RELEASE_TAG ($want). Deploy release 11 first."
    return 1
}

step0() {
    say "step 0: checks and backup folder"
    if [ ! -x "$PY" ]; then
        fail "step 0: venv python not found at $PY"
        return 1
    fi
    check_release || { fail "step 0: deployed commit check failed"; return 1; }
    mkdir -p "$BACKUP_DIR" || { fail "step 0: cannot make $BACKUP_DIR"; return 1; }
    local f
    for f in eusam-rq-email-worker.service eusam-rq-worker.service eusam-email-monitor.service eusam-email-monitor.timer; do
        if [ ! -f "$REPO/deploy/systemd/$f" ]; then
            fail "step 0: $REPO/deploy/systemd/$f is missing (deploy release 11 first)"
            return 1
        fi
    done
    pass "step 0: deployed commit is $RELEASE_TAG, backup folder $BACKUP_DIR, repo unit files present"
}

step1() {
    say "step 1: queue report before"
    local out fn k bad=""
    out="$(mg rq_queue_report 2>&1)" || { show "$out"; fail "step 1: rq_queue_report failed (is release 11 deployed? is Redis up?)"; return 1; }
    show "$out"
    printf '%s\n' "$out" > "$BACKUP_DIR/rq_queue_report-before.$STAMP.txt"
    JOBS_LINES="$(printf '%s\n' "$out" | grep -E '^JOBS\|')"
    for fn in $(printf '%s\n' "$JOBS_LINES" | sed -n 's/.*[|]function=\([^|]*\).*/\1/p' | sort -u); do
        if printf '%s' "$fn" | grep -qi 'mail'; then
            case " $KNOWN_MAIL_JOBS " in
                *" $fn "*) ;;
                *) bad="$bad $fn" ;;
            esac
        fi
    done
    if [ -n "$bad" ]; then
        fail "step 1: unknown job name(s) containing 'mail':$bad. requeue_email_jobs would not move them. Nothing was changed."
        return 1
    fi
    pass "step 1: report saved to $BACKUP_DIR/rq_queue_report-before.$STAMP.txt, no unknown mail job names"
}

# Stop the default worker so old code cannot pick email jobs during the move.
step2a() {
    if is_active "$SERVE_UNIT"; then
        $SUDO $SYSTEMCTL stop "$SERVE_UNIT" || { fail "step 2: could not stop $SERVE_UNIT before the move"; return 1; }
        SERVE_STOPPED_BY_RUN=1
        say "stopped $SERVE_UNIT before the move (old code must not pick email jobs)"
    else
        say "$SERVE_UNIT is not running, nothing to stop"
    fi
    return 0
}

step2() {
    say "step 2: move email jobs from default to email"
    step2a || return 1
    local out found moved failed
    out="$(mg requeue_email_jobs 2>&1)" || { show "$out"; fail "step 2: dry run failed"; return 1; }
    show "$out"
    found="$(field "$out" email_jobs_found)"
    if [ -z "$found" ]; then
        fail "step 2: dry run printed no RESULT line"
        return 1
    fi
    say "dry run: $found email job(s) would move"
    if [ "$found" = "0" ]; then
        pass "step 2: nothing to move"
        return 0
    fi
    out="$(mg requeue_email_jobs --confirm 2>&1)" || { show "$out"; fail "step 2: move failed"; return 1; }
    show "$out"
    moved="$(field "$out" moved)"
    failed="$(field "$out" failed)"
    case "$moved" in
        ''|*[!0-9]*) ;;
        *) JOBS_MOVED="$moved" ;;
    esac
    if [ "$moved" = "$found" ] && [ "$failed" = "0" ]; then
        pass "step 2: moved $moved of $found, failed 0"
        return 0
    fi
    fail "step 2: moved=$moved found=$found failed=$failed (jobs not moved are still on default)"
    return 1
}

step3() {
    say "step 3: email worker unit"
    install_unit eusam-rq-email-worker.service || { fail "step 3: install failed"; return 1; }
    $SUDO $SYSTEMCTL daemon-reload || { fail "step 3: daemon-reload failed"; return 1; }
    if [ "$SES_PRODUCTION_READY" = "yes" ]; then
        local was_active=0
        if is_active "$EMAIL_UNIT"; then was_active=1; fi
        $SUDO $SYSTEMCTL enable --now "$EMAIL_UNIT" || { fail "step 3: could not start $EMAIL_UNIT"; return 1; }
        if [ "$was_active" = "0" ]; then EMAIL_STARTED_BY_RUN=1; fi
        sleep "$WAIT_SECS"
        if is_active "$EMAIL_UNIT"; then
            pass "step 3: $EMAIL_UNIT enabled and running (SES_PRODUCTION_READY=yes). It sends the moved completion emails now."
            return 0
        fi
        fail "step 3: $EMAIL_UNIT is not active after start (see: sudo journalctl -u $EMAIL_UNIT -n 50)"
        return 1
    fi
    if is_active "$EMAIL_UNIT"; then
        $SUDO $SYSTEMCTL stop "$EMAIL_UNIT" || { fail "step 3: $EMAIL_UNIT is running and could not be stopped"; return 1; }
        EMAIL_STOPPED_BY_RUN=1
        say "$EMAIL_UNIT was running while SES_PRODUCTION_READY is not yes. It is now stopped."
    fi
    pass "step 3: unit installed, NOT started (SES_PRODUCTION_READY is not yes). Email jobs wait in Redis."
}

step4() {
    say "step 4: default worker serves only non-email queues"
    local lines
    check_exec() {
        lines="$($SYSTEMCTL cat "$SERVE_UNIT" 2>/dev/null | grep -E '^ExecStart=.+')"
        printf '%s\n' "$lines" | grep -q 'rqworker default' || return 1
        printf '%s\n' "$lines" | grep -q 'email' && return 1
        return 0
    }
    if check_exec; then
        say "$SERVE_UNIT runs rqworker default only"
    else
        say "$SERVE_UNIT does not match the repo unit, installing the repo copy"
        install_unit eusam-rq-worker.service || { fail "step 4: install failed"; return 1; }
        $SUDO $SYSTEMCTL daemon-reload || { fail "step 4: daemon-reload failed"; return 1; }
        if ! check_exec; then
            fail "step 4: $SERVE_UNIT still serves more than default (a drop-in may set ExecStart; check: systemctl cat $SERVE_UNIT)"
            return 1
        fi
    fi
    if [ "$START_DEFAULT_WORKER" != "yes" ]; then
        # Fresh report: JOBS_LINES from step 1 is stale after step 2 moved the email jobs.
        local fresh
        if fresh="$(mg rq_queue_report 2>&1)"; then
            say "waiting jobs on the default queue (fresh report, after the move):"
            printf '%s\n' "$fresh" | grep -E '^JOBS\|.*queue=default' | sed 's/^/SUMMARY|   /'
        else
            say "could not read a fresh queue report. Run: mg rq_queue_report (the step 1 list is out of date after the move)"
        fi
        STOPPED_AT_GATE=1
        say "set START_DEFAULT_WORKER=yes to start; translate_course jobs may spend AI credits"
        return 0
    fi
    local was_active=1
    if [ "$SERVE_STOPPED_BY_RUN" = "0" ] && ! is_active "$SERVE_UNIT"; then was_active=0; fi
    $SUDO $SYSTEMCTL daemon-reload || { fail "step 4: daemon-reload failed"; return 1; }
    $SUDO $SYSTEMCTL enable "$SERVE_UNIT" || { fail "step 4: could not enable $SERVE_UNIT"; return 1; }
    $SUDO $SYSTEMCTL restart "$SERVE_UNIT" || { fail "step 4: could not restart $SERVE_UNIT"; return 1; }
    if [ "$was_active" = "0" ]; then SERVE_STARTED_BY_RUN=1; else SERVE_RESTARTED_BY_RUN=1; fi
    sleep "$WAIT_SECS"
    if is_active "$SERVE_UNIT"; then
        pass "step 4: $SERVE_UNIT running, queue default only"
        return 0
    fi
    fail "step 4: $SERVE_UNIT is not active after start (see: sudo journalctl -u $SERVE_UNIT -n 50)"
    return 1
}

step5() {
    say "step 5: email monitor timer (it may email the owner one alert per hour)"
    install_unit eusam-email-monitor.service || { fail "step 5: install failed"; return 1; }
    install_unit eusam-email-monitor.timer || { fail "step 5: install failed"; return 1; }
    $SUDO $SYSTEMCTL daemon-reload || { fail "step 5: daemon-reload failed"; return 1; }
    local was_enabled=0
    if $SYSTEMCTL is-enabled --quiet "$TIMER"; then was_enabled=1; fi
    $SUDO $SYSTEMCTL enable --now "$TIMER" || { fail "step 5: could not enable $TIMER"; return 1; }
    if [ "$was_enabled" = "0" ]; then TIMER_ENABLED_BY_RUN=1; fi
    if $SYSTEMCTL is-enabled --quiet "$TIMER" && is_active "$TIMER"; then
        pass "step 5: $TIMER enabled and active"
        return 0
    fi
    fail "step 5: $TIMER is not enabled and active"
    return 1
}

step6() {
    say "step 6: queue report after"
    local out found
    out="$(mg rq_queue_report 2>&1)" || { show "$out"; fail "step 6: rq_queue_report failed"; return 1; }
    show "$out"
    printf '%s\n' "$out" > "$BACKUP_DIR/rq_queue_report-after.$STAMP.txt"
    out="$(mg requeue_email_jobs 2>&1)" || { show "$out"; fail "step 6: recheck failed"; return 1; }
    found="$(field "$out" email_jobs_found)"
    if [ "$found" = "0" ]; then
        pass "step 6: no email job left on default. Report: $BACKUP_DIR/rq_queue_report-after.$STAMP.txt"
        return 0
    fi
    fail "step 6: $found email job(s) still on default"
    return 1
}

step7() {
    say "step 7: resend_critical_emails DRY RUN (counts only, nothing is sent)"
    local out
    out="$(mg resend_critical_emails 2>&1)" || { show "$out"; fail "step 7: dry run failed"; return 1; }
    if ! printf '%s\n' "$out" | grep -q '^MODE|DRY-RUN'; then
        show "$out"
        fail "step 7: output is not marked DRY-RUN, stopping"
        return 1
    fi
    printf '%s\n' "$out" | grep -E '^(TYPE[|]course_completion|pre_gate_included|oldest_completion_included)' | while IFS= read -r line; do
        say "resend dry run: $line"
    done
    pass "step 7: dry run counts printed above. Nothing was sent."
}

STOPPED_AT_GATE=0

run() {
    step0 || return 1
    step1 || return 1
    step2 || return 1
    step3 || return 1
    step4 || return 1
    if [ "$STOPPED_AT_GATE" = "1" ]; then return 0; fi
    step5 || return 1
    step6 || return 1
    step7 || return 1
    return 0
}

if run; then
    if [ "$STOPPED_AT_GATE" = "1" ]; then
        say "STOPPED AT STEP 4 (not a failure). Steps 5 to 7 did not run. Run again with START_DEFAULT_WORKER=yes."
        if [ "$SERVE_STOPPED_BY_RUN" = "1" ]; then
            say "$SERVE_UNIT was stopped by this run and stays stopped until then."
        fi
    else
        say "DONE. Email worker: $(if is_active "$EMAIL_UNIT"; then echo running; else echo stopped; fi). Run again with SES_PRODUCTION_READY=yes once SES has production access."
    fi
else
    say "STOPPED. Read the FAIL line above and run the UNDO lines if you want to go back."
fi
