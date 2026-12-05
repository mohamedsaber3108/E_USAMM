"""Log filter that masks credentials in log messages (P18 task 6).

Masks: AWS access key ids, 40-char secret-looking values after a key name, and
Fernet tokens. It formats the message with its args first, so a secret passed as
an argument is also masked.
shortcut: exception tracebacks (exc_info) are not scrubbed; add that if secrets appear in them.
"""
import logging
import re

MASK = "[REDACTED]"

_AWS_KEY_ID = re.compile(r"\b(?:AKIA|ASIA|AGPA|AIDA|AROA)[0-9A-Z]{16}\b")
_NAMED_SECRET = re.compile(
    r"""(?ix)
    (\b[\w-]*(?:secret|access[_-]?key|token|password)[\w-]*["']?\s*[=:]\s*["']?)
    [A-Za-z0-9/+=_-]{40}(?![A-Za-z0-9/+=_-])
    """
)
_FERNET = re.compile(r"\bgAAAAA[A-Za-z0-9_-]{20,}={0,2}")


def scrub(text: str) -> str:
    text = _AWS_KEY_ID.sub(MASK, text)
    text = _NAMED_SECRET.sub(lambda m: m.group(1) + MASK, text)
    return _FERNET.sub(MASK, text)


class ScrubFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # bad format args: keep the record, mask what we can
            message = str(record.msg)
        record.msg = scrub(message)
        record.args = None
        return True
