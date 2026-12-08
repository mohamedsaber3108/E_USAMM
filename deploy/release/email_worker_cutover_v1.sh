#!/bin/bash
# Email worker cutover v1. Owner-run on the live server as ubuntu (sudo needed).
# Run AFTER the release-11 code is deployed (the manage.py commands below must exist).
# Usage:  bash deploy/release/email_worker_cutover_v1.sh
#         SES_PRODUCTION_READY=yes bash deploy/release/email_worker_cutover_v1.sh   (starts the email worker)
# Steps: 1 queue report before, 2 move email jobs (dry run, then real), 3 install the email
# worker unit (stays stopped unless SES_PRODUCTION_READY=yes), 4 check the default worker
# serves only non-email queues and start it, 5 install and enable the email monitor timer,
# 6 queue report after, 7 resend dry run (counts only, nothing is ever sent).
# Prints SUMMARY| lines (PASS or FAIL per step). On FAIL it stops and prints the undo.
# Safe to run twice. Unit files that change are copied to $HOME/eusam-backups first.
# No secrets are read or printed. Never calls exit.

REPO="${REPO:-/home/ubuntu/.openclaw/workspace-architect/E-USAM}"
BACKEND="$REPO/backend"
PY="$BACKEND/.venv/bin/python"
UNIT_DIR="${UNIT_DIR:-/etc/systemd/system}"
SUDO="${SUDO-sudo}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
WAIT_SECS="${WAIT_SECS:-3}"
ENV_FILES="${ENV_FILES:-/etc/eusam/ai-vault.env $BACKEND/.env}"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP_DIR="${BACKUP_DIR:-$HOME/eusam-backups}"
SERVE_UNIT="eusam-rq-worker"
EMAIL_UNIT="eusam-rq-email-worker"
TIMER="eusam-email-monitor.timer"

say() { echo "SUMMARY| $*"; }
pass() { say "PASS $*"; }

fail() {
    say "FAIL $*"
    say "UNDO (stops what this script started; moved jobs stay safe on the email queue):"
    say "  sudo systemctl disable --now $TIMER"
    say "  sudo systemctl disable --now $EMAIL_UNIT"
    say "  sudo systemctl stop $SERVE_UNIT"
    say "  Old unit files, if any were replaced: $BACKUP_DIR/*.$STAMP"
    return 1
}

# Run a manage.py command with the same env files the services read.
mg() {
    (
        set -a
        for f in $ENV_FILES; do
            if [ -r "$f" ]; then . "$f"; fi
        done
        set +a
        cd "$BACKEND" && DJANGO_SETTINGS_MODULE=config.settings.production "$PY" manage.py "$@"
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
    fi
    $SUDO cp "$src" "$dst" || { say "could not copy $name"; return 1; }
    say "unit $name installed"
    return 0
}

is_active() { $SYSTEMCTL is-active --quiet "$1"; }

step0() {
    say "step 0: checks and backup folder"
    if [ ! -x "$PY" ]; then
        fail "step 0: venv python not found at $PY"
        return 1
    fi
    mkdir -p "$BACKUP_DIR" || { fail "step 0: cannot make $BACKUP_DIR"; return 1; }
    local f
    for f in eusam-rq-email-worker.service eusam-rq-worker.service eusam-email-monitor.service eusam-email-monitor.timer; do
        if [ ! -f "$REPO/deploy/systemd/$f" ]; then
            fail "step 0: $REPO/deploy/systemd/$f is missing (deploy release 11 first)"
            return 1
        fi
    done
    pass "step 0: backup folder $BACKUP_DIR, repo unit files present"
}

step1() {
    say "step 1: queue report before"
    local out
    out="$(mg rq_queue_report 2>&1)" || { show "$out"; fail "step 1: rq_queue_report failed (is release 11 deployed? is Redis up?)"; return 1; }
    show "$out"
    printf '%s\n' "$out" > "$BACKUP_DIR/rq_queue_report-before.$STAMP.txt"
    pass "step 1: report saved to $BACKUP_DIR/rq_queue_report-before.$STAMP.txt"
}

step2() {
    say "step 2: move email jobs from default to email"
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
        $SUDO $SYSTEMCTL enable --now "$EMAIL_UNIT" || { fail "step 3: could not start $EMAIL_UNIT"; return 1; }
        sleep "$WAIT_SECS"
        if is_active "$EMAIL_UNIT"; then
            pass "step 3: $EMAIL_UNIT enabled and running (SES_PRODUCTION_READY=yes)"
            return 0
        fi
        fail "step 3: $EMAIL_UNIT is not active after start (see: sudo journalctl -u $EMAIL_UNIT -n 50)"
        return 1
    fi
    if is_active "$EMAIL_UNIT"; then
        say "info: $EMAIL_UNIT is already running, left as it is"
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
    $SUDO $SYSTEMCTL enable --now "$SERVE_UNIT" || { fail "step 4: could not start $SERVE_UNIT"; return 1; }
    sleep "$WAIT_SECS"
    if is_active "$SERVE_UNIT"; then
        pass "step 4: $SERVE_UNIT running, queue default only"
        return 0
    fi
    fail "step 4: $SERVE_UNIT is not active after start (see: sudo journalctl -u $SERVE_UNIT -n 50)"
    return 1
}

step5() {
    say "step 5: email monitor timer"
    install_unit eusam-email-monitor.service || { fail "step 5: install failed"; return 1; }
    install_unit eusam-email-monitor.timer || { fail "step 5: install failed"; return 1; }
    $SUDO $SYSTEMCTL daemon-reload || { fail "step 5: daemon-reload failed"; return 1; }
    $SUDO $SYSTEMCTL enable --now "$TIMER" || { fail "step 5: could not enable $TIMER"; return 1; }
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

run() {
    step0 || return 1
    step1 || return 1
    step2 || return 1
    step3 || return 1
    step4 || return 1
    step5 || return 1
    step6 || return 1
    step7 || return 1
    return 0
}

if run; then
    say "DONE. Email worker: $(if is_active "$EMAIL_UNIT"; then echo running; else echo stopped; fi). Run again with SES_PRODUCTION_READY=yes once SES has production access."
else
    say "STOPPED. Read the FAIL line above and run the UNDO lines if you want to go back."
fi
