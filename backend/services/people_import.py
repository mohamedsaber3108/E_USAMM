"""People Import Service, part 1 (P24-A1 T2 + T3): parse, map columns, normalize.

Cells are returned as typed. A cell can start with = + - or @, which a
spreadsheet reads as a formula. The export PR must prefix such cells with a
quote (') before writing them to csv or xlsx.

Pure functions. No database, no user is created here. One entry point:
``preview(...)`` returns normalized rows. Later PRs add commit adapters.

No third party packages: .xlsx is read with zipfile + ElementTree (a workbook
is a zip of XML) and phones/emails use small rules, because openpyxl,
phonenumbers and email-validator are not installed on main.
shortcut: Egyptian numbers are checked by rule; other countries only get a
length check. Use phonenumbers when it is added and past the 7 day rule.
"""
import csv
import io
import re
import unicodedata
import zipfile
import zlib
from xml.etree import ElementTree as ET
from xml.parsers import expat

MAX_ROWS = 2000
MAX_BYTES = 5 * 1024 * 1024  # upload or paste size
MAX_XML_BYTES = 8 * 1024 * 1024  # one unpacked part of an xlsx (zip bomb guard)
MAX_RATIO = 100  # unpacked size / packed size, for parts over 1 MB
MAX_ENTRIES = 200  # parts in one xlsx
MAX_COLS = 50
CELL_MAX = 500  # chars kept per cell

SOURCE_KINDS = ("paste", "csv", "xlsx")


class ImportError_(ValueError):
    """Bad input. The message is safe to show to staff."""


# ---------------------------------------------------------------- parsing

def _clean_cell(value):
    if value is None:
        return ""
    text = str(value).replace("\u200f", "").replace("\u200e", "").replace("\ufeff", "")
    return text.strip()[:CELL_MAX]


def _decode(data):
    if isinstance(data, str):
        return data
    for enc in ("utf-8-sig", "utf-16", "cp1256"):
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ImportError_("Could not read the text. Save it as UTF-8.")


def detect_delimiter(text):
    """Pick the delimiter that splits most lines into the same count (>1). None if none does."""
    lines = [ln for ln in text.splitlines() if ln.strip()][:30]
    best, best_score = None, 0
    for d in (",", ";", "\t", "|"):
        counts = [len(next(csv.reader([ln], delimiter=d))) for ln in lines]
        if not counts:
            continue
        common = max(set(counts), key=counts.count)
        if common < 2:
            continue
        score = counts.count(common) * 100 + common
        if score > best_score:
            best, best_score = d, score
    return best


def parse_text(text):
    """Return (rows, delimiter). rows is a list of lists of strings. delimiter None = free text."""
    text = _decode(text)
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ImportError_("The text is too large.")
    try:
        delimiter = detect_delimiter(text)
    except csv.Error as exc:  # e.g. a cell over the csv field limit
        raise ImportError_(f"Could not read the table: {exc}")
    if delimiter is None:
        rows = [[_clean_cell(ln)] for ln in text.splitlines() if ln.strip()]
    else:
        reader = csv.reader(io.StringIO(text), delimiter=delimiter)
        rows = []
        try:
            for r in reader:
                if any(c.strip() for c in r):
                    rows.append([_clean_cell(c) for c in r[:MAX_COLS]])
        except csv.Error as exc:
            raise ImportError_(f"Could not read the table: {exc}")
    return rows, delimiter


_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
_PKG_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"


_ZIP_ERRORS = (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, EOFError)


def _unsafe(*_args):
    raise ImportError_("The spreadsheet has unsafe content.")


class _Stop(Exception):
    pass


def _qname(name):
    uri, _, local = name.rpartition(" ")
    return "{%s}%s" % (uri, local) if uri else local


def _parse(stream, on_end=None):
    """Parse XML from a file object into ElementTree elements and return the root.

    The C ElementTree parser hides its expat object, so expat is used directly. The
    DTD and entity handlers fire on the decoded document, so a UTF-16 part or a
    DOCTYPE after a long prolog is refused like any other. ``on_end(element)`` is
    called as each element closes; it may raise _Stop to end reading early.
    """
    parser = expat.ParserCreate(namespace_separator=" ")
    parser.buffer_text = True
    parser.StartDoctypeDeclHandler = _unsafe
    parser.EntityDeclHandler = _unsafe
    stack, root = [], []

    def start(name, attrs):
        el = ET.Element(_qname(name), {_qname(k): v for k, v in attrs.items()})
        if stack:
            stack[-1].append(el)
        else:
            root.append(el)
        stack.append(el)

    def end(name):
        el = stack.pop()
        if on_end:
            on_end(el)

    def chars(data):
        el = stack[-1]
        if len(el):
            el[-1].tail = (el[-1].tail or "") + data
        else:
            el.text = (el.text or "") + data

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    try:
        while True:
            chunk = stream.read(65536)
            if not chunk:
                parser.Parse(b"", True)
                break
            parser.Parse(chunk, False)
    except _Stop:
        pass
    except expat.ExpatError:
        raise ImportError_("The spreadsheet is damaged.")
    if not root:
        raise ImportError_("The spreadsheet is damaged.")
    return root[0]


def _open_part(zf, name):
    """Open one zip part after size and compression-ratio checks. KeyError if it is missing."""
    info = zf.getinfo(name)
    if info.file_size > MAX_XML_BYTES:
        raise ImportError_("The spreadsheet is too large.")
    if info.file_size > 1024 * 1024 and info.file_size > info.compress_size * MAX_RATIO:
        raise ImportError_("The spreadsheet is too large.")
    if info.flag_bits & 0x1:
        raise ImportError_("The spreadsheet is password protected.")
    return zf.open(info)


class _Capped:
    """Read at most MAX_XML_BYTES, even if the zip header lies about the size."""

    def __init__(self, fh):
        self.fh, self.left = fh, MAX_XML_BYTES + 1

    def read(self, n=-1):
        n = self.left if n is None or n < 0 else min(n, self.left)
        chunk = self.fh.read(n)
        self.left -= len(chunk)
        if self.left <= 0:
            raise ImportError_("The spreadsheet is too large.")
        return chunk


def _xml(zf, name):
    try:
        with _open_part(zf, name) as fh:
            return _parse(_Capped(fh))
    except _ZIP_ERRORS:
        raise ImportError_("The spreadsheet is damaged.")


def _open_zip(data):
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except _ZIP_ERRORS:
        raise ImportError_("This is not a valid .xlsx file.")
    if len(zf.infolist()) > MAX_ENTRIES:
        raise ImportError_("The spreadsheet has too many parts.")
    return zf


def _col_index(ref):
    letters = re.match(r"[A-Z]+", ref or "")
    n = 0
    for ch in letters.group(0) if letters else "A":
        n = n * 26 + ord(ch) - 64
    return n - 1


def _num_text(raw):
    try:
        f = float(raw)
    except (TypeError, ValueError):
        return raw
    return str(int(f)) if f == int(f) and abs(f) < 1e15 else raw


def xlsx_sheets(data):
    """Sheet names of a workbook, in order."""
    zf = _open_zip(data)
    try:
        wb = _xml(zf, "xl/workbook.xml")
    except KeyError:
        raise ImportError_("This is not a valid .xlsx file.")
    return [s.get("name") for s in wb.findall("m:sheets/m:sheet", _NS)]


def parse_xlsx(data, sheet=None):
    """Return (rows, sheet_name, sheet_names). ``sheet`` is a name or a 0-based index; default first."""
    if len(data) > MAX_BYTES:
        raise ImportError_("The file is too large.")
    zf = _open_zip(data)
    try:
        wb = _xml(zf, "xl/workbook.xml")
        rels = _xml(zf, "xl/_rels/workbook.xml.rels")
    except KeyError:
        raise ImportError_("This is not a valid .xlsx file.")
    sheets = wb.findall("m:sheets/m:sheet", _NS)
    names = [s.get("name") for s in sheets]
    if not sheets:
        raise ImportError_("The workbook has no sheets.")
    chosen = None
    if sheet is None or sheet == "":
        chosen = sheets[0]
    elif not isinstance(sheet, (int, str)) or isinstance(sheet, bool):
        raise ImportError_("That sheet does not exist.")
    elif isinstance(sheet, int) or (sheet.isascii() and sheet.isdigit() and len(sheet) < 9):
        i = int(sheet)
        if not 0 <= i < len(sheets):
            raise ImportError_("That sheet does not exist.")
        chosen = sheets[i]
    else:
        for s in sheets:
            if s.get("name") == sheet:
                chosen = s
        if chosen is None:
            raise ImportError_("That sheet does not exist.")
    target = None
    for rel in rels.findall(f"{_PKG_REL}Relationship"):
        if rel.get("Id") == chosen.get(_REL):
            target = rel.get("Target")
    if not target:
        raise ImportError_("The workbook is damaged.")
    path = target.lstrip("/") if target.startswith("/") else "xl/" + target
    shared = []
    if "xl/sharedStrings.xml" in zf.namelist():
        for si in _xml(zf, "xl/sharedStrings.xml").findall("m:si", _NS):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % _NS["m"])))
    rows = []
    try:
        with _open_part(zf, path) as fh:
            # Rows are read one at a time and reading stops after the row cap.
            def on_end(el):
                if el.tag != "{%s}row" % _NS["m"]:
                    return
                _add_row(rows, el, shared)
                el.clear()
                if len(rows) > MAX_ROWS + 1:
                    raise _Stop

            _parse(_Capped(fh), on_end)
    except KeyError:
        raise ImportError_("The workbook is damaged.")
    except _ZIP_ERRORS:
        raise ImportError_("The spreadsheet is damaged.")
    return rows, chosen.get("name"), names


def _add_row(rows, row, shared):
    cells = {}
    for c in row.findall("m:c", _NS):
        idx = _col_index(c.get("r"))
        if idx >= MAX_COLS:
            continue
        kind = c.get("t")
        if kind == "inlineStr":
            val = "".join(t.text or "" for t in c.iter("{%s}t" % _NS["m"]))
        else:
            v = c.find("m:v", _NS)
            val = v.text if v is not None and v.text is not None else ""
            if kind == "s":
                try:
                    val = shared[int(val)]
                except (ValueError, IndexError):
                    val = ""
            elif kind in (None, "n"):
                val = _num_text(val)
        cells[idx] = _clean_cell(val)
    if cells and any(cells.values()):
        rows.append([cells.get(i, "") for i in range(max(cells) + 1)])


# ------------------------------------------------------------ column map

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-']+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")
_PHONE_HINT = re.compile(r"^[+\d\u0660-\u0669\u06f0-\u06f9][\d\u0660-\u0669\u06f0-\u06f9\s().\-]{6,}$")

ALIASES = {
    "email": ("email", "e-mail", "mail", "email address", "البريد", "البريد الالكتروني",
              "البريد الإلكتروني", "ايميل", "إيميل", "الايميل"),
    "phone": ("phone", "mobile", "tel", "telephone", "cell", "whatsapp", "phone number",
              "mobile number", "الهاتف", "هاتف", "موبايل", "الموبايل", "رقم الهاتف",
              "رقم الموبايل", "تليفون", "رقم"),
    "name": ("name", "full name", "fullname", "student", "student name", "الاسم", "اسم",
             "الاسم الكامل", "اسم الطالب"),
    "first_name": ("first name", "firstname", "first", "given name", "الاسم الأول", "الاسم الاول"),
    "last_name": ("last name", "lastname", "last", "surname", "family name", "اسم العائلة",
                  "الاسم الأخير", "اللقب"),
}


def _alias_field(cell):
    key = re.sub(r"\s+", " ", cell.strip().lower().replace("_", " "))
    for field, names in ALIASES.items():
        if key in names:
            return field
    return None


def _looks_email(cell):
    return bool(_EMAIL_RE.search(cell))


def _looks_phone(cell):
    return not _looks_email(cell) and bool(_PHONE_HINT.match(cell.strip()))


def detect_header(rows):
    """True when the first row is labels, not data."""
    if not rows:
        return False
    first = rows[0]
    if any(_alias_field(c) for c in first if c):
        return True
    return not any(_looks_email(c) or _looks_phone(c) for c in first) and len(rows) > 1 and any(
        _looks_email(c) or _looks_phone(c) for c in rows[1])


def map_columns(rows, has_header):
    """Return {column_index: field}. Header aliases first, then what the cells look like."""
    width = max((len(r) for r in rows), default=0)
    mapping = {}
    if has_header:
        for i, cell in enumerate(rows[0]):
            field = _alias_field(cell)
            if field and field not in mapping.values():
                mapping[i] = field
    data = rows[1:] if has_header else rows
    sample = data[:20]
    for field, test in (("email", _looks_email), ("phone", _looks_phone)):
        if field in mapping.values():
            continue
        best, best_n = None, 0
        for i in range(width):
            if i in mapping:
                continue
            n = sum(1 for r in sample if i < len(r) and test(r[i]))
            if n > best_n:
                best, best_n = i, n
        if best is not None and best_n * 2 >= max(len(sample), 1):
            mapping[best] = field
    if not ({"name", "first_name", "last_name"} & set(mapping.values())):
        for i in range(width):
            if i in mapping:
                continue
            n = sum(1 for r in sample if i < len(r) and r[i] and not _looks_email(r[i])
                    and not _looks_phone(r[i]))
            if sample and n * 2 >= len(sample):
                mapping[i] = "name"
                break
    return mapping


# ------------------------------------------------------------ normalizers

_DIGITS = {ord(a): str(i) for i, a in enumerate("\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669")}
_DIGITS.update({ord(a): str(i) for i, a in enumerate("\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9")})


def normalize_email(raw):
    """Return (email or None, error or None)."""
    text = unicodedata.normalize("NFKC", raw or "").strip()
    if not text:
        return None, "missing"
    m = _EMAIL_RE.search(text.replace("mailto:", ""))
    if not m:
        return None, "invalid_email"
    email = m.group(0).strip(".'").lower()
    local, _, domain = email.rpartition("@")
    if (not local or len(email) > 254 or len(local) > 64 or ".." in email
            or local.startswith(".") or local.endswith(".")
            or any(p.startswith("-") or p.endswith("-") for p in domain.split("."))
            or len(domain.rsplit(".", 1)[1]) < 2):
        return None, "invalid_email"
    return email, None


def normalize_phone(raw):
    """Return (E.164 string or None, error or None). Egyptian mobiles are the main case."""
    text = (raw or "").translate(_DIGITS).strip()
    if not text:
        return None, "missing"
    if re.search(r"[A-Za-z@]", text):
        return None, "invalid_phone"
    text = re.sub(r"\.0+$", "", text)  # Excel float
    plus = text.startswith("+") or text.startswith("00")
    digits = re.sub(r"\D", "", text)
    if text.startswith("00"):
        digits = digits[2:]
    if not plus:
        if digits.startswith("0") and len(digits) == 11:
            digits = "20" + digits[1:]
        elif len(digits) == 10 and digits[0] == "1":  # Excel dropped the leading 0
            digits = "20" + digits
        elif digits.startswith("20") and len(digits) == 12:
            pass
        else:
            return None, "invalid_phone"
    if digits.startswith("20"):
        if re.fullmatch(r"20(1[0125]\d{8})", digits):
            return "+" + digits, None
        return None, "invalid_phone"
    if 8 <= len(digits) <= 15 and digits[0] != "0":
        return "+" + digits, None
    return None, "invalid_phone"


_TITLES = {"dr", "dr.", "mr", "mr.", "mrs", "mrs.", "ms", "ms.", "eng", "eng.", "prof", "prof.",
           "د", "د.", "دكتور", "دكتورة", "م", "م.", "مهندس", "مهندسة", "أ", "أ.", "استاذ",
           "أستاذ", "استاذة", "أستاذة", "السيد", "السيدة"}
_ARABIC_COMPOUND = {"عبد", "ابو", "أبو", "ام", "أم", "بن", "ابن", "ال"}
_ENGLISH_PARTICLES = {"al", "el", "bin", "ibn", "abu", "abd", "van", "de", "von", "mc"}


def _is_arabic(text):
    return bool(re.search(r"[\u0600-\u06ff]", text))


def split_name(raw):
    """Return (first, last). Arabic compounds like عبد الرحمن stay in the first name."""
    text = unicodedata.normalize("NFKC", raw or "")
    text = re.sub(r"[\u064b-\u0652\u0640]", "", text)  # marks and tatweel
    text = re.sub(r"\s+", " ", text).strip(" ,;|-")
    if "," in text and not _is_arabic(text):  # "Ali, Ahmed"
        last, _, first = text.partition(",")
        text = f"{first.strip()} {last.strip()}".strip()
    parts = [p for p in text.replace("،", " ").split(" ") if p]
    while parts and parts[0].lower() in _TITLES:
        parts.pop(0)
    if not parts:
        return "", ""
    take = 1
    if _is_arabic(text):
        if parts[0] in _ARABIC_COMPOUND and len(parts) > 1:
            take = 2
        if parts[0] == "ال" and len(parts) > 1:
            take = 2
    first = " ".join(parts[:take])
    last = " ".join(parts[take:])
    if not _is_arabic(text) and len(parts) > 2 and parts[-2].lower() in _ENGLISH_PARTICLES:
        last = " ".join(parts[1:])
    return first, last


def _name_from_free_text(line, email, phone_raw):
    rest = line
    if email:
        rest = _EMAIL_RE.sub(" ", rest)
    rest = re.sub(r"[+\d\u0660-\u0669\u06f0-\u06f9][\d\u0660-\u0669\u06f0-\u06f9\s().\-]{6,}", " ", rest)
    rest = re.sub(r"[<>\[\]()\"';,|]", " ", rest)
    return re.sub(r"\s+", " ", rest).strip()


# ------------------------------------------------------------ preview

def _row_from_cells(cells, mapping):
    out = {"email": "", "phone": "", "name": "", "first_name": "", "last_name": ""}
    for i, field in mapping.items():
        if i < len(cells) and cells[i]:
            out[field] = cells[i]
    return out


def normalize_rows(rows, mapping, free_text=False):
    """Turn raw cell rows into dicts with status new / duplicate / invalid. Row numbers start at 1."""
    results = []
    seen_email, seen_phone = {}, {}
    for n, cells in enumerate(rows, start=1):
        if free_text:
            line = cells[0] if cells else ""
            m = _EMAIL_RE.search(line)
            ph = re.search(r"[+\d\u0660-\u0669\u06f0-\u06f9][\d\u0660-\u0669\u06f0-\u06f9\s().\-]{6,}",
                           _EMAIL_RE.sub(" ", line))
            raw = {"email": m.group(0) if m else "", "phone": ph.group(0).strip() if ph else "",
                   "name": _name_from_free_text(line, bool(m), ph), "first_name": "", "last_name": ""}
        else:
            raw = _row_from_cells(cells, mapping)
        errors = []
        email, e_err = normalize_email(raw["email"])
        phone, p_err = normalize_phone(raw["phone"])
        if e_err == "invalid_email":
            errors.append(e_err)
        if p_err == "invalid_phone":
            errors.append(p_err)
        if raw["first_name"] or raw["last_name"]:
            # Both columns: keep every word of the first-name cell (e.g. "Mary Ann").
            first = " ".join(p for p in split_name(raw["first_name"]) if p)
            last = raw["last_name"].strip()
            if not raw["last_name"] and raw["first_name"]:
                first, last = split_name(raw["first_name"])
        else:
            first, last = split_name(raw["name"])
        if not email and not phone and not errors:
            errors.append("no_contact")
        dup_of = None
        if not errors:
            if email and email in seen_email:
                dup_of = seen_email[email]
            elif phone and phone in seen_phone:
                dup_of = seen_phone[phone]
        status = "invalid" if errors else ("duplicate" if dup_of else "new")
        if not errors and dup_of is None:
            if email:
                seen_email[email] = n
            if phone:
                seen_phone[phone] = n
        results.append({
            "row_no": n,
            "status": status,
            "reasons": errors,
            "duplicate_of": dup_of,
            "raw": [c[:CELL_MAX] for c in cells][:MAX_COLS],
            "normalized": {
                "email": email, "phone": phone, "first_name": first, "last_name": last,
                "language": "ar" if _is_arabic(f"{first} {last}") else "en",
            },
        })
    return results


def preview(*, kind, data, sheet=None, max_rows=MAX_ROWS):
    """Parse and normalize. ``kind`` is paste, csv or xlsx. Writes nothing."""
    if kind not in SOURCE_KINDS:
        raise ImportError_("Unknown source. Use paste, csv or xlsx.")
    meta = {"kind": kind}
    if kind == "xlsx":
        if not isinstance(data, (bytes, bytearray)):
            raise ImportError_("Send the .xlsx file as a file upload.")
        rows, sheet_name, names = parse_xlsx(bytes(data), sheet)
        meta.update(sheet=sheet_name, sheets=names)
        delimiter = "xlsx"
    else:
        rows, delimiter = parse_text(data)
        meta["delimiter"] = delimiter
    if not rows:
        raise ImportError_("No rows found.")
    free_text = delimiter is None
    header = detect_header(rows)
    if free_text:  # one column: only a plain label such as "email" counts as a header
        header = bool(_alias_field(rows[0][0]))
    mapping = {} if free_text else map_columns(rows, header)
    if not free_text and not ({"email", "phone"} & set(mapping.values())):
        raise ImportError_("Could not find an email or phone column.")
    body = rows[1:] if header else rows
    if len(body) > max_rows:
        raise ImportError_(f"Too many rows. The limit is {max_rows} per batch.")
    meta.update(
        has_header=header,
        columns={str(i): f for i, f in sorted(mapping.items())},
        header=rows[0] if header else None,
    )
    items = normalize_rows(body, mapping, free_text=free_text)
    counts = {"total": len(items), "new": 0, "duplicate": 0, "invalid": 0}
    for it in items:
        counts[it["status"]] += 1
    return {"meta": meta, "counts": counts, "rows": items}
