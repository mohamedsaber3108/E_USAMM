import io
import zipfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from api.people.models import ImportBatch
from services import people_import as pi

URL = "/api/v1/admin/import/preview/"
PW = "pw-12345-x"


def make_xlsx(sheets):
    """sheets: {name: [[cell, ...], ...]}. Strings are shared strings, ints are numbers."""
    shared, ss = [], {}

    def sid(s):
        if s not in ss:
            ss[s] = len(shared)
            shared.append(s)
        return ss[s]

    def esc(s):
        return s.replace("&", "&amp;").replace("<", "&lt;")

    parts = {}
    sheet_xml = []
    for si, (name, rows) in enumerate(sheets.items(), start=1):
        out = []
        for r, row in enumerate(rows, start=1):
            cells = []
            for c, v in enumerate(row):
                ref = "ABCDEFGH"[c] + str(r)
                if isinstance(v, (int, float)):
                    cells.append(f'<c r="{ref}"><v>{v}</v></c>')
                elif v == "":
                    continue
                else:
                    cells.append(f'<c r="{ref}" t="s"><v>{sid(v)}</v></c>')
            out.append(f'<row r="{r}">{"".join(cells)}</row>')
        parts[f"xl/worksheets/sheet{si}.xml"] = (
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            + "".join(out) + "</sheetData></worksheet>")
        sheet_xml.append((name, si))
    parts["xl/sharedStrings.xml"] = (
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        + "".join(f"<si><t>{esc(s)}</t></si>" for s in shared) + "</sst>")
    parts["xl/workbook.xml"] = (
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
        + "".join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for n, i in sheet_xml)
        + "</sheets></workbook>")
    parts["xl/_rels/workbook.xml.rels"] = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>' for _, i in sheet_xml)
        + "</Relationships>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for k, v in parts.items():
            z.writestr(k, v)
    return buf.getvalue()


def rebuild(book, edit=None, corrupt=None, encrypt=None, prefix_utf16=False):
    """Copy an xlsx and change one thing. edit = {part: new bytes}."""
    edit = dict(edit or {})
    if prefix_utf16:
        text = "<!DOCTYPE x [<!ENTITY a 'b'>]>" + zipfile.ZipFile(io.BytesIO(book)).read(
            "xl/sharedStrings.xml").decode("utf-8")
        edit["xl/sharedStrings.xml"] = b"\xff\xfe" + text.encode("utf-16-le")
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(book)) as src, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as dst:
        for n in src.namelist():
            dst.writestr(n, edit.get(n, src.read(n)))
    out = bytearray(buf.getvalue())
    if corrupt:  # flip bytes inside the compressed data of one part
        info = zipfile.ZipFile(io.BytesIO(bytes(out))).getinfo(corrupt)
        start = info.header_offset + 30 + len(info.filename)
        for i in range(start, start + min(info.compress_size, 20)):
            out[i] ^= 0xFF
    if encrypt:  # set the "encrypted" flag bit in the central directory entry
        pos = bytes(out).rfind(b"PK\x01\x02" + b"")
        while pos != -1:
            name_len = int.from_bytes(out[pos + 28:pos + 30], "little")
            if bytes(out[pos + 46:pos + 46 + name_len]).decode() == encrypt:
                out[pos + 8] |= 1
            pos = bytes(out).rfind(b"PK\x01\x02", 0, pos)
    return bytes(out)


class NormalizerTests(SimpleTestCase):
    def test_email(self):
        self.assertEqual(pi.normalize_email("  Ahmed.Ali@Example.COM "), ("ahmed.ali@example.com", None))
        self.assertEqual(pi.normalize_email("Ali <ali@x.org>")[0], "ali@x.org")
        self.assertEqual(pi.normalize_email("not-an-email")[1], "invalid_email")
        self.assertEqual(pi.normalize_email("a..b@x.com")[1], "invalid_email")
        self.assertEqual(pi.normalize_email("")[1], "missing")

    def test_egyptian_phones(self):
        for raw in ("01012345678", "+201012345678", "00201012345678", "201012345678",
                    "010 1234 5678", "010-1234-5678", "1012345678", "1012345678.0",
                    "٠١٠١٢٣٤٥٦٧٨"):
            self.assertEqual(pi.normalize_phone(raw), ("+201012345678", None), raw)
        self.assertEqual(pi.normalize_phone("01512345678")[0], "+201512345678")
        for bad in ("0101234", "01312345678", "abc", "02 2345 6789"):
            self.assertEqual(pi.normalize_phone(bad)[1], "invalid_phone", bad)
        self.assertEqual(pi.normalize_phone("+447911123456")[0], "+447911123456")
        self.assertEqual(pi.normalize_phone("")[1], "missing")

    def test_names(self):
        self.assertEqual(pi.split_name("Ahmed Mohamed Ali"), ("Ahmed", "Mohamed Ali"))
        self.assertEqual(pi.split_name("Dr. Sara Hassan"), ("Sara", "Hassan"))
        self.assertEqual(pi.split_name("Hassan, Sara"), ("Sara", "Hassan"))
        self.assertEqual(pi.split_name("Omar"), ("Omar", ""))
        self.assertEqual(pi.split_name("أحمد محمد علي"), ("أحمد", "محمد علي"))
        self.assertEqual(pi.split_name("عبد الرحمن سعيد"), ("عبد الرحمن", "سعيد"))
        self.assertEqual(pi.split_name("د. منى  حسن"), ("منى", "حسن"))
        self.assertEqual(pi.split_name("مُحَمَّد علي"), ("محمد", "علي"))


class ParserTests(SimpleTestCase):
    def test_csv_with_header_and_arabic(self):
        text = "الاسم,البريد الإلكتروني,الموبايل\nأحمد محمد,a@x.com,01012345678\nSara Hassan,s@x.com,01112345678\n"
        out = pi.preview(kind="csv", data=text)
        self.assertEqual(out["counts"], {"total": 2, "new": 2, "duplicate": 0, "invalid": 0})
        self.assertTrue(out["meta"]["has_header"])
        r = out["rows"][0]["normalized"]
        self.assertEqual((r["first_name"], r["last_name"], r["phone"], r["language"]),
                         ("أحمد", "محمد", "+201012345678", "ar"))

    def test_semicolon_and_bytes_with_bom(self):
        data = "\ufeffname;email\nAli Omar;ali@x.com\n".encode("utf-8")
        out = pi.preview(kind="csv", data=data)
        self.assertEqual(out["meta"]["delimiter"], ";")
        self.assertEqual(out["rows"][0]["normalized"]["email"], "ali@x.com")

    def test_messy_paste_no_header(self):
        text = "Ahmed Ali, ahmed@x.com, 010 1234 5678\n\nSara Hassan, sara@x.com, 01112345678\nbad row, nothing\n"
        out = pi.preview(kind="paste", data=text)
        self.assertFalse(out["meta"]["has_header"])
        self.assertEqual(out["counts"]["new"], 2)
        self.assertEqual(out["counts"]["invalid"], 1)
        self.assertEqual(out["rows"][2]["reasons"], ["invalid_email"])
        out = pi.preview(kind="csv", data="name,email\nAli,\nOmar,o@x.com\n")
        self.assertEqual(out["rows"][0]["reasons"], ["no_contact"])

    def test_free_text_lines(self):
        text = "Ahmed Ali <ahmed@x.com> 01012345678\nعمر خالد omar@x.com\n"
        out = pi.preview(kind="paste", data=text)
        self.assertIsNone(out["meta"]["delimiter"])
        a, b = (r["normalized"] for r in out["rows"])
        self.assertEqual((a["email"], a["phone"], a["first_name"], a["last_name"]),
                         ("ahmed@x.com", "+201012345678", "Ahmed", "Ali"))
        self.assertEqual((b["email"], b["first_name"], b["language"]), ("omar@x.com", "عمر", "ar"))

    def test_in_file_duplicates(self):
        text = ("name,email,phone\nA One,a@x.com,01012345678\nA Two,A@X.com,01199999999\n"
                "B,b@x.com,+201012345678\nC,c@x.com,01155555555\n")
        out = pi.preview(kind="csv", data=text)
        st = [r["status"] for r in out["rows"]]
        self.assertEqual(st, ["new", "duplicate", "duplicate", "new"])
        self.assertEqual(out["rows"][1]["duplicate_of"], 1)
        self.assertEqual(out["rows"][2]["duplicate_of"], 1)

    def test_invalid_reasons(self):
        out = pi.preview(kind="csv", data="email,phone\nbad,\nok@x.com,123\n")
        self.assertEqual(out["rows"][0]["reasons"], ["invalid_email"])
        self.assertEqual(out["rows"][1]["reasons"], ["invalid_phone"])

    def test_row_cap(self):
        text = "email\n" + "\n".join(f"u{i}@x.com" for i in range(2001))
        with self.assertRaises(pi.ImportError_):
            pi.preview(kind="csv", data=text)
        text = "email\n" + "\n".join(f"u{i}@x.com" for i in range(2000))
        self.assertEqual(pi.preview(kind="csv", data=text)["counts"]["total"], 2000)

    def test_xlsx_sheet_pick_and_numeric_phone(self):
        book = make_xlsx({
            "Notes": [["nothing here"]],
            "People": [["Name", "Email", "Phone"],
                       ["أحمد علي", "a@x.com", 1012345678],
                       ["Sara Hassan", "s@x.com", "01112345678"]],
        })
        self.assertEqual(pi.xlsx_sheets(book), ["Notes", "People"])
        out = pi.preview(kind="xlsx", data=book, sheet="People")
        self.assertEqual(out["meta"]["sheet"], "People")
        self.assertEqual(out["rows"][0]["normalized"]["phone"], "+201012345678")
        self.assertEqual(out["rows"][1]["normalized"]["last_name"], "Hassan")
        self.assertEqual(pi.preview(kind="xlsx", data=book, sheet=1)["counts"]["total"], 2)
        with self.assertRaises(pi.ImportError_):
            pi.preview(kind="xlsx", data=book, sheet="Nope")

    def test_xlsx_bad_and_unsafe(self):
        with self.assertRaises(pi.ImportError_):
            pi.preview(kind="xlsx", data=b"not a zip")
        book = make_xlsx({"S": [["email"], ["a@x.com"]]})
        buf = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(book)) as src, zipfile.ZipFile(buf, "w") as dst:
            for n in src.namelist():
                body = src.read(n)
                if n == "xl/sharedStrings.xml":
                    body = b'<!DOCTYPE x [<!ENTITY a "b">]>' + body
                dst.writestr(n, body)
        with self.assertRaises(pi.ImportError_):
            pi.preview(kind="xlsx", data=buf.getvalue())

    def test_dtd_and_entities_refused_everywhere(self):
        book = make_xlsx({"S": [["email"], ["a@x.com"]]})
        sst = zipfile.ZipFile(io.BytesIO(book)).read("xl/sharedStrings.xml")
        sheet = zipfile.ZipFile(io.BytesIO(book)).read("xl/worksheets/sheet1.xml")
        cases = {
            "padded": ("xl/sharedStrings.xml", b"<?xml version='1.0'?><!-- " + b"x" * 5000
                       + b" --><!DOCTYPE x>" + sst),
            "entity": ("xl/sharedStrings.xml", b"<!ENTITY a 'b'>" + sst),
            "entity_in_doctype_late": ("xl/sharedStrings.xml", b"<!-- " + b"y" * 70000
                                       + b" --><!DOCTYPE x [<!ENTITY a 'b'>]>" + sst),
            "sheet_doctype": ("xl/worksheets/sheet1.xml", b"<!DOCTYPE x>" + sheet),
        }
        for label, (part, body) in cases.items():
            with self.assertRaises(pi.ImportError_, msg=label):
                pi.preview(kind="xlsx", data=rebuild(book, edit={part: body}))
        utf16 = ("<!DOCTYPE x [<!ENTITY a 'b'>]>" + sst.decode()).encode("utf-16")
        with self.assertRaises(pi.ImportError_):
            pi.preview(kind="xlsx", data=rebuild(book, edit={"xl/sharedStrings.xml": utf16}))

    def test_zip_limits(self):
        book = make_xlsx({"S": [["email"], ["a@x.com"]]})
        big = b"<sst>" + b"A" * (2 * 1024 * 1024) + b"</sst>"  # packs far below 100x
        with self.assertRaises(pi.ImportError_):
            pi.preview(kind="xlsx", data=rebuild(book, edit={"xl/sharedStrings.xml": big}))
        buf = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(book)) as src, zipfile.ZipFile(buf, "w") as dst:
            for n in src.namelist():
                dst.writestr(n, src.read(n))
            for i in range(pi.MAX_ENTRIES + 1):
                dst.writestr(f"extra/{i}.txt", b"x")
        with self.assertRaises(pi.ImportError_):
            pi.preview(kind="xlsx", data=buf.getvalue())

    def test_sheet_stops_after_row_cap(self):
        rows = [["email"]] + [[f"u{i}@x.com"] for i in range(2500)]
        book = make_xlsx({"S": rows})
        with self.assertRaises(pi.ImportError_) as cm:
            pi.preview(kind="xlsx", data=book)
        self.assertIn("Too many rows", str(cm.exception))
        parsed, _, _ = pi.parse_xlsx(book)
        self.assertEqual(len(parsed), pi.MAX_ROWS + 2)

    def test_bad_sheet_argument(self):
        book = make_xlsx({"S": [["email"], ["a@x.com"]]})
        for bad in ("\u00b2", "9" * 5000, ["a"], True):
            with self.assertRaises(pi.ImportError_):
                pi.parse_xlsx(book, bad)

    def test_long_csv_cell_is_import_error(self):
        with self.assertRaises(pi.ImportError_):
            pi.preview(kind="csv", data="email,note\na@x.com," + "x" * 200000 + "\n")

    def test_multi_word_first_name_kept_with_two_name_columns(self):
        out = pi.preview(kind="csv", data="first name,last name,email\nMary Ann,Smith,m@x.com\n")
        n = out["rows"][0]["normalized"]
        self.assertEqual((n["first_name"], n["last_name"]), ("Mary Ann", "Smith"))

    def test_no_contact_column(self):
        with self.assertRaises(pi.ImportError_):
            pi.preview(kind="csv", data="color,size\nred,big\nblue,small\n")


@override_settings(PEOPLE_IMPORT_ENABLED=True)
class PreviewApiTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        self.client = APIClient()

    def test_anonymous_and_non_staff_refused(self):
        self.assertIn(self.client.post(URL, {"text": "a@x.com"}, format="json").status_code, (401, 403))
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.post(URL, {"text": "a@x.com"}, format="json").status_code, 403)

    def test_paste_preview_writes_nothing(self):
        User = get_user_model()
        before = User.objects.count()
        self.client.force_authenticate(self.staff)
        r = self.client.post(URL, {"text": "name,email,phone\nAli Omar,ali@x.com,01012345678\n"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["rows"][0]["normalized"]["phone"], "+201012345678")
        self.assertEqual(User.objects.count(), before)
        self.assertEqual(ImportBatch.objects.count(), 0)

    def test_xlsx_upload(self):
        self.client.force_authenticate(self.staff)
        book = make_xlsx({"A": [["email"], ["a@x.com"]], "B": [["email"], ["b@x.com"], ["c@x.com"]]})
        f = SimpleUploadedFile("people.xlsx", book)
        r = self.client.post(URL, {"file": f, "sheet": "B"}, format="multipart")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["counts"]["total"], 2)

    def test_bad_input_is_400(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post(URL, {}, format="json").status_code, 400)
        f = SimpleUploadedFile("x.pdf", b"%PDF")
        self.assertEqual(self.client.post(URL, {"file": f}, format="multipart").status_code, 400)
        r = self.client.post(URL, {"text": "color,size\nred,big\n"}, format="json")
        self.assertEqual(r.status_code, 400)

    @override_settings(PEOPLE_IMPORT_ENABLED=False)
    def test_flag_off_is_404_for_signed_in_and_401_for_anonymous(self):
        self.assertIn(self.client.post(URL, {"text": "a@x.com"}, format="json").status_code, (401, 403))
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post(URL, {"text": "a@x.com"}, format="json").status_code, 404)
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.post(URL, {"text": "a@x.com"}, format="json").status_code, 404)

    def test_json_list_body_is_400(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post(URL, ["a@x.com"], format="json").status_code, 400)

    def test_bad_sheet_values_are_400(self):
        self.client.force_authenticate(self.staff)
        book = make_xlsx({"A": [["email"], ["a@x.com"]]})
        for bad in ("\u00b2", "9" * 5000, "Nope", "5"):
            f = SimpleUploadedFile("p.xlsx", book)
            r = self.client.post(URL, {"file": f, "sheet": bad}, format="multipart")
            self.assertEqual(r.status_code, 400, bad[:10])
        r = self.client.post(URL, {"file": SimpleUploadedFile("p.xlsx", book), "sheet": ["a"]}, format="multipart")
        self.assertEqual(r.status_code, 400)

    def test_bad_files_are_400(self):
        self.client.force_authenticate(self.staff)
        cases = {
            "corrupt.xlsx": rebuild(make_xlsx({"S": [["email"], ["a@x.com"]]}), corrupt="xl/worksheets/sheet1.xml"),
            "enc.xlsx": rebuild(make_xlsx({"S": [["email"], ["a@x.com"]]}), encrypt="xl/workbook.xml"),
            "big.csv": b"email,note\na@x.com," + b"x" * 200000 + b"\n",
        }
        for name, body in cases.items():
            r = self.client.post(URL, {"file": SimpleUploadedFile(name, body)}, format="multipart")
            self.assertEqual(r.status_code, 400, name)
        r = self.client.post(URL, {"text": "email,note\na@x.com," + "x" * 200000 + "\n"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_dtd_in_utf16_part_is_400(self):
        self.client.force_authenticate(self.staff)
        r = self.client.post(URL, {"file": SimpleUploadedFile("d.xlsx", rebuild(
            make_xlsx({"S": [["email"], ["a@x.com"]]}), prefix_utf16=True))}, format="multipart")
        self.assertEqual(r.status_code, 400)

    def test_flag_default_is_off(self):
        from django.conf import settings
        with override_settings():
            del settings.PEOPLE_IMPORT_ENABLED
            self.client.force_authenticate(self.staff)
            self.assertEqual(self.client.post(URL, {"text": "a@x.com"}, format="json").status_code, 404)
