"""P27-08a: H5P package checks, safe extraction, signed path-prefix token.

Nothing here runs package code. A package is only unpacked after every check passes. Files go to a
private folder (settings.H5P_STORAGE_ROOT, default BASE_DIR/private_h5p), never under MEDIA_ROOT, so
the web server cannot hand them out without the signed token.

shortcut: the unpacked size cap is 4x the zip cap (no per-file cap), raise or split if real packages need it.
"""

import hashlib
import hmac
import json
import posixpath
import re
import stat
import time
import zipfile
from pathlib import Path

from django.conf import settings

ALLOWED_EXT = {
    ".js", ".css", ".json",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp3", ".mp4", ".webm", ".ogg", ".wav", ".woff", ".woff2", ".vtt",
}
# Listed for the reason text only. The allowlist already refuses them (allowlist wins).
BLOCKED_EXT = {".html", ".htm", ".svg", ".php", ".py", ".sh", ".exe", ".dll", ".so", ".bat", ".jar"}
ALLOWED_MAIN = (
    # Five allowed types. (The plan text for P27-08a said "six" but named five: the plan wording is wrong, fix it there.)
    "H5P.InteractiveVideo", "H5P.BranchingScenario", "H5P.DragAndDrop", "H5P.MultiChoice", "H5P.Blanks",
)
INLINE_EXT = {".js", ".css", ".json", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp3", ".mp4", ".webm", ".ogg",
              ".wav", ".woff", ".woff2"}  # served inline; everything else is a download (.vtt)
# Reason code -> (English, Arabic). A code with a ":detail" suffix uses the part before the colon.
REASON_TEXT = {
    "licence_required": ("A licence is required.", "الترخيص مطلوب."),
    "source_required": ("A source link is required.", "رابط المصدر مطلوب."),
    "licence_gpl": ("GPL, AGPL and LGPL licences are not accepted.", "تراخيص GPL وAGPL وLGPL غير مقبولة."),
    "too_large": ("The file is too large.", "الملف كبير جدا."),
    "unpacked_too_large": ("The unpacked content is too large.", "المحتوى بعد فك الضغط كبير جدا."),
    "too_many_files": ("The package has too many files.", "الحزمة تحتوي على ملفات كثيرة جدا."),
    "not_a_zip": ("This is not a valid H5P zip file.", "هذا ليس ملف H5P مضغوطا صالحا."),
    "unsafe_path": ("A file path is not safe.", "مسار ملف غير آمن."),
    "symlink": ("Links inside the package are not allowed.", "الروابط الرمزية داخل الحزمة غير مسموحة."),
    "file_type": ("A file type is not allowed.", "نوع ملف غير مسموح."),
    "h5p_json_missing": ("h5p.json is missing.", "ملف h5p.json مفقود."),
    "h5p_json_invalid": ("h5p.json is not valid.", "ملف h5p.json غير صالح."),
    "main_library_not_allowed": ("This content type is not allowed.", "نوع المحتوى هذا غير مسموح."),
    "dependencies_missing": ("The library list is missing.", "قائمة المكتبات مفقودة."),
    "dependency_invalid": ("A library entry is not valid.", "إدخال مكتبة غير صالح."),
    "library_not_allowed": ("A library is not on the allowed list.", "مكتبة ليست في القائمة المسموحة."),
    "licence_not_allowed": ("Only CC BY or CC0 content is accepted.", "يُقبل فقط محتوى CC BY أو CC0."),
    "package_licence_missing": ("The package does not state a licence.", "الحزمة لا تذكر ترخيصا."),
    "package_licence_not_allowed": (
        "The package licence is not CC BY or CC0.", "ترخيص الحزمة ليس CC BY أو CC0."),
    "unpack_failed": ("The package could not be unpacked.", "تعذر فك ضغط الحزمة."),
    "rejected_by_reviewer": ("A reviewer rejected this package.", "رفض المراجع هذه الحزمة."),
}


def reason_text(code):
    en, ar = REASON_TEXT.get(str(code).split(":", 1)[0], (str(code), str(code)))
    return {"code": code, "en": en, "ar": ar}


# Non-reason error codes of the H5P views (400/402/403/409): code -> (English, Arabic).
ERROR_TEXT = {
    "file_required": ("A file is required.", "الملف مطلوب."),
    "duplicate": ("This package was already uploaded.", "تم رفع هذه الحزمة من قبل."),
    "not_draft": ("Only a draft can be approved.", "يمكن اعتماد المسودة فقط."),
    "files_missing": ("The package files are missing. Upload the package again.",
                      "ملفات الحزمة مفقودة. ارفع الحزمة مرة أخرى."),
    "not_enrolled": ("You are not enrolled in this course.", "أنت غير مسجل في هذه الدورة."),
    "entitlement_required": ("This content is not included in your plan.", "هذا المحتوى غير مشمول في خطتك."),
}


def error_text(code):
    en, ar = ERROR_TEXT.get(code) or REASON_TEXT.get(code) or (code, code)
    return {"code": code, "en": en, "ar": ar}


# The licence the admin attests for the package: CC BY (any version, no SA/NC/ND) or CC0.
ALLOWED_LICENCE = re.compile(r"^(CC[ -]BY([ -][1-4]\.\d)?|CC0([ -]1\.0)?)$", re.IGNORECASE)
DEP_FIELDS = ("preloadedDependencies", "editorDependencies", "dynamicDependencies")
UNDISCLOSED = {"u", ""}  # H5P's "undisclosed" marker in per-content metadata

TOKEN_TTL_SECONDS = 3600
UNPACK_FACTOR = 4

CSP = (
    "sandbox allow-scripts; default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "media-src 'self'; font-src 'self'; frame-ancestors 'self'"
)


def storage_root():
    return Path(getattr(settings, "H5P_STORAGE_ROOT", None) or Path(settings.BASE_DIR) / "private_h5p")


def package_dir(package_id):
    return storage_root() / str(int(package_id))


def _bad_name(name):
    if not name or "\x00" in name or "\\" in name or name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        return True
    return any(part in ("..", "") for part in name.rstrip("/").split("/"))


def _licence_bad(text):
    return isinstance(text, str) and "gpl" in text.lower()  # GPL, AGPL and LGPL (LGPL: default rejected)


def _lib_label(dep):
    return f"{dep.get('machineName')} {dep.get('majorVersion')}.{dep.get('minorVersion')}"


def inspect(upload, licence, source_url):
    """Check a zip file object. Return (reasons, info). Empty reasons means every check passed.

    info: {"sha256", "title", "main_library", "library_list"}. Nothing is written to disk here.
    """
    reasons = []
    info = {"sha256": "", "title": "", "main_library": "", "library_list": [],
            "package_licence": "", "author": "", "attribution_source": "", "licence_url": ""}
    max_zip = int(settings.H5P_MAX_ZIP_MB) * 1024 * 1024
    max_files = int(settings.H5P_MAX_FILES)
    if not (licence or "").strip():
        reasons.append("licence_required")
    if not (source_url or "").strip():
        reasons.append("source_required")
    if _licence_bad(licence):
        reasons.append("licence_gpl")
    elif (licence or "").strip() and not ALLOWED_LICENCE.match(licence.strip()):
        reasons.append("licence_not_allowed")  # owner default (plan Q9): only CC BY or CC0
    size = getattr(upload, "size", 0) or 0
    if size > max_zip:
        reasons.append("too_large")
        return reasons, info
    upload.seek(0)
    data = upload.read(max_zip + 1)
    if len(data) > max_zip:
        reasons.append("too_large")
        return reasons, info
    info["sha256"] = hashlib.sha256(data).hexdigest()
    import io

    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        reasons.append("not_a_zip")
        return reasons, info
    with zf:
        members = [m for m in zf.infolist() if not m.is_dir()]
        if len(members) > max_files:
            reasons.append("too_many_files")
            return reasons, info
        if sum(m.file_size for m in members) > max_zip * UNPACK_FACTOR:
            reasons.append("unpacked_too_large")
            return reasons, info
        for m in members:
            if _bad_name(m.filename):
                reasons.append(f"unsafe_path:{m.filename[:80]}")
            elif stat.S_ISLNK(m.external_attr >> 16):
                reasons.append(f"symlink:{m.filename[:80]}")
            else:
                ext = posixpath.splitext(m.filename)[1].lower()
                if ext not in ALLOWED_EXT:
                    reasons.append(f"file_type:{m.filename[:80]}")
        names = {m.filename for m in members}
        if "h5p.json" not in names:
            reasons.append("h5p_json_missing")
            return reasons, info
        try:
            meta = json.loads(zf.read("h5p.json").decode("utf-8"))
            assert isinstance(meta, dict)
        except Exception:  # noqa: BLE001
            reasons.append("h5p_json_invalid")
            return reasons, info
        info["title"] = str(meta.get("title") or "")[:200]
        main = meta.get("mainLibrary")
        info["main_library"] = main if isinstance(main, str) else ""
        if main not in ALLOWED_MAIN:
            reasons.append("main_library_not_allowed")
        allow = {str(x) for x in getattr(settings, "H5P_LIBRARY_ALLOWLIST", [])}
        pre = meta.get("preloadedDependencies")
        if not isinstance(pre, list) or not pre:
            reasons.append("dependencies_missing")
        # Every dependency field is checked, not only the preloaded one (editor and dynamic libraries too).
        _check_deps(meta, allow, reasons, info["library_list"])
        _check_package_licence(meta, reasons)
        content_meta = {}
        for name in sorted(names):
            if name.endswith("library.json") or name == "content/content.json":
                try:
                    obj = json.loads(zf.read(name).decode("utf-8"))
                except Exception:  # noqa: BLE001
                    continue
                if not isinstance(obj, dict):
                    continue
                if name == "content/content.json":
                    content_meta = obj.get("metadata") if isinstance(obj.get("metadata"), dict) else {}
                    _check_content_licence(content_meta, reasons)
                else:
                    if _licence_bad(obj.get("license")):
                        reasons.append("licence_gpl")
                    _check_deps(obj, allow, reasons, None)
        info.update(_attribution(meta, content_meta))
    return list(dict.fromkeys(reasons)), info


def _check_deps(obj, allow, reasons, label_list):
    for field in DEP_FIELDS:
        deps = obj.get(field)
        if deps is None:
            continue
        if not isinstance(deps, list):
            reasons.append("dependency_invalid")
            continue
        for dep in deps:
            if not isinstance(dep, dict):
                reasons.append("dependency_invalid")
                continue
            label = _lib_label(dep)
            if label_list is not None and label not in label_list:
                label_list.append(label)
            if label not in allow:
                reasons.append(f"library_not_allowed:{label[:80]}")


def _licence_text(obj):
    """The licence a package states about itself, for example "CC BY 4.0". Empty when it states none."""
    lic = obj.get("license")
    if not isinstance(lic, str) or not lic.strip():
        return ""
    lic = lic.strip()
    if lic.lower() in UNDISCLOSED:
        return ""  # "U" means undisclosed, whatever version sits next to it
    ver = obj.get("licenseVersion")
    if isinstance(ver, str) and ver.strip() and ver.strip() not in lic:
        lic = f"{lic} {ver.strip()}"
    return lic


def _check_package_licence(meta, reasons):
    """Owner default Q9: the package's own h5p.json licence must be CC BY or CC0, whatever the form says."""
    lic = _licence_text(meta)
    if _licence_bad(lic):
        reasons.append("licence_gpl")
    if not lic or lic.lower() in UNDISCLOSED:
        reasons.append("package_licence_missing")
    elif not ALLOWED_LICENCE.match(lic):
        reasons.append("package_licence_not_allowed")


def _check_content_licence(content_meta, reasons):
    """Per-content metadata: when it names a licence (not "undisclosed"), it must be CC BY or CC0 too."""
    lic = _licence_text(content_meta)
    if _licence_bad(lic):
        reasons.append("licence_gpl")
    elif lic.lower() not in UNDISCLOSED and not ALLOWED_LICENCE.match(lic):
        reasons.append("package_licence_not_allowed")


def _http_url(value):
    value = value.strip()[:500] if isinstance(value, str) else ""
    return value if re.match(r"^https?://", value, re.IGNORECASE) else ""


def _attribution(meta, content_meta):
    """The package's own attribution data. Nothing is invented: a missing field stays empty."""
    authors = meta.get("authors") or content_meta.get("authors")
    names = []
    if isinstance(authors, list):
        names = [str(a["name"]).strip() for a in authors if isinstance(a, dict) and str(a.get("name") or "").strip()]
    return {
        "package_licence": _licence_text(meta)[:100],
        "author": ", ".join(names)[:300],
        "attribution_source": _http_url(meta.get("source") or content_meta.get("source")),
        "licence_url": _http_url(meta.get("licenseUrl") or meta.get("licenceUrl")),
    }


def unpack(upload, package_id):
    """Extract a package that passed inspect(). Counts real bytes, writes only inside the package folder."""
    import io

    dest = package_dir(package_id).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    upload.seek(0)
    cap = int(settings.H5P_MAX_ZIP_MB) * 1024 * 1024 * UNPACK_FACTOR
    written = 0
    with zipfile.ZipFile(io.BytesIO(upload.read())) as zf:
        for m in zf.infolist():
            if m.is_dir():
                continue
            target = (dest / m.filename).resolve()
            if dest not in target.parents:
                raise ValueError("unsafe path")
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(m) as src, open(target, "wb") as out:
                while True:
                    chunk = src.read(65536)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > cap:
                        raise ValueError("unpacked too large")
                    out.write(chunk)


# ---- signed path-prefix token ----------------------------------------------------------------


def _sig(package_id, sha256, expires):
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, f"h5p:{int(package_id)}:{sha256}:{int(expires)}".encode(), hashlib.sha256).hexdigest()


def make_token(package, now=None):
    expires = int((now if now is not None else time.time()) + TOKEN_TTL_SECONDS)
    return f"{package.pk}-{expires}-{_sig(package.pk, package.sha256, expires)}", expires


def parse_token(token, sha256, now=None):
    """Return the package id for a good token, else None. Constant-time compare, expiry checked."""
    try:
        pid, expires, sig = token.split("-")
        pid, expires = int(pid), int(expires)
    except (ValueError, AttributeError):
        return None
    if expires < (now if now is not None else time.time()):
        return None
    if not hmac.compare_digest(sig, _sig(pid, sha256, expires)):
        return None
    return pid


def resolve_file(package_id, rel_path):
    """Return a Path inside the package folder, or None (outside, missing, or not a file)."""
    if _bad_name(rel_path):
        return None
    base = package_dir(package_id).resolve()
    target = (base / rel_path).resolve()
    if base not in target.parents or not target.is_file():
        return None
    return target
