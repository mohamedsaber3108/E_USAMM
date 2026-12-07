#!/usr/bin/env python3
"""P09-S2-T02: dependency audit gate with an allow-list.

Reads the JSON reports of `pip-audit -f json` and `npm audit --json` (saved to
files by whoever runs the audits; this script makes no network call) and exits 1
when it finds a finding that is not on the allow-list.

  python3 scripts/audit_gate.py --pip pip.json --npm npm.json
  python3 scripts/audit_gate.py --pip pip.json --allowlist scripts/audit-allowlist.json

Rules:
- pip-audit has no severity field, so every pip finding counts.
- npm findings count when severity is high or critical.
- An allow-list entry has id, reason and expires (YYYY-MM-DD). An expired entry
  does not allow anything. An entry without a reason is rejected.
- Output holds package names and advisory ids only.

Exit codes: 0 pass, 1 findings, 2 bad input.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

NPM_FAIL = {"high", "critical"}
GHSA = re.compile(r"GHSA-[0-9a-z]{4}-[0-9a-z]{4}-[0-9a-z]{4}", re.I)


class InputError(Exception):
    pass


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read {path}: {type(exc).__name__}")


def load_allowlist(path, today):
    """Return the set of allowed ids (upper case). Expired entries are skipped."""
    if not path or not Path(path).exists():
        return set()
    data = load_json(path)
    entries = data.get("allow") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise InputError("allow-list must be an object with an 'allow' list")
    allowed = set()
    for entry in entries:
        if not isinstance(entry, dict) or not entry.get("id") or not str(entry.get("reason", "")).strip():
            raise InputError("every allow-list entry needs id and reason")
        try:
            expires = date.fromisoformat(str(entry.get("expires")))
        except ValueError:
            raise InputError(f"allow-list entry {entry['id']} needs expires as YYYY-MM-DD")
        if expires >= today:
            allowed.add(str(entry["id"]).upper())
    return allowed


def pip_findings(report):
    deps = report.get("dependencies", []) if isinstance(report, dict) else report
    out = []
    for dep in deps or []:
        for vuln in dep.get("vulns", []) or []:
            ids = {str(vuln.get("id", "")).upper(), *[str(a).upper() for a in vuln.get("aliases", []) or []]}
            ids.discard("")
            out.append((f"pip:{dep.get('name', '?')}", ids, "any"))  # aliases name one vuln
    return out


def npm_findings(report):
    out = []
    for name, info in (report.get("vulnerabilities") or {}).items():
        if info.get("severity") not in NPM_FAIL:
            continue
        ids = set()
        for via in info.get("via", []) or []:
            if isinstance(via, dict):
                for m in GHSA.findall(str(via.get("url", ""))):
                    ids.add(m.upper())
        out.append((f"npm:{name}", ids, "all"))  # one package, several advisories
    return out


def evaluate(findings, allowed):
    """pip: any allowed alias passes. npm: every advisory must be allowed. The label (pip:name) also works."""
    failing = []
    for label, ids, mode in findings:
        if label.upper() in allowed:
            continue
        if ids and (ids & allowed if mode == "any" else ids <= allowed):
            continue
        failing.append((label, sorted(ids)))
    return failing


def main(argv=None, today=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--pip")
    p.add_argument("--npm")
    p.add_argument("--allowlist", default=str(Path(__file__).with_name("audit-allowlist.json")))
    args = p.parse_args(argv)
    if not args.pip and not args.npm:
        print("give --pip and/or --npm", file=sys.stderr)
        return 2
    try:
        allowed = load_allowlist(args.allowlist, today or date.today())
        findings = []
        if args.pip:
            findings += pip_findings(load_json(args.pip))
        if args.npm:
            findings += npm_findings(load_json(args.npm))
    except InputError as exc:
        print(f"audit gate input error: {exc}", file=sys.stderr)
        return 2
    failing = evaluate(findings, allowed)
    for label, ids in failing:
        print(f"FAIL {label} {' '.join(ids)}".rstrip())
    print(f"audit gate: {len(findings)} finding(s), {len(failing)} not allowed")
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main())
