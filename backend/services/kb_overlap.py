"""P15 task 8: overlap guard for grounded generation.

Rejects generated text that copies more than max_words consecutive words
from one retrieved chunk (ADR-P15-003, default 12). Exactly max_words copied
words pass; max_words + 1 fail.

Words are runs of letters and digits (Unicode), lower-cased, so punctuation,
case and line breaks do not hide a copied passage. Each generated string is
checked on its own, so a run never spans two fields.

shortcut: exact word match only. A copy with one word swapped every 10 words
passes. Add fuzzy matching if reviewers see that in real output.
"""

from __future__ import annotations

import re
from typing import Any, Iterable, Iterator

DEFAULT_MAX_WORDS = 12

_WORD = re.compile(r"\w+", re.UNICODE)


def _words(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def iter_strings(value: Any) -> Iterator[str]:
    """Every string inside nested dicts and lists (dict keys are skipped)."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from iter_strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from iter_strings(v)


def find_overlaps(
    generated: Any,
    chunks: Iterable[tuple[int, str]],
    max_words: int = DEFAULT_MAX_WORDS,
) -> list[int]:
    """Ids of chunks that share a run longer than max_words with the output.

    generated  a string, or nested dicts and lists of strings.
    chunks     (chunk_id, chunk_text) pairs.
    Returns a sorted list of chunk ids, empty when the output is clean.
    """
    n = max(1, int(max_words)) + 1
    texts = [_words(s) for s in iter_strings(generated)]
    texts = [w for w in texts if len(w) >= n]
    if not texts:
        return []
    grams = set()
    for words in texts:
        for i in range(len(words) - n + 1):
            grams.add(tuple(words[i:i + n]))
    hit = []
    for chunk_id, text in chunks:
        cw = _words(text or "")
        if any(tuple(cw[i:i + n]) in grams for i in range(len(cw) - n + 1)):
            hit.append(chunk_id)
    return sorted(hit)
