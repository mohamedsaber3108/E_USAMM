# Release-gate profile (P00-S2-T01, P09-S2-T01)

Source: `docs/kiro-pack/AUDIT.md`, section 2.3 (profile table) and Appendix B (release gate). Run it before each release. Paste the result in the "Release gate profile (P00-S2-T01)" row of `docs/releases/RELEASE_DATE.md` (template: `docs/releases/TEMPLATE.md`).

## Steps

1. Run each tool and save its JSON to a folder outside the repo (for example `/tmp/gate`). Read-only: none of these write to the database.

| Tool | Command | Report file |
|---|---|---|
| Trivy | `trivy fs --scanners vuln,secret,misconfig --format json -o /tmp/gate/trivy.json .` | `trivy.json` |
| Semgrep | `semgrep --config=auto --json -o /tmp/gate/semgrep.json .` | `semgrep.json` |
| Gitleaks | `gitleaks detect --source . --report-format json --report-path /tmp/gate/gitleaks.json --redact` | `gitleaks.json` |
| pip-audit | `pip-audit -f json -o /tmp/gate/pip.json` (from `backend/`) | `pip.json` |
| npm audit | `npm --prefix frontend audit --json` saved to `/tmp/gate/npm.json` | `npm.json` |

2. Run the gates (existing script first, new script second):

```
python3 scripts/audit_gate.py --pip /tmp/gate/pip.json --npm /tmp/gate/npm.json
python3 scripts/release_gate.py --trivy /tmp/gate/trivy.json --semgrep /tmp/gate/semgrep.json --gitleaks /tmp/gate/gitleaks.json
python3 scripts/bundle_budget.py --help
```

3. Run the other gate inputs from Appendix B that already have scripts: `scripts/verify_production.sh`, `scripts/post_deploy_verify.sh`, `scripts/release_watch.sh`.
4. Write one line per Appendix B block item: unresolved critical vuln, access-control defect, failed critical journey, migration failure, failed backup or restore, exposed secret, unverified rollback, cost-bearing endpoint with no limit. Each is PASS, FAIL, NOT-TESTED (reason). There is no other state (AUDIT.md section 1).

## Exit codes

`release_gate.py` and `audit_gate.py`: 0 pass, 1 findings, 2 bad input. `release_gate.py` fails closed: a tool with no report prints NOT-TESTED and the exit code is 1. `--allow-missing` accepts a missing tool (it is still printed as NOT-TESTED).

## Exceptions

A finding passes only through an entry in `scripts/audit-allowlist.json` (id, reason, expires as YYYY-MM-DD). Put the ADR number in the reason. An expired entry allows nothing.

## CI step (blocked: workflow permission)

Not committed. Change for `.github/workflows/ci.yml` (a new job), to be applied by the owner:

```
  release-gate-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aquasecurity/trivy-action@master   # owner: pin to a sha
        with:
          scan-type: fs
          format: json
          output: trivy.json
      - run: pip install semgrep && semgrep --config=auto --json -o semgrep.json .
      - run: python3 scripts/release_gate.py --trivy trivy.json --semgrep semgrep.json --allow-missing   # owner: drop --allow-missing once a Gitleaks report is produced here
```

The job fails the build on a HIGH or CRITICAL finding that is not on the allow-list.
