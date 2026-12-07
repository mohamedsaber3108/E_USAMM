"""Log filter that masks credentials in log messages (P18 task 6).

Masks: AWS access key ids, secret-looking values after a key name, sk- tokens,
Bearer tokens and Fernet tokens. It formats the message with its args first, so a
secret passed as an argument is also masked. Tracebacks (exc_info) and stack_info
are scrubbed too; the formatted traceback is stored in record.exc_text.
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
_SK_TOKEN = re.compile(r"\bsk-[A-Za-z0-9_-]{16,}")
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
# Value of 6+ chars after password/passwd/secret/token, up to a space, quote or &.
_SHORT_NAMED = re.compile(
    r"""(?i)(\b(?:password|passwd|secret|token|api[_-]?key|(?:secret|client)[_-]?(?:access[_-]?)?(?:key|secret))["']?\s*[=:]\s*["']?)[^\s"'&,}]{6,}"""
)
_GOOGLE_KEY = re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")  # P18-S2-T07


def scrub(text: str) -> str:
    text = _AWS_KEY_ID.sub(MASK, text)
    text = _NAMED_SECRET.sub(lambda m: m.group(1) + MASK, text)
    text = _SHORT_NAMED.sub(lambda m: m.group(1) + MASK, text)
    text = _BEARER.sub("Bearer " + MASK, text)
    text = _SK_TOKEN.sub(MASK, text)
    text = _GOOGLE_KEY.sub(MASK, text)
    return _FERNET.sub(MASK, text)


class ScrubFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # bad format args: keep the record, mask what we can
            message = str(record.msg)
        record.msg = scrub(message)
        record.args = None
        if record.exc_info:
            record.exc_text = scrub(logging.Formatter().formatException(record.exc_info))
        if record.stack_info:
            record.stack_info = scrub(record.stack_info)
        return True
