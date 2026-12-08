#!/usr/bin/env python3
"""Local licence scan + CycloneDX SBOM (ADR-T2, docs/kiro-pack/next/01_ADR_EDUCATION_OS_INTO_USAM.md).

Read-only on the repo. Offline. Standard library only. Prints no secrets.

Python side : direct deps from backend/pyproject.toml, plus their installed
              transitive closure, read from the metadata of the interpreter
              that runs this script (use /home/ec2-user/.venvs/eusam/bin/python).
Frontend    : every entry in frontend/package-lock.json (its "license" field).
Output      : sbom-python.cdx.json, sbom-frontend.cdx.json, licence-report.json
              in --out (default /home/ec2-user/licence-sbom-out; use a folder
              that is git-ignored or outside the repo; the script refuses to
              write inside the repo unless the folder is git-ignored by name
              "licence-sbom-out").
Policy      : GPL/AGPL/SSPL/CC-BY-SA = FAIL (never vendored, ADR rule 8 and
              owner order rule 10). LGPL/MPL/EPL/CDDL = WARN (use as a separate
              installed package only). Unknown = WARN. Exit 1 on any FAIL.

Usage: python scripts/licence_sbom.py [--out DIR] [--repo DIR]
shortcut: licence text is matched by keywords, not parsed as full SPDX; upgrade
to a real SPDX parser if the report shows false hits.
"""
import argparse
import json
import re
import sys
import tomllib
from importlib import metadata
from pathlib import Path

STRONG = re.compile(r"\b(AGPL|GPL|SSPL|GNU GENERAL PUBLIC|GNU AFFERO|CC-BY-SA)", re.I)
LGPL = re.compile(r"\b(LGPL|GNU LESSER|GNU LIBRARY)", re.I)
WEAK = re.compile(r"\b(MPL|MOZILLA|EPL|ECLIPSE|CDDL)", re.I)


def classify(lic):
    if not lic or lic.strip().upper() in ("UNKNOWN", "NONE", ""):
        return "WARN", "unknown licence"
    if LGPL.search(lic) or WEAK.search(lic):
        return "WARN", "weak copyleft: use as separate package only"
    if STRONG.search(lic):
        return "FAIL", "strong copyleft not allowed"
    return "OK", ""


def py_licence(dist):
    md = dist.metadata
    expr = md.get("License-Expression")
    if expr:
        return expr
    cls = [c.split("::")[-1].strip() for c in (md.get_all("Classifier") or []) if c.startswith("License ::")]
    cls = [c for c in cls if c not in ("OSI Approved",)]
    if cls:
        return " OR ".join(cls)
    lic = (md.get("License") or "").strip()
    return lic.splitlines()[0][:120] if lic else ""


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def req_name(spec):
    m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", spec)
    return norm(m.group(1)) if m else None


def python_components(repo):
    data = tomllib.loads((repo / "backend/pyproject.toml").read_text(encoding="utf-8"))
    proj = data["project"]
    direct = {req_name(s) for s in proj.get("dependencies", [])}
    direct |= {req_name(s) for s in (repo / "backend/requirements.txt").read_text().splitlines()
               if s.strip() and not s.startswith("#")}
    direct.discard(None)
    installed = {norm(d.metadata["Name"]): d for d in metadata.distributions() if d.metadata["Name"]}
    seen, todo, missing = {}, sorted(direct), []
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        d = installed.get(n)
        if d is None:
            if n in direct:
                missing.append(n)
            continue
        seen[n] = d
        for r in d.requires or []:
            if "extra ==" in r:
                continue
            rn = req_name(r)
            if rn:
                todo.append(rn)
    comps = []
    for n, d in sorted(seen.items()):
        lic = py_licence(d)
        status, why = classify(lic)
        comps.append({"ecosystem": "python", "name": d.metadata["Name"], "version": d.version,
                      "licence": lic or "UNKNOWN", "status": status, "why": why,
                      "direct": n in direct})
    for n in sorted(missing):
        comps.append({"ecosystem": "python", "name": n, "version": "",
                      "licence": "UNKNOWN", "status": "WARN",
                      "why": "declared but not installed in this interpreter", "direct": True})
    return comps


def frontend_components(repo):
    lock = json.loads((repo / "frontend/package-lock.json").read_text(encoding="utf-8"))
    comps = []
    for path, p in sorted(lock.get("packages", {}).items()):
        if not path:
            continue
        name = p.get("name") or path.split("node_modules/")[-1]
        lic = p.get("license")
        if isinstance(lic, dict):
            lic = lic.get("type")
        if isinstance(lic, list):
            lic = " OR ".join(str(x.get("type", x)) if isinstance(x, dict) else str(x) for x in lic)
        status, why = classify(lic or "")
        comps.append({"ecosystem": "npm", "name": name, "version": p.get("version", ""),
                      "licence": lic or "UNKNOWN", "status": status, "why": why,
                      "dev": bool(p.get("dev")), "direct": path.count("node_modules/") == 1})
    return comps


def cyclonedx(comps, kind):
    out = []
    for c in comps:
        purl = f"pkg:{'pypi' if kind == 'python' else 'npm'}/{c['name']}@{c['version']}"
        out.append({"type": "library", "name": c["name"], "version": c["version"], "purl": purl,
                    "licenses": [{"license": {"name": c["licence"]}}]})
    return {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
            "metadata": {"component": {"type": "application", "name": f"eusam-{kind}"}},
            "components": out}


def main():
    here = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(here))
    ap.add_argument("--out", default="/home/ec2-user/licence-sbom-out")
    a = ap.parse_args()
    repo, out = Path(a.repo).resolve(), Path(a.out).resolve()
    if repo in out.parents or out == repo:
        if out.name != "licence-sbom-out":
            sys.exit("Refusing to write inside the repo. Use a folder named licence-sbom-out (git-ignored) or one outside the repo.")
    for f in ("backend/pyproject.toml", "frontend/package-lock.json"):
        if not (repo / f).is_file():
            sys.exit(f"Missing input: {repo / f}")
    py, fe = python_components(repo), frontend_components(repo)
    out.mkdir(parents=True, exist_ok=True)
    (out / "sbom-python.cdx.json").write_text(json.dumps(cyclonedx(py, "python"), indent=1))
    (out / "sbom-frontend.cdx.json").write_text(json.dumps(cyclonedx(fe, "npm"), indent=1))
    allc = py + fe
    flagged = [c for c in allc if c["status"] != "OK"]
    (out / "licence-report.json").write_text(json.dumps({"flagged": flagged, "total": len(allc)}, indent=1))
    n = {s: sum(c["status"] == s for c in allc) for s in ("OK", "WARN", "FAIL")}
    print(f"components: python={len(py)} npm={len(fe)} | OK={n['OK']} WARN={n['WARN']} FAIL={n['FAIL']}")
    for c in flagged:
        print(f"  {c['status']:4} {c['ecosystem']:6} {c['name']}@{c['version']} [{c['licence'][:60]}] {c['why']}")
    print(f"written: {out}")
    return 1 if n["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
