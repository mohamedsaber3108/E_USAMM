"""P27-10: pure parser for a documented subset of LiaScript Markdown.

No Django, no I/O, no network, no new dependency. LiaScript is BSD-3-Clause;
this is our own small stdlib parser, not a copy of its code. The subset is
written down in docs/lia-import-subset.md.

parse_lia(source) -> dict (JSON-safe):
    status    "ok" or "rejected"
    reasons   why the whole file was rejected (empty when ok)
    warnings  everything that was stripped or not understood. Nothing is
              dropped silently.
    title, language, header
    modules   [{title, lessons: [{title, blocks: [...]}]}]

Block types: text, code, single_choice, multiple_choice, text_input.
Quiz blocks carry hints (list) and solution (str or None).

Safety: output text is plain text. Raw HTML tags are removed and listed.
Text and code are NOT escaped here; the renderer must escape them.
shortcut: line based parser, no inline Markdown model. Upgrade when the
import job (P27-13) needs nested lists or tables.
"""

import re

MAX_BYTES = 200_000
MAX_LINES = 5_000
MAX_LINE_CHARS = 5_000
MAX_DEPTH = 6  # blockquote marks, or indent steps of 2 spaces
MAX_MODULES = 50
MAX_LESSONS_PER_MODULE = 100
MAX_BLOCKS_PER_LESSON = 500
MAX_OPTIONS = 20
MAX_REASONS = 20
MAX_WARNINGS = 200

# linear: one class loop, no optional group between two whitespace loops
_REJECT_TAG = re.compile(r"<[\s/]*(script|iframe|object|embed|style)\b", re.I)
_REJECT_IMPORT = re.compile(r"^\s*@import\b", re.I)
_REJECT_MACRO_DEF = re.compile(r"^\s*@(onload|input)\b", re.I)
# only a link target: ](javascript:...) or href/src/action=javascript:...
_REJECT_JS_URL = re.compile(
    r"(?:\]\(|\b(?:href|src|action)\s*=)\s*(?:[\"']\s*)?javascript\s*:", re.I)
_REJECT_HEADER_KEYS = {"script", "link", "import", "onload", "macro"}
_HEADER_KEEP = {"title", "language", "author", "version"}
# bounded so a long line of "<a" or "@a(" cannot go quadratic
_TAG = re.compile(r"</?([A-Za-z][\w:-]{0,49})[^>]{0,200}>")
_MACRO = re.compile(r"(?<![\w@.])@[A-Za-z_][\w.]{0,49}(?:\([^)\n]{0,200}\))?")
_LIST_LINE = re.compile(r"^(?:[-*+]|\d{1,3}[.)])\s")
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*(.*)$")
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")  # trailing # and spaces cut with rstrip
_OPT_SINGLE = re.compile(r"^\s*[-*]\s*\[\(([ xX])\)\]\s*(.*)$")
_OPT_MULTI = re.compile(r"^\s*[-*]\s*\[\[([ xX])\]\]\s*(.*)$")
_HINT = re.compile(r"^\s*\[\[\?\]\]\s*(.*)$")
_INPUT = re.compile(r"^\s*\[\[(.+?)\]\]\s*$")
_LANG = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$")
_CODE_LANG = re.compile(r"^[A-Za-z0-9_+#.-]{1,20}$")


class _Parser:
    def __init__(self):
        self.reasons = []
        self.warnings = []
        self._tags = {}
        self._macros = 0
        self.header = {}
        self.title = None
        self.language = None
        self.modules = []
        self._mod = None
        self._les = None
        self._para = []
        self._group = None  # (kind, options, first line number)
        self._last_quiz = None
        self._solution = None  # (lines, start line)
        self._in_comment = False

    # -- reporting -------------------------------------------------------
    def reject(self, n, why):
        if len(self.reasons) < MAX_REASONS:
            self.reasons.append("line %d: %s" % (n, why) if n else why)

    def warn(self, n, why):
        if len(self.warnings) < MAX_WARNINGS:
            self.warnings.append("line %d: %s" % (n, why) if n else why)

    # -- text cleaning ---------------------------------------------------
    def clean(self, text):
        def tag(m):
            name = m.group(1).lower()
            self._tags[name] = self._tags.get(name, 0) + 1
            return ""

        # Strip until stable, so "<<b>script>" cannot turn into "<script>".
        # Each pass is checked for forbidden tags before it is stripped.
        for _ in range(20):
            if _REJECT_TAG.search(text):
                self.reject(0, "forbidden HTML tag (script, iframe, object, embed or style)")
            before = text
            text = _TAG.sub(tag, text)
            text, k = _MACRO.subn("", text)
            self._macros += k
            if text == before:
                break
        if _REJECT_TAG.search(text):
            self.reject(0, "forbidden HTML tag (script, iframe, object, embed or style)")
        # No tag-like <...> is left. A lone < or > is maths text ("x > 5")
        # and stays; the renderer escapes it. Stripped tags are warned about
        # at the end of the run ("HTML tags removed").
        return text.strip()

    # -- structure helpers ----------------------------------------------
    def _lesson(self, n):
        if self._mod is None:
            if len(self.modules) >= MAX_MODULES:
                self.reject(n, "more than %d modules" % MAX_MODULES)
                self._mod = {"title": None, "lessons": []}
            else:
                self.warn(n, "content before the first # heading, put in an untitled module")
                self._mod = {"title": None, "lessons": []}
                self.modules.append(self._mod)
        if self._les is None:
            self._les = {"title": None, "blocks": []}
            self._mod["lessons"].append(self._les)
        return self._les

    def _add(self, n, block):
        les = self._lesson(n)
        if len(les["blocks"]) >= MAX_BLOCKS_PER_LESSON:
            self.reject(n, "more than %d blocks in one lesson" % MAX_BLOCKS_PER_LESSON)
            return
        les["blocks"].append(block)
        return True

    def flush_para(self, n):
        if self._para:
            text = "\n".join(self._para).strip()
            self._para = []
            if text:
                if "[[" in text:
                    self.warn(n, "inline [[...]] is not supported, kept as text")
                self._add(n, {"type": "text", "text": text})
                self._last_quiz = None

    def flush_group(self, n):
        if self._group:
            kind, opts, start = self._group
            self._group = None
            correct = sum(1 for o in opts if o["correct"])
            if kind == "single_choice" and correct != 1:
                self.warn(start, "single choice needs exactly one (X), found %d" % correct)
            if kind == "multiple_choice" and correct == 0:
                self.warn(start, "multiple choice has no [[X]] answer")
            block = {"type": kind, "options": opts, "hints": [], "solution": None}
            self._last_quiz = block if self._add(start, block) else None

    def flush_all(self, n):
        self.flush_para(n)
        self.flush_group(n)

    def close_solution(self, n, closed=True):
        if self._solution is None:
            return
        lines, start = self._solution
        self._solution = None
        if not closed:
            self.warn(start, "solution block was not closed with ***, closed at the end of the lesson")
        text = self.clean("\n".join(lines))
        if self._last_quiz is not None and self._last_quiz["solution"] is None:
            self._last_quiz["solution"] = text
        else:
            self.warn(start, "solution block without a quiz before it, kept as text")
            if text:
                self._add(start, {"type": "text", "text": text})
                self._last_quiz = None

    # -- header ----------------------------------------------------------
    def read_header(self, body):
        m = re.match(r"\A\s*<!--(.*?)-->", body, re.S)
        if not m:
            self.warn(0, "no header comment, language is unknown")
            return body
        for k, raw in enumerate(m.group(1).splitlines()):
            line = raw.strip()
            if not line:
                continue
            key, sep, val = line.partition(":")
            key = key.strip().lower()
            val = val.strip()
            if not sep or not re.match(r"^[a-z_][\w-]*$", key):
                self.warn(0, "header line ignored: %r" % line[:40])
                continue
            if key in _REJECT_HEADER_KEYS:
                self.reject(0, "header key %r loads or runs code" % key)
                continue
            if key in _HEADER_KEEP:
                self.header[key] = self.clean(val[:200])
            else:
                self.warn(0, "header key ignored: %s" % key)
        lang = self.header.get("language")
        if lang is None:
            self.warn(0, "no language in the header, language is unknown")
        elif _LANG.match(lang.lower()):
            self.language = lang.lower()
        else:
            self.warn(0, "language %r is not a valid code, ignored" % lang[:20])
        if self.header.get("title"):
            self.title = self.header["title"]
        # keep line numbers right: blank out the header, keep its newlines
        return "\n" * m.group(0).count("\n") + body[m.end():]

    # -- main loop -------------------------------------------------------
    def run(self, body):
        fence = None  # (char, length, lang, lines, start)
        for n, raw in enumerate(body.split("\n"), 1):
            if len(raw) > MAX_LINE_CHARS:
                self.reject(n, "line longer than %d characters" % MAX_LINE_CHARS)
                continue
            if fence is not None:
                ch, ln, lang, lines, start = fence
                m = _FENCE.match(raw)
                if m and m.group(1)[0] == ch and len(m.group(1)) >= ln and not m.group(2):
                    self._add(start, {"type": "code", "lang": lang, "code": "\n".join(lines)})
                    self._last_quiz = None
                    fence = None
                else:
                    lines.append(raw)
                continue

            line = self.strip_comments(n, raw)
            if line is None:
                continue
            if self._depth(line) > MAX_DEPTH:
                self.reject(n, "nesting deeper than %d" % MAX_DEPTH)
                continue
            if _REJECT_TAG.search(line):
                self.reject(n, "forbidden HTML tag (script, iframe, object, embed or style)")
                continue
            if _REJECT_IMPORT.match(line):
                self.reject(n, "@import loads outside code")
                continue
            if _REJECT_MACRO_DEF.match(line):
                self.reject(n, "macro block that runs code (@onload or @input)")
                continue
            if _REJECT_JS_URL.search(line):
                self.reject(n, "javascript: URL")
                continue

            if self._solution is not None:
                if line.strip() == "***":
                    self.close_solution(n)
                else:
                    self._solution[0].append(line)
                continue

            m = _FENCE.match(line)
            if m:
                self.flush_all(n)
                info = m.group(2).split()
                lang = ""
                if info:
                    if _CODE_LANG.match(info[0]):
                        lang = info[0]
                    else:
                        self.warn(n, "code language %r ignored" % info[0][:20])
                    if len(info) > 1:
                        self.warn(n, "code fence options ignored: %s" % " ".join(info[1:])[:40])
                fence = (m.group(1)[0], len(m.group(1)), lang, [], n)
                continue

            if not line.strip():
                self.flush_para(n)
                self.flush_group(n)
                continue

            if line.strip() == "***":
                self.flush_all(n)
                self._solution = ([], n)
                continue

            m = _HEADING.match(line)
            if m:
                self.flush_all(n)
                level, text = len(m.group(1)), self.clean(m.group(2).rstrip(" \t#"))
                self._last_quiz = None
                if level == 1:
                    if len(self.modules) >= MAX_MODULES:
                        self.reject(n, "more than %d modules" % MAX_MODULES)
                        continue
                    self._mod = {"title": text, "lessons": []}
                    self.modules.append(self._mod)
                    self._les = None
                    if self.title is None:
                        self.title = text
                elif level == 2:
                    if self._mod is None:
                        self._lesson(n)
                        self._les = None
                    if len(self._mod["lessons"]) >= MAX_LESSONS_PER_MODULE:
                        self.reject(n, "more than %d lessons in one module" % MAX_LESSONS_PER_MODULE)
                        continue
                    self._les = {"title": text, "blocks": []}
                    self._mod["lessons"].append(self._les)
                else:
                    self.warn(n, "heading level %d is not supported, kept as text" % level)
                    if text:
                        self._add(n, {"type": "text", "text": text})
                continue

            m = _HINT.match(line)
            if m:
                self.flush_para(n)
                self.flush_group(n)
                text = self.clean(m.group(1))
                if self._last_quiz is None:
                    self.warn(n, "hint [[?]] without a quiz before it, kept as text")
                    if text:
                        self._add(n, {"type": "text", "text": text})
                else:
                    self._last_quiz["hints"].append(text)
                continue

            for kind, rx in (("single_choice", _OPT_SINGLE), ("multiple_choice", _OPT_MULTI)):
                m = rx.match(line)
                if m:
                    self.flush_para(n)
                    if self._group and self._group[0] != kind:
                        self.flush_group(n)
                    if not self._group:
                        self._group = (kind, [], n)
                    opts = self._group[1]
                    if len(opts) >= MAX_OPTIONS:
                        self.reject(n, "more than %d options in one question" % MAX_OPTIONS)
                    else:
                        text = self.clean(m.group(2))
                        if not text:
                            self.warn(n, "option with no text")
                        opts.append({"text": text, "correct": m.group(1).lower() == "x"})
                    break
            else:
                m = _INPUT.match(line)
                if m:
                    self.flush_para(n)
                    self.flush_group(n)
                    ans = m.group(1).strip()
                    if "|" in ans:
                        self.warn(n, "selection [[a|b]] is not supported, kept as text")
                        self._para.append(self.clean(line))
                    else:
                        block = {"type": "text_input", "answer": self.clean(ans),
                                 "hints": [], "solution": None}
                        self._last_quiz = block if self._add(n, block) else None
                else:
                    self.flush_group(n)
                    if _REJECT_MACRO_DEF.match(line) is None and re.match(r"^\s*@[A-Za-z_]", line):
                        self.warn(n, "macro line not supported, removed: %s" % line.strip()[:40])
                    text = self.clean(line)
                    if text:
                        self._para.append(text)

        n = body.count("\n") + 1
        if fence is not None:
            self.warn(fence[4], "code fence was not closed, closed at the end of the file")
            self._add(fence[4], {"type": "code", "lang": fence[2], "code": "\n".join(fence[3])})
        if self._in_comment:
            self.warn(n, "HTML comment was not closed, rest of the file skipped")
        self.flush_all(n)
        self.close_solution(n, closed=False)
        if self._tags:
            self.warn(0, "HTML tags removed: " + ", ".join(
                "%s x%d" % (t, c) for t, c in sorted(self._tags.items())))
        if self._macros:
            self.warn(0, "%d macro call(s) removed" % self._macros)
        if self.title is None:
            self.warn(0, "no title found")

    def strip_comments(self, n, raw):
        """Remove <!-- --> comments. Returns None when the line is all comment."""
        line, had = raw, self._in_comment
        out = ""
        while line:
            if self._in_comment:
                end = line.find("-->")
                if end < 0:
                    line = ""
                else:
                    self._in_comment = False
                    line = line[end + 3:]
            else:
                start = line.find("<!--")
                if start < 0:
                    out += line
                    line = ""
                else:
                    out += line[:start]
                    self._in_comment = True
                    had = True
                    line = line[start + 4:]
        if had:
            self.warn(n, "HTML comment removed")
            if not out.strip():
                return None
        return out

    @staticmethod
    def _depth(line):
        stripped = line.lstrip(" \t>")
        prefix = line[: len(line) - len(stripped)]
        # Indent steps count only on list lines; plain text may be indented freely.
        quotes = prefix.count(">")
        if not _LIST_LINE.match(stripped):
            return quotes
        return max(quotes, len(prefix.replace("\t", "    ")) // 2)


def parse_lia(source):
    """Parse LiaScript Markdown (str or bytes). Never raises on bad input."""
    p = _Parser()

    def rejected(why):
        p.reject(0, why)
        return _result(p)

    if isinstance(source, (bytes, bytearray)):
        if len(source) > MAX_BYTES:
            return rejected("file is larger than %d bytes" % MAX_BYTES)
        try:
            source = bytes(source).decode("utf-8")
        except UnicodeDecodeError:
            return rejected("file is not valid UTF-8 text")
    elif not isinstance(source, str):
        return rejected("input must be text or bytes")
    elif len(source.encode("utf-8", "replace")) > MAX_BYTES:
        return rejected("file is larger than %d bytes" % MAX_BYTES)
    if "\x00" in source:
        return rejected("file looks binary (NUL byte)")
    source = source.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    if source.count("\n") + 1 > MAX_LINES:
        return rejected("file has more than %d lines" % MAX_LINES)

    body = p.read_header(source)
    p.run(body)
    return _result(p)


def _result(p):
    rejected = bool(p.reasons)
    return {
        "status": "rejected" if rejected else "ok",
        "reasons": list(p.reasons),
        "warnings": list(p.warnings),
        "title": None if rejected else p.title,
        "language": None if rejected else p.language,
        "header": {} if rejected else dict(p.header),
        "modules": [] if rejected else p.modules,
    }
