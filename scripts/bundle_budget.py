#!/usr/bin/env python3
"""P09-S2-T14: frontend bundle size budget.

Run after `npm --prefix frontend run build`. Measures gzip size of every .js
and .css file under frontend/dist/assets and compares it with the limits in
scripts/bundle-budget.json. No network call.

  python3 scripts/bundle_budget.py            # check, exit 1 over budget
  python3 scripts/bundle_budget.py --report   # print sizes, always exit 0
  python3 scripts/bundle_budget.py --dist PATH --budget FILE

Budget file keys (kilobytes of gzip, 1 KB = 1024 bytes):
  max_total_kb       sum of all js and css files
  max_file_kb        largest single file
  file_overrides     {"<name prefix>": kb} for a known big chunk (for example a
                     lazy editor); the prefix is the file name before the hash
Exit codes: 0 pass, 1 over budget, 2 bad input (no dist, no budget).
"""
import argparse
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HASH = re.compile(r"-[A-Za-z0-9_-]{6,}$")


def prefix(name):
    """index-AbC123.js -> index"""
    return HASH.sub("", Path(name).stem)


def measure(dist):
    assets = Path(dist) / "assets"
    if not assets.is_dir():
        raise FileNotFoundError(f"no assets folder in {dist}; run the build first")
    sizes = {}
    for f in sorted(assets.iterdir()):
        if f.suffix in (".js", ".css") and f.is_file():
            sizes[f.name] = len(gzip.compress(f.read_bytes(), 6))
    return sizes


def check(sizes, budget):
    problems = []
    total = sum(sizes.values()) / 1024
    if total > budget["max_total_kb"]:
        problems.append(f"total {total:.0f} KB > {budget['max_total_kb']} KB")
    overrides = budget.get("file_overrides", {})
    for name, size in sizes.items():
        limit = overrides.get(prefix(name), budget["max_file_kb"])
        if size / 1024 > limit:
            problems.append(f"{name} {size / 1024:.0f} KB > {limit} KB")
    return problems


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dist", default=str(ROOT / "frontend" / "dist"))
    p.add_argument("--budget", default=str(Path(__file__).with_name("bundle-budget.json")))
    p.add_argument("--report", action="store_true")
    args = p.parse_args(argv)
    try:
        sizes = measure(args.dist)
        budget = json.loads(Path(args.budget).read_text(encoding="utf-8"))
        budget["max_total_kb"], budget["max_file_kb"]
    except (OSError, ValueError, KeyError) as exc:
        print(f"bundle budget input error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    for name, size in sorted(sizes.items(), key=lambda kv: -kv[1])[:10]:
        print(f"{size / 1024:8.1f} KB  {name}")
    print(f"total {sum(sizes.values()) / 1024:.1f} KB in {len(sizes)} files")
    if args.report:
        return 0
    problems = check(sizes, budget)
    for line in problems:
        print(f"OVER {line}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
