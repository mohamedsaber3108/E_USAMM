# ADR-P09-003: Backup restore drill, RPO and RTO

Status: proposal for owner approval. Date: 2026-12-05.

## Context
P09 PART B item 3. Today `AdminBackupStatusView` shows dates that a superuser types in (`BackupRecord`). It runs no backup and checks nothing. The numbers below are proposals. The real backup tool, schedule and location are not in the repo: OWNER: check them.

## Proposal
- RPO (data you may lose): 24 hours for the database at current size. Move to 1 hour only if payments go live.
- RTO (time to be back): 4 hours for a database restore on the same host.
- Drill: once per quarter, restore the latest dump into a scratch database on the same host, run `manage.py check` and a count of users, courses, orders, and compare with production counts. Record the result with the existing restore-test form.
- Stale rule already in code: backup older than 2 days or restore test older than 90 days shows `stale`.

## Decision
Keep the manual record for slice 1. A later task may add a script that does the restore and count and writes the `BackupRecord` itself. It needs disk (restore needs free space; the host is at 95-96%) so it waits for the owner to free space.

## Consequences
- The page stays honest: it shows what a person recorded.
- The owner must approve or change RPO and RTO before any text calls them a promise.
