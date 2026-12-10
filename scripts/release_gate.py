#!/usr/bin/env python3
"""P09-S2-T01 and P00-S2-T01: Trivy, Semgrep and Gitleaks release gate.

Reads JSON reports saved by whoever ran the tools. Makes no network call, writes
nothing, and prints rule ids, package names and file:line only (never secret text).

  python3 scripts/release_gate.py --trivy trivy.json --semgrep semgrep.json --gitleaks gl.json
  python3 scripts/release_gate.py --trivy trivy.json --allowlist scripts/audit-allowlist.json

Rules (docs/kiro-pack/AUDIT.md Appendix B, release gate):
- Trivy: HIGH or CRITICAL vulnerability, misconfiguration or secret fails.
- Semgrep: severity ERROR fails.
- Gitleaks: any finding fails.
- A finding passes only if its id is on the allow-list (same file and format as
  scripts/audit_gate.py). Put the ADR number in the entry's reason.
- Fails closed: a tool whose report is not given is printed as NOT-TESTED and the
  exit code is 1. Pass --allow-missing to accept a missing tool (it stays printed
  as NOT-TESTED). With no report at all the exit code is 2.

Exit codes: 0 pass, 1 findings or a tool not tested, 2 bad input.
"""
import argparse
import importlib.util
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("audit_gate", HERE / "audit_gate.py")
audit_gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(audit_gate)  # reuse load_json, load_allowlist, InputError

TRIVY_FAIL = {"HIGH", "CRITICAL"}


def trivy_findings(report):
    out = []
    for result in (report.get("Results") if isinstance(report, dict) else None) or []:
        target = result.get("Target", "?")
        for v in result.get("Vulnerabilities") or []:
            if v.get("Severity") in TRIVY_FAIL:
                out.append((f"trivy:{v.get('PkgName', '?')}", v.get("VulnerabilityID", ""), target))
        for m in result.get("Misconfigurations") or []:
            if m.get("Severity") in TRIVY_FAIL:
                out.append((f"trivy:{target}", m.get("ID", ""), target))
        for s in result.get("Secrets") or []:
            if s.get("Severity") in TRIVY_FAIL:
                out.append((f"trivy-secret:{target}", s.get("RuleID", ""), f"{target}:{s.get('StartLine', '?')}"))
    return out


def semgrep_findings(report):
    out = []
    for r in (report.get("results") if isinstance(report, dict) else None) or []:
        if (r.get("extra") or {}).get("severity") == "ERROR":
            where = f"{r.get('path', '?')}:{(r.get('start') or {}).get('line', '?')}"
            out.append((f"semgrep:{r.get('check_id', '?')}", r.get("check_id", ""), where))
    return out


def gitleaks_findings(report):
    out = []
    for r in report if isinstance(report, list) else []:
        where = f"{r.get('File', '?')}:{r.get('StartLine', '?')}"
        out.append((f"gitleaks:{r.get('RuleID', '?')}", r.get("RuleID", ""), where))  # never r['Secret']
    return out


def evaluate(findings, allowed):
    """Return findings whose label or id is not allowed."""
    return [f for f in findings if f[0].upper() not in allowed and f[1].upper() not in allowed]


def main(argv=None, today=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--trivy", help="trivy fs --format json report")
    p.add_argument("--semgrep", help="semgrep --json report")
    p.add_argument("--gitleaks", help="gitleaks --report-format json report")
    p.add_argument("--allow-missing", action="store_true", help="do not fail when a tool has no report")
    p.add_argument("--allowlist", default=str(HERE / "audit-allowlist.json"))
    args = p.parse_args(argv)
    sources = (("trivy", args.trivy, trivy_findings), ("semgrep", args.semgrep, semgrep_findings),
               ("gitleaks", args.gitleaks, gitleaks_findings))
    if not any(path for _, path, _ in sources):
        print("give at least one of --trivy, --semgrep, --gitleaks", file=sys.stderr)
        return 2
    try:
        allowed = audit_gate.load_allowlist(args.allowlist, today or date.today())
        results = {}
        for name, path, fn in sources:
            results[name] = fn(audit_gate.load_json(path)) if path else None
    except audit_gate.InputError as exc:
        print(f"release gate input error: {exc}", file=sys.stderr)
        return 2
    failed = False
    for name, found in results.items():
        if found is None:
            print(f"{name}: NOT-TESTED (no report given)" + ("" if args.allow_missing else " -> FAIL"))
            failed = failed or not args.allow_missing
            continue
        bad = evaluate(found, allowed)
        failed = failed or bool(bad)
        for label, ident, where in bad:
            print(f"FAIL {label} {ident} {where}".rstrip())
        print(f"{name}: {'FAIL' if bad else 'PASS'} ({len(found)} finding(s), {len(bad)} not allowed)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
