# OWNER ACTIONS (the one list)

Date: 2026-12-08. Main: `ba58650`. Written from: owner order of 2026-12-08, `docs/decisions/NEXT-PHASES-AUDIT-AND-PLAN.md` (open decisions O1 to O25), `docs/decisions/ALL-SLICES-PLAN.md`, `docs/PROGRESS.md` (blocked items), `docs/closeout/REMAINING.md`, `docs/decisions/P13A-SLICE1-PLAN.md` (OI-1 to OI-17), `deploy/release/email_worker_cutover_v1.sh`, `docs/runbooks/staging.md`, and the disk report `DISK-CLEANUP-2026-12-08.md`.

Rules of this file:
- It is the only place where something waits for the owner. Agents never wait for the owner. Each row has a default or a free part that the Lead builds meanwhile.
- No secret value is written here, or may be pasted in chat. Secrets go to the server environment or the secret store only. Names only.
- Order: top is first. P1 = blocks a live feature or is a safety risk. P2 = blocks a later wave. P3 = decision with a default already taken ("default taken, owner may change").
- Not checked: no server, AWS console, DNS or GitHub was read for this file. Facts about live come from the plan files. Where a fact is unknown the row says "OWNER: check".

## Summary table

| ID | Item | Prio | Time | Blocks |
|---|---|---|---|---|
| OA-01 | SES DKIM for usamif.com | P1 | 20 min + DNS wait | OA-02, all email |
| OA-02 | SES production access request | P1 | 10 min + AWS wait (about 1 day) | OA-11 |
| OA-03 | Rotate old secrets (old AWS key ending 7LON and 2 others) | P1 | 20 min | safety |
| OA-04 | Agents machine disk 60 to 120 GB | P1 | 15 min | builds, tests |
| OA-05 | Test accounts for 5 roles | P1 | 15 min | Playwright, gates |
| OA-06 | Staging host decision and cost | P1 | 10 min decide, 1 hour build | P12-S2, migration tests |
| OA-07 | AI master key and AI vault on live (key DONE 2026-12-09) | P1 | done | AI vault, P18 |
| OA-08 | Admin MFA: enrol 3 accounts, then `ADMIN_MFA_REQUIRED` on | P1 | 30 min | P26, vault writes |
| OA-33 | Rotate secrets shown in chat 2026-12-09 (AWS key ending JKLB, `SECRET_KEY`, Postgres password) | P1 | 40 min | safety |
| OA-34 | AI safety floor: raise `AI_DAILY_CALL_MAX` / `AI_USER_DAILY_CALL_MAX` (1500 / 50) | P2 | 5 min | AI use above the floor |
| OA-35 | AI feature flags stay OFF until Budgets & Limits is live (release 15) | P2 | 5 min on first visit | decks AI builder, Masar AI, AI grading |
| OA-36 | Live classroom (RQ-064, PR 396): approve Django Channels + ASGI server | P2 | 10 min | live classroom |
| OA-37 | Before release 15: every superuser needs `is_staff=True` (PR 395) | P1 | 5 min | release 15 deploy |
| OA-38 | Assignments before flag ON: private `MEDIA_ROOT`, nginx, upload limit | P2 | 15 min | assignments flag |
| OA-39 | Cohort automations before flag ON: SES production access, batch guard fix | P2 | after OA-01/02 | cohort automations flag |
| OA-09 | `START_DEFAULT_WORKER=yes` (AI credits for 2 translate_course jobs) | P2 | 2 min | queued translate jobs |
| OA-10 | Consent and unsubscribe wording EN/AR | P2 | 30 min | marketing mail |
| OA-11 | `SES_PRODUCTION_READY=yes` | P2 | 5 min | email worker |
| OA-12 | `EMAIL_UNSUBSCRIBE_LIVE` | P2 | 5 min | marketing mail |
| OA-13 | Google Workspace service-account delegation (P20 JSON mailbox) | P2 | 30 min | P20-A2-T4 |
| OA-14 | Gmail read scope re-consent (`gmail.modify`) | P2 | 10 min | P20-A4 inbox (W5) |
| OA-15 | Mastercard sandbox and live inputs | P2 | 30 min | P07-S2-T12, payments |
| OA-16 | Privacy and legal text for presence tracking (P20-A1-T11) | P2 | 30 min | live tracking flag |
| OA-17 | Career goals: review and publish (8 inactive) | P2 | 30 min | careers pages |
| OA-18 | Pricing inputs OI-1 to OI-16 (P13A) | P2 | 2 hours | P13A-S2, P13B, P13C |
| OA-19 | Masar crisis and legal wording, escalation categories (O3) | P3 | 30 min | P22-A3-T2 |
| OA-20 | Arabic certificate font (O6) | P3 | 15 min | P19-A9-T4, P10-S2-T03 |
| OA-21 | Named reviewer for migrated simulations (O20) | P3 | 10 min | P25-A4-T4, T5 |
| OA-22 | Three pilot courses for P23 (O15) | P3 | 10 min | P23-GATE |
| OA-23 | 20 golden Masar questions (O22) | P3 | 30 min | P22-A5-T2 |
| OA-24 | AI budgets for W3 AI tasks (O23) | P3 | 10 min | P21-A7, P23-A4, P25-A4, P26 |
| OA-25 | PDPL legal review for marketing mail (O24) | P3 | outside time | P20-A3, P24-A3-T5 |
| OA-26 | Promo stacking rule (O8) | P3 | 5 min | P24-A4-T6 |
| OA-27 | Upload limits and private storage (O7) | P3 | 5 min | P19-A7-T2 |
| OA-28 | Live values of flags to read (O25) | P3 | 5 min | P20-A2-T1 merge, pilot |
| OA-29 | Real Playwright and sandbox targets that need staging | P3 | with OA-06 | P09-S2-T03 and others |
| OA-30 | Decisions that already have a default (O9 to O19) | P3 | read once | none |
| OA-31 | Optional: AI providers, Polly voice, runner host, other spend | P3 | per item | P18-S2-T33 to T35, P17-S2-T12, P14-S2-T01 |
| OA-32 | After each release: browser login check | P3 | 5 min | none |

Count: 39 rows (OA-33 added 2026-12-09; OA-34 to OA-39 added 2026-12-10). Rows that block live work today: OA-01 to OA-06, OA-08 and OA-33 (OA-07 is done). OA-37 blocks release 15. Everything else has a default or a free part built first.

---

## OA-01 SES DKIM for usamif.com (P1)

Blocked: email from the platform cannot be signed. SES will not leave sandbox without a verified identity. Workers wait in Redis.
Steps (owner):
1. AWS console, region eu-north-1 (Stockholm). Open Amazon SES, then Configuration, then Identities.
2. Pick the identity `usamif.com`. If it does not exist: Create identity, Domain, enter `usamif.com`, tick Easy DKIM, RSA_2048_BIT, Create.
3. On the identity page, tab "Authentication", copy the 3 DKIM CNAME records (name and value each).
4. Hostinger hPanel, Domains, `usamif.com`, DNS / Nameservers, DNS records. Add 3 records of type CNAME. Name = the first part shown by SES (the long token, without `.usamif.com`). Value = the matching `*.dkim.amazonses.com` value. TTL 3600 (or default).
5. Back in SES, wait until "DKIM configuration" says Successful (a few minutes to 72 hours).
6. Optional: set a custom MAIL FROM domain (`mail.usamif.com`) with its MX and TXT records for SPF alignment.
Check: SES shows identity status "Verified" and DKIM "Successful".
Lead right after: sets the sending identity name in the env file names list, runs the DNS checker (P20-A2-T6) and the email test send.
Time: 20 min, then DNS wait.

## OA-02 SES production access request (P1)

Blocked: SES sandbox only sends to verified addresses and has a low daily cap.
Steps (owner):
1. AWS console, region eu-north-1, SES, Account dashboard, "Request production access". Needs OA-01 done first.
2. Mail type: Transactional (and Marketing only after OA-10, OA-12).
3. Website URL: `https://edu.usamif.com` (OWNER: check the live site name).
4. Paste this text (edit the numbers if wrong):

```
USAM (usamif.com) is an online learning platform. We send transactional mail only at first: account confirmation, password reset, course completion, certificate and payment receipts, and learning reminders that each user can switch off.
Recipients are users who registered on our site and gave their address themselves. We do not buy or rent lists.
Bounces and complaints: we process SES bounce and complaint notifications and stop sending to an address after a hard bounce or a complaint. Every non-essential mail has a one-click unsubscribe link and a List-Unsubscribe header.
Expected volume: about 2,000 mails a day at first, peak 10,000 a day. Sending rate: under 10 mails a second.
Sender domain usamif.com is verified with DKIM.
```

5. Submit. AWS usually answers in about 24 hours. If AWS asks questions, answer in the same case.
Check: SES account dashboard shows "Production access granted".
Lead right after: runs `deploy/release/email_worker_cutover_v1.sh` with `SES_PRODUCTION_READY=yes` (OA-11).
Time: 10 min plus AWS wait.

## OA-03 Rotate old secrets (P1, safety)

Blocked: old keys were in old docs and git history (PR 92 redacted the text only). They stay valid until rotated.
Steps (owner):
1. AWS console, IAM, Users (or Security credentials of the user), find the access key whose id ends in `7LON`. Click Make inactive. Wait one day for any break. Then Delete.
2. On the live server: the key is still set in `~/.aws/credentials` and in an `export` line in `~/.bashrc`. Edit both files and remove the old key lines (names only matter: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`). Log out and in again.
3. Create a new key only if the server still needs one (Bedrock). Better: OA-31 later moves Bedrock to an IAM role (P18-S2-A17). Put a new key only in the server env file, never in chat.
4. Two other old secrets named in `docs/PROGRESS.md` item 4 (OWNER: check which two): rotate each at its provider and put the new value only in the server `.env`.
5. Run a leak check: `git -C <repo> log -S` is not needed. Lead greps the tree for the variable names and reports names only.
Undo: Make active again in IAM (before delete).
Time: 20 min.
Lead right after: confirms the app still reaches Bedrock, records the date here.

## OA-04 Agents machine disk 60 to 120 GB (P1)

Blocked: root volume 60G is near full. Facts are in `/home/ec2-user/projects/usam-ops-status/outputs/eusam/reports/DISK-CLEANUP-2026-12-08.md` section 4. The instance role cannot read volumes.
Steps (owner):
1. Region eu-north-1. EC2, Instances, pick the agents machine (id is in the disk report), Storage tab, click the volume id.
2. Actions, Create snapshot (undo point). Wait until it is "completed".
3. Actions, Modify volume, size 120, Modify. Wait until state is "optimizing" or "completed".
4. On the machine run these four commands, one at a time: `lsblk`, then `sudo growpart /dev/nvme0n1 1`, then `sudo xfs_growfs -d /`, then `df -h /`. (XFS, so not resize2fs.) If `growpart` is missing: `sudo dnf install -y cloud-utils-growpart`.
Check: `df -h /` shows about 120G.
Cost: about 5 USD a month extra (gp3, estimate). Undo: a volume cannot shrink; restore from the snapshot.
Time: 15 min.
Lead right after: re-runs the weekly cleanup log check.

## OA-05 Test accounts for 5 roles (P1)

Blocked: Playwright role matrix (P18-S2-T41), P19-A13-T3, P09-S2-T04 and every gate that needs a login.
Steps (owner):
1. In the admin users page create 5 accounts with real inboxes you control (plus-addresses work): Free learner, Plus learner, Pro learner, Org learner, Super Admin (use a second one, not your own).
2. Give each its package through the admin (Users, the user, Grant package). Enrol the Super Admin test account in staff MFA (OA-08).
3. Put the 5 emails and passwords into the server env file as `E2E_FREE_EMAIL`, `E2E_FREE_PASSWORD`, `E2E_PLUS_EMAIL`, `E2E_PLUS_PASSWORD`, `E2E_PRO_EMAIL`, `E2E_PRO_PASSWORD`, `E2E_ORG_EMAIL`, `E2E_ORG_PASSWORD`, `E2E_ADMIN_EMAIL`, `E2E_ADMIN_PASSWORD` (names are the proposal; Lead may rename and will tell you). Never send values in chat.
4. Never use these accounts for real payments.
Lead right after: wires the names into the Playwright config and runs the smoke.
Time: 15 min.

## OA-06 Staging host decision and cost (P1)

Blocked: P12-S2-T01 and everything after it (Playwright on staging, ZAP, rollback rehearsal, safe constraint-swap tests for P19-A1-T1). Creating a server spends money outside approved accounts (hard stop 5). Runbook: `docs/runbooks/staging.md`. ADR: `docs/decisions/ADR-T1-001-staging-host-waits-for-owner.md`.
Decision needed (owner picks one):
- A. New small EC2 in eu-north-1 (about t3.medium, 40 GB gp3). Cost: roughly 30 to 40 USD a month if left on; less if stopped outside work hours (OWNER: check current price page).
- B. Use the agents machine as staging with a separate Postgres container. No new cost, but memory is tight. Not recommended.
- C. Skip staging: all non-additive migrations tested only on a restored dump in a throwaway container (current rule). Cost 0, no real browser tests.
Recommended: A, stopped when idle.
Steps (owner, for A): EC2, Launch instance, Ubuntu or Amazon Linux like live, key pair, security group with SSH from your IP only and 80/443. Tell the Lead the host name. Then run the runbook section 1 and 2 with the Lead.
Lead right after: follows `docs/runbooks/staging.md` sections 2 to 6, restores a dump (section 3; OWNER decision on scrubbing learner contacts), sets all flags off.
Time: 10 min decide, about 1 hour build.

## OA-07 AI master key and AI vault on live (P1)

STATUS 2026-12-09: DONE for the key. `AI_CREDENTIALS_MASTER_KEY` is set on live (release-20261213-13 is live). Keep your offline copy. `AI_VAULT_ENABLED` still waits for OA-08. The steps below are kept as history.

Blocked: P18 vault use (`AI_VAULT_ENABLED`), P18-S2-A01, A04, A05.
Steps (owner, on the live server, in a terminal you control):
1. Generate the key with the project command in the deploy sheet (Lead sends the exact command; the key is generated on the server and never printed to chat).
2. Put it in the server env file as `AI_CREDENTIALS_MASTER_KEY`. Keep an offline copy in your password manager. If the key is lost, vault rows cannot be read.
3. Restart the backend service.
Check: `check_ai_vault` (P18-S2-T02) says PASS and prints counts only.
Undo: remove the variable; vault stays off.
Time: 15 min.
Lead right after: sets `AI_VAULT_ENABLED` only after OA-08 is done (step-up must work first).

## OA-08 `ADMIN_MFA_REQUIRED` on (P1)

UPDATE 2026-12-09 (release 13 is live; the step-up MFA code and the enrol page are live; flag is still off). `mfa_pending_staff` lists 3 staff accounts with no MFA, all superusers:
- `admin@usam.com`
- `msaber@usamif.com`
- `admin@usamif.com`

Owner steps, for each of the 3 accounts:
1. Sign in as that account and open `https://edu.usamif.com/admin/staff-mfa`.
2. Scan the QR code in an authenticator app, enter the 6-digit code.
3. Save the recovery codes offline (shown once).
After all 3 are enrolled, tell the Lead. The Lead re-reads `mfa_readiness` (must be 100%) and then prepares the `ADMIN_MFA_REQUIRED` switch in a deploy block. Do not set it yourself before that. The older steps below stay as history; the page in step 1 below is now `/admin/staff-mfa`.

Blocked: P26-A0-T3, then P26-A1-T4/T6, P26-A2-T3, vault writes. Never turn it on before P26-A0-T2 is live (with the stub in place every vault write is refused). Current state: MFA code is live, flag is off (P06 T10).
Steps (owner):
1. After the Lead says P26-A0-T1 is live: sign in to the admin, open `/admin/security`, enrol your TOTP app, store the recovery codes offline. Every other staff and admin does the same.
2. Run the readiness command or page the Lead names (`mfa_readiness`). It must say 100% of staff enrolled.
3. After the Lead says P26-A0-T2 is live: set `ADMIN_MFA_REQUIRED=true` in the server env file in the deploy block the Lead sends, restart.
4. Test: log out, log in, do one vault write.
Undo: set the variable back to false and restart. Keep one break-glass path (the deploy block explains it).
Time: 30 min.

## OA-09 `START_DEFAULT_WORKER=yes` (P2)

Blocked: two waiting `translate_course` jobs in the default queue. They may spend AI credits.
Steps (owner): decide yes or no. If yes, in the deploy block that runs `deploy/release/email_worker_cutover_v1.sh` set `START_DEFAULT_WORKER=yes` for that run. If no, leave it. Optionally check the AI budget first (OA-24).
Undo: `sudo systemctl stop eusam-rq-worker`.
Time: 2 min.

## OA-10 Consent and unsubscribe wording EN/AR (P2)

Blocked: any marketing or reminder mail with unsubscribe text (P20-A3-T3, P24-A3-T5, P07-S2-T31). Source: notes of PR 335.
Steps (owner): read the proposed footer, consent checkbox text and unsubscribe page text in PR 335 (EN and AR). Edit or approve. Send the final text to the Lead as a message. Agents never write first-time legal text (hard stop 4).
Default taken, owner may change: the plain neutral text in PR 335.
Time: 30 min.

## OA-11 `SES_PRODUCTION_READY=yes` (P2)

Blocked on OA-02. When AWS grants production access, set `SES_PRODUCTION_READY=yes` for the next run of `deploy/release/email_worker_cutover_v1.sh`. The email worker then starts and sends the waiting completion mails.
Steps (owner): paste the deploy block the Lead sends, with the variable set. Check: email worker unit is active.
Undo: `sudo systemctl stop` the email unit named by the script.
Time: 5 min.

## OA-12 `EMAIL_UNSUBSCRIBE_LIVE` (P2)

STATUS 2026-12-09: the flag is ON live (with `PEOPLE_IMPORT_ENABLED` and `MAILBOX_ADMIN_API_ENABLED`, set one at a time in `/etc/eusam/flags.env`, health 200 after each). The exact name is confirmed. OA-10 wording is still the owner's to confirm.

Blocked on OA-10 and the unsubscribe page being deployed. Turn it on in the server env file when the Lead says the endpoint and List-Unsubscribe header are live. OWNER: check the exact flag name the code uses before the switch; the Lead confirms it in the deploy block.
Time: 5 min. Undo: set false and restart.

## OA-13 Google Workspace service-account delegation (P2)

Blocked: P20-A2-T4 (JSON mailbox), P20-A2-T5.
Steps (owner, Google Workspace super admin):
1. Google Cloud console: create a project (or use one). Enable the Gmail API.
2. IAM, Service accounts, create one named for the platform. Create a JSON key and keep it offline. The key is uploaded later in the admin mailbox page, never by chat.
3. On the service account, copy the numeric "Client ID".
4. admin.google.com, Security, Access and data control, API controls, Domain-wide delegation, Add new. Paste the Client ID. Scope: `https://www.googleapis.com/auth/gmail.send` only (send-only in W1; read scope waits for OA-14).
5. Tell the Lead the mailbox address to send as.
Lead right after: tests with the Send test button.
Time: 30 min.

## OA-14 Gmail read scope re-consent (P2, W5)

Blocked: P20-A4 inbox (read, classify, drafts), P20-GATE item 3. Default taken: send-only until W5.
Steps (owner): when the Lead says P20-A4-T1 is ready, add scope `https://www.googleapis.com/auth/gmail.modify` in the delegation (OA-13 step 4) or re-run OAuth consent on the mailbox account.
Time: 10 min.

## OA-15 Mastercard sandbox and live inputs (P2, hard stop 4 for live)

Blocked: P07-S2-T12, P24-A5-T5 (275 EGP sandbox buy; default runs on the test provider), any live payment (`PAYMENTS_ENABLED` stays OFF). File: `docs/kiro-pack/06_MASTERCARD_GATEWAY_INPUTS.md`.
Steps (owner): put these names in the server env file with your values from the bank portal (never in chat or repo): `MPGS_BASE_URL_TEST`, `MPGS_MERCHANT_ID_TEST`, `MPGS_API_PASSWORD_TEST`, `MPGS_WEBHOOK_SECRET_TEST`, `MPGS_API_VERSION`, `MPGS_OPERATION`, `PAYMENT_GATEWAY_MODE=test`. The `_PROD` names are filled only at go-live. Give the bank the webhook URL the Lead prints. Tell the Lead the bank contact for the test card numbers.
Lead right after: builds the adapter, runs the sandbox E2E on staging, reports. Live mode needs your written OK after the P12 gate.
Time: 30 min.

## OA-16 Privacy and legal text for presence tracking (P2)

Blocked: P20-A1-T11 and the live-tracking flag (`ops.live_tracking`). Hard stop 4 (first-time legal text).
Steps (owner): read the draft statement the Lead puts on the P20-A1-T11 PR. Default taken: it states only the existing 400-day retention and that live presence is kept in memory for a short time and as a daily count. Approve or edit. Ask your legal reviewer if you have one.
Time: 30 min.

## OA-17 Career goals: review and publish (P2)

Blocked: the careers pages show fewer goals; 8 goals are inactive (drafts).
Steps (owner): admin, Careers, Goals. Open each of the 8 inactive goals. Check title, skills, EN and AR text. Set Active for the good ones. Tell the Lead any you want changed. AI content stays draft until you approve.
Time: 30 min.

## OA-18 Pricing inputs OI-1 to OI-16 (P2)

Blocked: P13A-S2-T01 to T09, P13B-S2-T10/T16/T17, P13C-S2-T05/T09/T13/T14, and merge of the price book file (T7). Source: `docs/decisions/P13A-SLICE1-PLAN.md` section of open inputs (PR 185).
Steps (owner): answer the 16 inputs in one message, short form. Key ones: OI-1 price book numbers (Plus 249 / 649 / 1,999 and Pro 449 / 1,199 / 3,599 are pack proposals), OI-3 quotas per package, OI-5 discount percents, OI-6 student rule, OI-8 VAT display (ask the accountant), OI-9 quarterly billing, OI-10 upgrade and downgrade, OI-11 refund window (legal), OI-12 credit expiry, OI-13 org seats, OI-14 price point cap. Others already have a default in the plan (OI-2, OI-7, OI-13, OI-17).
Time: 2 hours.
Lead right after: loads the price book, keeps new rows draft.

## OA-19 Masar crisis and legal wording (P3)

Blocked: P22-A3-T2. Default taken, owner may change: fixed neutral message plus a staff notice. Steps: send your wording for crisis, medical, legal and complaint answers and the escalation categories. Time 30 min.

## OA-20 Arabic certificate font (P3)

Blocked: P19-A9-T4, P10-S2-T03. Steps: choose the Arabic font (a licence you hold) and place the file path where the Lead names (server fonts folder). Do not copy fonts from other repos. Time 15 min.

## OA-21 Named reviewer for migrated simulations (P3)

Blocked: P25-A4-T4, T5 (30% migration gate, 47 of 156). Steps: name one human and the hours per week. Time 10 min.

## OA-22 Three pilot courses for P23 (P3)

Blocked: P23-GATE. Steps: name one cloud or software course, one marketing course and one sales course, taken from the five most-enrolled (default). Time 10 min.

## OA-23 20 golden Masar questions (P3)

Blocked: P22-A5-T2. Default: the Lead drafts 20 and you approve. Steps: read and edit the list. Time 30 min.

## OA-24 AI budgets for W3 AI tasks (P3)

Blocked: AI tasks in P21-A7, P23-A4-T2, P25-A4, P26 and P19-A3. Default: no spend outside existing accounts; budgets set in `/admin/ai-control` budgets. Steps: set a monthly cap per feature or tell the Lead the number. Time 10 min.

## OA-25 Egyptian PDPL legal review for marketing mail (P3)

Blocked: marketing sends (P20-A3, P24-A3-T5). Default: marketing sends stay held until consent records and unsubscribe exist (OA-10, OA-12). Steps: ask your legal reviewer to read the consent flow. Outside time.

## OA-26 Promo stacking rule (P3)

Blocked: P24-A4-T6. Default taken: no stacking. Steps: confirm or say another rule. Time 5 min.

## OA-27 Upload limits and private storage (P3)

Blocked: P19-A7-T2. Default taken: 10 MB, type allow-list, private storage. Steps: confirm. Time 5 min.

## OA-28 Live values of flags to read (P3)

Blocked: merge of P20-A2-T1 and the programs pilot. Steps: in the admin settings page read `PlatformSettings.email_automation_enabled` (must be OFF before the email-fix PR merges) and `PROGRAMS_ENABLED` (docs say ON). Tell the Lead both values; the Lead records them in the PR. Time 5 min.

## OA-29 Staging-only checks (P3)

Blocked with OA-06: P09-S2-T03, T04, T16, P12-S2-T03, T06, T07, P17-S2-T16, P18-S2-T41. Nothing extra to do after OA-05 and OA-06.

## OA-30 Decisions that already have a default (P3)

Default taken, owner may change. No action needed unless you disagree: O9 import row cap 2000; O10 no .xls import; O11 no self-approval, sole-owner path uses a second factor and 30-minute delay (a second approver account is preferred: create one deputy admin with `ai_agent.approve` if you can); O12 `SimulationVersion` extended; O13 Django Channels; O14 `reportlab`; O16 200 seeds in CI and 1,000 before publish; O17 156 templates, first 47; O18 `Course.is_internal`; O19 in-house simulation engines first. Source: `docs/decisions/NEXT-PHASES-AUDIT-AND-PLAN.md` section 3.

## OA-31 Optional items that spend money or choose a vendor (P3)

Each stays unbuilt until you say yes: more AI providers (P18-S2-T33 Anthropic, T34 Gemini, T35 Azure; T32 OpenAI-compatible is built first), Polly voice for narration (P17-S2-T12), code runner host (P14-S2-T01, P02-S2-T11, P14-S2-T16, P14-S2-T21), Langfuse (ADR-T3), student verification and legal review (P13A-S2-T01), price experiments (P13C-S2-T09), Bedrock IAM role (P18-S2-A17, last, after OA-03), dependency approvals one by one (P17-S2-T20, P05-S3-T19), Playwright cloud or paid scanners (none planned). Reply per item: yes or no.

## OA-32 Browser check after each deploy (P3)

After each deploy block, open the live site in a browser, log in, open one course and the admin. Tell the Lead "ok" or the page that broke. Time 5 min. A failed check starts the rollback in the block.

## OA-33 Rotate secrets shown in chat 2026-12-09 (P1, safety)

Blocked: three secrets were shown in a chat on 2026-12-09 (the owner pasted the live `backend/.env`). Treat them as leaked. Names only here; never paste values.
- AWS access key ending `JKLB` (IAM user for SES and Bedrock). This is separate from the older key ending `7LON` in OA-03.
- Django `SECRET_KEY`.
- Postgres password (`POSTGRES_PASSWORD` / `DB_PASSWORD`).

Steps for the AWS key (owner):
1. AWS console, IAM, Users, open the IAM user that owns the key ending `JKLB` (the SES/Bedrock user), tab Security credentials.
2. Create access key (use case: application running outside AWS). Keep the page open. Do not paste the new values in chat.
3. Tell the Lead "new key ready". The Lead gives you a no-echo command that writes the new key into the server env file (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`) and restarts the backend. You type the values at the hidden prompt.
4. The Lead tests Bedrock and SES (one AI call, one test mail) and reports PASS or FAIL.
5. Only after PASS: in IAM, set the old key `JKLB` to Inactive. Wait one day for any break, then Delete.
Undo: set the old key Active again (before delete) and put it back in the env file.

Steps for `SECRET_KEY` (Lead sends the exact commands): generate a new value on the server, write it to the env file, restart. Warning: this logs every user out once (all sessions and signed links made with the old key stop working). Do it at a quiet hour.

Steps for the Postgres password (Lead sends the exact commands in one deploy block): change the password in Postgres, then in the env file, then restart; the block stops at the first error and rolls the password back if health fails. Take a database backup first.

After each rotation the Lead greps the tree for the variable names (names only), confirms health 200, and records the date here. OA-03 stays open for the key ending `7LON` and the other old secrets.
Time: about 40 min.

ORDER (2026-12-10): run this after release 14 is live. Follow `OWNER-OPS-20261210.md`, sections in this order:
- A. Start the default worker (OA-09). Status: done / approved.
- B. Verify the new AWS key works (one AI call, one test mail). Only then deactivate and delete the old keys ending `7LON` and `JKLB`.
- C1. Postgres password.
- C2. `SECRET_KEY`, with `SECRET_KEY_FALLBACKS` from PR 391 set to the old value. Every user signs in again. Staff make new recovery codes. Remove the fallback after about 14 days.
- D. `ADMIN_MFA_REQUIRED` on (OA-08), after the 3 admins enrolled and made new recovery codes.

## OA-34 AI safety floor: raise the daily caps (P2)

Names: `AI_DAILY_CALL_MAX` (all users, default 1500 calls a day) and `AI_USER_DAILY_CALL_MAX` (one user, default 50 a day). `0` blocks all AI calls. Code: `backend/services/ai_budget.py`.
Where the live server reads them: `backend/config/settings/base.py` calls `load_dotenv()` with no path. It finds `backend/.env` by walking up from the settings folder, so the lines go in `backend/.env` in the live app folder. A variable already set in the service environment (for example an `EnvironmentFile` of the unit) wins over `.env`. OWNER: check the unit files do not set these names.
Steps (owner):
1. Edit the two lines in `backend/.env` (add them if missing). Numbers only.
2. Restart the services that are installed: `sudo systemctl restart eusam-backend eusam-rq-worker eusam-rq-email-worker`. Leave out any unit that does not exist (`systemctl list-unit-files` shows which).
3. Open the Budgets & Limits page (release 15). It shows the floor and alerts at 80% of it.
Undo: put the old numbers back and restart.
Time: 5 min.

## OA-35 AI feature flags stay OFF until Budgets & Limits is live (P2)

Flags: decks AI builder (RQ-043), Masar program context (RQ-068), Masar staff assistant (RQ-070), Masar tutor hints (RQ-069), AI grading. All stay OFF. They spend AI credits.
Steps (owner): after release 15 is live, open the Budgets & Limits page. On the first visit set the global safety cap (EGP). Then tell the Lead. The Lead switches the flags ON one at a time and checks each.
Undo: set the flag back to false and restart.
Time: 5 min.

## OA-36 Live classroom: approve a new dependency (P2)

Blocked: RQ-064 (PR 396) needs Django Channels and an ASGI server (the code uses a new Python package). Rule: new dependencies need the owner's approval in `DEPENDENCIES.md`, and the version must be older than 7 days.
Steps (owner): read the entry the Lead adds to `DEPENDENCIES.md` (names, versions, publish dates). Write "approved" or "no". Until then the code ships guarded and off.
Time: 10 min.

## OA-37 Every superuser needs `is_staff` before release 15 (P1)

Blocked: PR 395 (RQ-110 permissions). A superuser without `is_staff` could lose admin access.
Check (on the live server, in the app folder, prints emails only):

```
python manage.py shell -c "from django.contrib.auth import get_user_model as g; print([u.email for u in g().objects.filter(is_superuser=True, is_staff=False)])"
```

Expected: `[]`. If it lists emails: Admin, Users, open the user, tick Staff status, Save. Run the check again.
Undo: untick Staff status.
Time: 5 min.

## OA-38 Assignments before the flag goes ON (P2)

Blocked: assignments (RQ-060, PR 386). Three things on the server:
1. `MEDIA_ROOT` must be a private folder outside the web root. It is not set in `base.py` today.
2. nginx must not serve the media folder. Files go only through the permission-checked view.
3. nginx upload body size limit (`client_max_body_size`) must be set to the assignment limit.
Steps: the Lead sends the exact lines in a deploy block. Owner pastes it.
Time: 15 min.

## OA-39 Cohort automations before the flag goes ON (P2)

Blocked: cohort automations (RQ-051, PR 384) send mail.
1. SES production access is granted (OA-01, OA-02).
2. The release-batch guard fix is deployed (the Lead names the PR).
Until both are true the flag stays OFF.
Time: after OA-01 and OA-02.
