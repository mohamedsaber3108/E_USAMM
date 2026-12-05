"""Heading-aware chunker for the knowledge base (ADR-P15-002).

Pure functions: no database, no network, no randomness. Same input and same
limits always give the same chunks.

shortcut: token count is an ESTIMATE (words x 1.3), not a model tokenizer.
Upgrade when a tokenizer dependency is approved (ADR-P15-002, option C).

shortcut: the 300 token minimum is best effort. A chunk may be shorter when
the next block is a code block or table that must stay whole.
"""

import hashlib
import math
import re
from dataclasses import dataclass

TOKEN_FACTOR = 1.3
MIN_TOKENS = 300
MAX_TOKENS = 800
OVERLAP_MIN = 0.10
OVERLAP_MAX = 0.15

_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_SENTENCE_END = re.compile(r"(?<=[.!?\u061f])\s+")


class RightsError(Exception):
    """Raised when a source may not be ingested (metadata_only or unreviewed)."""


@dataclass(frozen=True)
class Chunk:
    order: int
    text: str
    heading_path: str
    tokens: int
    checksum: str


def estimate_tokens(text):
    return math.ceil(len(text.split()) * TOKEN_FACTOR)


def checksum(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parse(text):
    """Return sections: list of (heading_path, [(kind, text), ...])."""
    sections = []
    stack = []  # list of (level, title)
    blocks = []
    path = ""
    para = []
    lines = text.replace("\r\n", "\n").split("\n")
    i = 0

    def flush_para():
        if para:
            blocks.append(("para", "\n".join(para)))
            para.clear()

    def close_section():
        if blocks:
            sections.append((path, list(blocks)))
            blocks.clear()

    while i < len(lines):
        line = lines[i]
        m = _HEADING.match(line)
        if line.lstrip().startswith("```"):
            flush_para()
            code = [line]
            i += 1
            while i < len(lines):
                code.append(lines[i])
                closed = lines[i].lstrip().startswith("```")
                i += 1
                if closed:
                    break
            blocks.append(("code", "\n".join(code)))
            continue
        if m:
            flush_para()
            close_section()
            level = len(m.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, m.group(2)))
            path = " > ".join(t for _, t in stack)
        elif line.lstrip().startswith("|"):
            flush_para()
            table = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                table.append(lines[i])
                i += 1
            blocks.append(("table", "\n".join(table)))
            continue
        elif not line.strip():
            flush_para()
        else:
            para.append(line)
        i += 1
    flush_para()
    close_section()
    return sections


def _split_long_para(text, max_tokens):
    """Group sentences into pieces of at most max_tokens (one sentence may exceed)."""
    pieces, cur = [], []
    for sentence in _SENTENCE_END.split(text.strip()):
        if cur and estimate_tokens(" ".join(cur + [sentence])) > max_tokens:
            pieces.append(" ".join(cur))
            cur = []
        cur.append(sentence)
    if cur:
        pieces.append(" ".join(cur))
    return pieces


def _overlap_tail(prev_blocks, prev_tokens):
    """Whole trailing sentences of the previous chunk, 10 to 15 percent of it."""
    kind, last = prev_blocks[-1]
    if kind != "para" or prev_tokens == 0:
        return ""
    sentences = _SENTENCE_END.split(last.strip())
    picked = []
    for sentence in reversed(sentences):
        candidate = " ".join([sentence] + picked)
        if estimate_tokens(candidate) > prev_tokens * OVERLAP_MAX:
            break
        picked.insert(0, sentence)
        if estimate_tokens(candidate) >= prev_tokens * OVERLAP_MIN:
            break
    return " ".join(picked)


def chunk_text(text, max_tokens=MAX_TOKENS):
    """Cut text into chunks. Returns a list of Chunk, ordered from 0."""
    if not text or not text.strip():
        return []
    out = []

    def emit(path, blocks):
        body = "\n\n".join(b for _, b in blocks)
        out.append(Chunk(len(out), body, path, estimate_tokens(body), checksum(body)))

    for path, blocks in _parse(text):
        units = []
        for kind, body in blocks:
            if kind == "para" and estimate_tokens(body) > max_tokens:
                # leave room for the overlap prefix so a chunk stays within max
                room = int(max_tokens * (1 - OVERLAP_MAX))
                units.extend(("para", p) for p in _split_long_para(body, room))
            else:
                units.append((kind, body))
        cur, cur_tokens, has_new = [], 0, False
        for unit in units:
            t = estimate_tokens(unit[1])
            if has_new and cur_tokens + t > max_tokens:
                emit(path, cur)
                tail = _overlap_tail(cur, cur_tokens)
                cur = [("para", tail)] if tail else []
                cur_tokens = estimate_tokens(tail) if tail else 0
                has_new = False
            cur.append(unit)
            cur_tokens += t
            has_new = True
        if has_new:
            emit(path, cur)
    return out


def chunk_for_source(source, text, **limits):
    """Chunk text for a KnowledgeSource. Refuses sources that may not be ingested."""
    from api.knowledge.models import ingestion_allowed

    if not ingestion_allowed(source):
        raise RightsError(
            "Source is metadata_only or its rights are not reviewed: not ingested."
        )
    return chunk_text(text, **limits)
