"""P18-S2-T39: static scan of shipped backend code. Read-only.

Three rules:
  model_list  a hardcoded Bedrock model id (the model list must come from the account).
  secret      a pattern that looks like a real key or private key block.
  print_env   print() or a logger call that writes an env or secret setting value.

Findings carry the rule, the path and the line number. The matched text is never returned,
so a scan can not leak what it finds. Test files and migrations are skipped.
Used by `manage.py go_live_preflight --scan` and by api.core.tests_launch_scan.
"""

import re
from pathlib import Path

RULES = {
    "model_list": re.compile(
        r"""["'](?:[a-z]{2}\.)?(?:anthropic|amazon|meta|mistral|cohere|ai21|deepseek)\.[a-z0-9.-]+-v\d[a-z0-9:.-]*["']"""
    ),
    "secret": re.compile(r"AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-[A-Za-z0-9]{32,}"),
    "print_env": re.compile(
        r"(?:\bprint|\blogger\.\w+|\blogging\.\w+)\(.*(?:os\.environ|getenv\(|settings\.\w*(?:SECRET|PASSWORD|TOKEN|API_KEY|MASTER_KEY))"
    ),
}

# shortcut: path-fragment allow-list, add an entry only with a reason on the same line.
# model_list entries are KNOWN DEBT found on 2026-12-08 (17 lines). Dynamic discovery of the
# Bedrock model list replaces them later; remove each entry when its file is fixed.
ALLOW = {
    "model_list": (
        "api/core/models.py",  # model choices in a model field
        "scripts/translate_",  # one-off translate scripts
        "services/ai_service.py",  # per-task default model ids
    ),
    "secret": (),
    "print_env": (),
}

SKIP_PARTS = ("migrations", "/tests/", "__pycache__", "/management/commands/test_")
SKIP_NAMES = ("tests.py",)


def _skip(path):
    p = path.as_posix()
    name = path.name
    return name in SKIP_NAMES or name.startswith(("tests_", "test_")) or any(s in p for s in SKIP_PARTS)


def scan_text(rel, text):
    """Findings for one file's text: list of (rule, rel, line)."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        for rule, rx in RULES.items():
            if rx.search(line) and not any(a in rel for a in ALLOW[rule]):
                out.append((rule, rel, n))
    return out


def scan_tree(root):
    root = Path(root)
    found = []
    for path in sorted(root.rglob("*.py")):
        if _skip(path):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        found.extend(scan_text(path.relative_to(root).as_posix(), text))
    return found
