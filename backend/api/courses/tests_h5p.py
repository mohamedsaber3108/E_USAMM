"""P27-08a: H5P packages. Validation, approve-and-serve, signed path-prefix token, flag and auth order."""

import io
import json
import os
import shutil
import stat
import tempfile
import zipfile
from unittest import mock

from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.courses.models import Course, CourseEnrollment, H5PPackage, H5PXapiEvent
from api.courses.tests_journey_models import JourneyModelsBase, User
from services import h5p_package, learner_data_registry

PW = "Str0ng-Test-Pass!42"
LIBS = ["H5P.MultiChoice 1.16"]


def base_meta():
    return {
        "title": "Quiz", "mainLibrary": "H5P.MultiChoice", "license": "CC BY", "licenseVersion": "4.0",
        "authors": [{"name": "Ada Author", "role": "Author"}], "source": "https://example.com/original",
        "preloadedDependencies": [{"machineName": "H5P.MultiChoice", "majorVersion": 1, "minorVersion": 16}],
    }


def make_zip(overrides=None, drop=(), extra=None, h5p=None):
    """A small valid package as bytes. `overrides` replaces files, `drop` removes them, `extra` adds names."""
    meta = base_meta()
    meta.update(h5p or {})
    files = {
        "h5p.json": json.dumps(meta).encode(),
        "content/content.json": json.dumps({"metadata": {"license": "CC BY"}}).encode(),
        "H5P.MultiChoice-1.16/library.json": json.dumps({"license": "MIT"}).encode(),
        "H5P.MultiChoice-1.16/lib.js": b"var a = 1;",
        "images/a.png": b"\x89PNG",
        "captions/en.vtt": b"WEBVTT",
    }
    files.update(overrides or {})
    for name in drop:
        files.pop(name, None)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in {**files, **(extra or {})}.items():
            zf.writestr(name, data)
    return buf.getvalue()


def upload(data, name="p.h5p"):
    return SimpleUploadedFile(name, data, content_type="application/zip")


BASE = dict(H5P_EMBED_ENABLED=True, H5P_LIBRARY_ALLOWLIST=LIBS, H5P_MAX_ZIP_MB=1, H5P_MAX_FILES=50)


class H5PBase(JourneyModelsBase):
    def setUp(self):
        super().setUp()
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        patcher = override_settings(H5P_STORAGE_ROOT=self.tmp, **BASE)
        patcher.enable()
        self.addCleanup(patcher.disable)
        self.admin = User.objects.create_superuser(email="root@t.com", password=PW)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        CourseEnrollment.objects.create(user=self.learner, course=self.course)
        self.api = APIClient()
        self.api.force_authenticate(self.admin)
        self.learner_api = APIClient()
        self.learner_api.force_authenticate(self.learner)
        self.list_url = f"/api/v1/admin/courses/{self.course.pk}/h5p/"

    def post_pkg(self, data=None, licence="CC BY 4.0", source="https://example.com/q", client=None, course_url=None):
        body = {"file": upload(data if data is not None else make_zip()), "licence": licence, "source_url": source}
        return (client or self.api).post(course_url or self.list_url, body, format="multipart")

    def approved(self, data=None):
        resp = self.post_pkg(data)
        self.assertEqual(resp.status_code, 201, resp.content)
        pkg = H5PPackage.objects.get(pk=resp.json()["id"])
        self.assertEqual(self.api.post(f"/api/v1/admin/h5p/{pkg.pk}/approve/").status_code, 200)
        pkg.refresh_from_db()
        return pkg

    def mint(self, pkg, client=None, course=None):
        with mock.patch("api.courses.access_gate.feature_on", return_value=True):
            return (client or self.learner_api).get(f"/api/v1/courses/{(course or self.course).slug}/h5p/{pkg.pk}/url/")


class UploadValidationTests(H5PBase):
    def reasons(self, resp):
        self.assertEqual(resp.status_code, 400, resp.content)
        return resp.json()["reject_reasons"]

    def test_valid_package_is_draft_and_unpacked(self):
        resp = self.post_pkg()
        self.assertEqual(resp.status_code, 201, resp.content)
        body = resp.json()
        self.assertEqual((body["status"], body["main_library"], body["library_list"]), ("draft", "H5P.MultiChoice", LIBS))
        self.assertEqual(len(body["sha256"]), 64)
        self.assertTrue((h5p_package.package_dir(body["id"]) / "H5P.MultiChoice-1.16" / "lib.js").is_file())
        self.assertEqual(body["attested_by"], self.admin.pk)

    def test_zip_slip_and_absolute_paths_rejected_and_nothing_written(self):
        for bad in ("../evil.js", "/abs.js", "a/../../evil.js", "c:/win.js", "a\\b.js"):
            resp = self.post_pkg(make_zip(extra={bad: b"x"}))
            self.assertTrue(any(r.startswith("unsafe_path") for r in self.reasons(resp)), bad)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "evil.js")))
        self.assertEqual(H5PPackage.objects.filter(status="draft").count(), 0)

    def test_symlink_rejected(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("h5p.json", "{}")
            info = zipfile.ZipInfo("link.js")
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            zf.writestr(info, "/etc/passwd")
        self.assertTrue(any(r.startswith("symlink") for r in self.reasons(self.post_pkg(buf.getvalue()))))

    def test_file_types_outside_the_allowlist_rejected(self):
        for name in ("x.html", "x.htm", "x.svg", "x.php", "x.py", "x.sh", "x.exe", "x.dll", "x.so", "x.bat", "x.jar",
                     "x.txt", "noext", "x.JS.html"):
            resp = self.post_pkg(make_zip(extra={name: b"x"}))
            self.assertTrue(any(r.startswith("file_type") for r in self.reasons(resp)), name)

    def test_oversize_and_too_many_files_and_not_a_zip(self):
        self.assertIn("too_large", self.reasons(self.post_pkg(os.urandom(1024 * 1024 + 10))))
        with override_settings(H5P_MAX_FILES=3):
            self.assertIn("too_many_files", self.reasons(self.post_pkg()))
        self.assertIn("not_a_zip", self.reasons(self.post_pkg(b"not a zip")))

    def test_unpacked_size_cap(self):
        resp = self.post_pkg(make_zip(extra={"big.json": b"0" * (5 * 1024 * 1024)}))  # compresses small
        self.assertIn("unpacked_too_large", self.reasons(resp))

    def test_library_and_main_type_checks(self):
        dep = [{"machineName": "H5P.Evil", "majorVersion": 1, "minorVersion": 0}]
        self.assertIn("library_not_allowed:H5P.Evil 1.0", self.reasons(self.post_pkg(make_zip(h5p={"preloadedDependencies": dep}))))
        old = [{"machineName": "H5P.MultiChoice", "majorVersion": 1, "minorVersion": 15}]
        self.assertTrue(any(r.startswith("library_not_allowed") for r in self.reasons(self.post_pkg(make_zip(h5p={"preloadedDependencies": old})))))
        self.assertIn("main_library_not_allowed", self.reasons(self.post_pkg(make_zip(h5p={"mainLibrary": "H5P.Other"}))))
        self.assertIn("h5p_json_missing", self.reasons(self.post_pkg(make_zip(drop=("h5p.json",)))))

    def test_gpl_agpl_lgpl_licences_rejected_everywhere(self):
        self.assertIn("licence_gpl", self.reasons(self.post_pkg(licence="GPL-3.0")))
        self.assertIn("licence_gpl", self.reasons(self.post_pkg(licence="LGPL 2.1")))
        self.assertIn("licence_gpl", self.reasons(self.post_pkg(make_zip(h5p={"license": "AGPL"}))))
        lib = {"H5P.MultiChoice-1.16/library.json": json.dumps({"license": "GPL"}).encode()}
        self.assertIn("licence_gpl", self.reasons(self.post_pkg(make_zip(overrides=lib))))
        content = {"content/content.json": json.dumps({"metadata": {"license": "GPL"}}).encode()}
        self.assertIn("licence_gpl", self.reasons(self.post_pkg(make_zip(overrides=content))))

    def test_package_licence_is_read_from_h5p_json_even_if_the_form_says_cc_by(self):
        # Owner default Q9: the typed value is not trusted. SA, NC, ND, other and missing licences are refused.
        for lic, ver in (("CC BY-SA", "4.0"), ("CC BY-NC", "4.0"), ("CC BY-ND", "4.0"), ("CC BY-NC-SA", "4.0"),
                         ("CC BY-NC-ND", "3.0"), ("PD", ""), ("C", ""), ("ODC PDDL", "")):
            data = make_zip(h5p={"license": lic, "licenseVersion": ver, "title": lic + ver})
            self.assertIn("package_licence_not_allowed", self.reasons(self.post_pkg(data, licence="CC BY")), lic)
        for missing in ("", "U", "   ", None):
            data = make_zip(h5p={"license": missing, "title": f"m{missing}"})
            self.assertIn("package_licence_missing", self.reasons(self.post_pkg(data, licence="CC BY")), repr(missing))
        no_key = base_meta()
        del no_key["license"]
        self.assertIn("package_licence_missing", self.reasons(self.post_pkg(make_zip(overrides={"h5p.json": json.dumps(no_key).encode()}))))
        self.assertEqual(H5PPackage.objects.filter(status="draft").count(), 0)
        self.assertFalse(os.listdir(self.tmp))  # nothing unpacked for a refused package

    def test_cc_by_and_cc0_in_the_package_are_accepted_with_versions(self):
        for lic, ver in (("CC BY", ""), ("CC BY", "4.0"), ("CC BY", "3.0"), ("CC0 1.0", ""), ("CC0", "1.0")):
            data = make_zip(h5p={"license": lic, "licenseVersion": ver, "title": lic + ver})
            self.assertEqual(self.post_pkg(data).status_code, 201, (lic, ver))

    def test_per_content_metadata_licence_is_checked_too(self):
        for lic in ("CC BY-SA", "CC BY-NC", "CC BY-ND"):
            content = {"content/content.json": json.dumps({"metadata": {"license": lic, "licenseVersion": "4.0"}}).encode()}
            self.assertIn("package_licence_not_allowed", self.reasons(self.post_pkg(make_zip(overrides=content))), lic)
        undisclosed = {"content/content.json": json.dumps({"metadata": {"license": "U"}}).encode()}
        self.assertEqual(self.post_pkg(make_zip(overrides=undisclosed)).status_code, 201)

    def test_every_dependency_field_is_checked_against_the_allowlist(self):
        evil = [{"machineName": "H5P.Evil", "majorVersion": 1, "minorVersion": 0}]
        for field in ("editorDependencies", "dynamicDependencies"):
            resp = self.post_pkg(make_zip(h5p={field: evil, "title": field}))
            self.assertIn("library_not_allowed:H5P.Evil 1.0", self.reasons(resp), field)
        bad_shape = self.post_pkg(make_zip(h5p={"editorDependencies": "nope", "title": "shape"}))
        self.assertIn("dependency_invalid", self.reasons(bad_shape))
        lib = {"H5P.MultiChoice-1.16/library.json": json.dumps({"license": "MIT", "preloadedDependencies": evil}).encode()}
        self.assertIn("library_not_allowed:H5P.Evil 1.0", self.reasons(self.post_pkg(make_zip(overrides=lib))))
        ok = [{"machineName": "H5P.MultiChoice", "majorVersion": 1, "minorVersion": 16}]
        fine = self.post_pkg(make_zip(h5p={"editorDependencies": ok, "dynamicDependencies": ok, "title": "fine"}))
        self.assertEqual(fine.status_code, 201, fine.content)

    def test_attribution_is_carried_from_the_package(self):
        resp = self.post_pkg()
        body = resp.json()
        self.assertEqual(body["attribution"], {"title": "Quiz", "author": "Ada Author", "source": "https://example.com/original",
                                               "licence": "CC BY 4.0", "licence_url": ""})
        row = H5PPackage.objects.get(pk=body["id"])
        self.assertEqual((row.author, row.attribution_source, row.package_licence), ("Ada Author", "https://example.com/original", "CC BY 4.0"))

    def test_attribution_stays_empty_when_the_package_has_none_and_unsafe_urls_are_dropped(self):
        meta = base_meta()
        for key in ("authors", "source"):
            del meta[key]
        meta["licenseUrl"] = "javascript:alert(1)"
        resp = self.post_pkg(make_zip(overrides={"h5p.json": json.dumps(meta).encode()}))
        self.assertEqual(resp.status_code, 201)
        att = resp.json()["attribution"]
        self.assertEqual((att["author"], att["source"], att["licence_url"]), ("", "", ""))
        meta["licenseUrl"] = "https://creativecommons.org/licenses/by/4.0/"
        meta["title"] = "again"
        again = self.post_pkg(make_zip(overrides={"h5p.json": json.dumps(meta).encode()}))
        self.assertEqual(again.json()["attribution"]["licence_url"], "https://creativecommons.org/licenses/by/4.0/")

    def test_licence_refusals_have_english_and_arabic_text(self):
        resp = self.post_pkg(make_zip(h5p={"license": "CC BY-NC"}))
        texts = {t["code"]: t for t in resp.json()["reject_reasons_text"]}
        self.assertEqual(texts["package_licence_not_allowed"]["en"], "The package licence is not CC BY or CC0.")
        self.assertEqual(texts["package_licence_not_allowed"]["ar"], "ترخيص الحزمة ليس CC BY أو CC0.")
        for code in h5p_package.REASON_TEXT:
            self.assertNotEqual(h5p_package.reason_text(code)["ar"], code)
        for code in h5p_package.ERROR_TEXT:
            self.assertNotEqual(h5p_package.error_text(code)["ar"], code)

    def test_unpack_cap_stops_a_package_that_lies_about_its_size(self):
        # inspect() is skipped here, so only the byte count while writing can stop the package.
        info = {"sha256": "a" * 64, "title": "Big", "main_library": "H5P.MultiChoice", "library_list": LIBS,
                "package_licence": "CC BY 4.0", "author": "", "attribution_source": "", "licence_url": ""}
        data = make_zip(extra={"big.json": b"0" * (5 * 1024 * 1024)})
        with mock.patch("services.h5p_package.inspect", return_value=([], info)):
            resp = self.post_pkg(data)
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertEqual(resp.json()["reject_reasons"], ["unpack_failed"])
        row = H5PPackage.objects.get()
        self.assertEqual(row.status, "rejected")
        self.assertFalse(h5p_package.package_dir(row.pk).exists())  # the half-written folder is removed
        with self.assertRaises(ValueError):
            h5p_package.unpack(upload(data), 999)

    def test_only_cc_by_or_cc0_is_accepted(self):
        for ok in ("CC BY", "CC BY 4.0", "cc-by-3.0", "CC0", "CC0 1.0"):
            self.assertEqual(self.post_pkg(make_zip(h5p={"title": ok}), licence=ok).status_code, 201, ok)
        for bad in ("MIT", "CC BY-SA 4.0", "CC BY-NC", "CC BY-ND 4.0", "All rights reserved"):
            self.assertIn("licence_not_allowed", self.reasons(self.post_pkg(make_zip(h5p={"title": bad}), licence=bad)), bad)

    def test_licence_and_source_required(self):
        self.assertIn("licence_required", self.reasons(self.post_pkg(licence="")))
        self.assertIn("source_required", self.reasons(self.post_pkg(source="")))

    def test_rejected_row_is_kept_with_reasons_and_can_be_uploaded_again(self):
        resp = self.post_pkg(licence="")
        self.assertEqual(resp.status_code, 400)
        row = H5PPackage.objects.get()
        self.assertEqual(row.status, "rejected")
        self.assertEqual(resp.json()["reject_reasons_text"][0]["ar"], "الترخيص مطلوب.")
        again = self.post_pkg()
        self.assertEqual(again.status_code, 201)
        self.assertEqual(H5PPackage.objects.count(), 1)
        self.assertEqual(self.post_pkg().status_code, 409)  # a draft cannot be uploaded twice

    def test_non_admin_cannot_upload_and_missing_file_is_400(self):
        self.assertEqual(self.post_pkg(client=self.learner_api).status_code, 403)
        self.assertEqual(self.api.post(self.list_url, {}, format="multipart").status_code, 400)


class ApproveTests(H5PBase):
    def test_approve_needs_a_person_writes_audit_and_reject_revokes(self):
        pkg = self.approved()
        self.assertEqual((pkg.status, pkg.reviewed_by_id), ("approved", self.admin.pk))
        self.assertIsNotNone(pkg.approved_at)
        self.assertTrue(AdminAuditLog.objects.filter(model_name="H5PPackage", object_id=str(pkg.pk), action="update").exists())
        self.assertEqual(self.api.post(f"/api/v1/admin/h5p/{pkg.pk}/approve/").status_code, 409)
        self.assertEqual(self.api.post(f"/api/v1/admin/h5p/{pkg.pk}/reject/").status_code, 200)
        pkg.refresh_from_db()
        self.assertEqual((pkg.status, pkg.approved_at), ("rejected", None))

    def test_non_admin_and_anonymous_cannot_approve(self):
        resp = self.post_pkg()
        url = f"/api/v1/admin/h5p/{resp.json()['id']}/approve/"
        self.assertEqual(self.learner_api.post(url).status_code, 403)
        self.assertIn(APIClient().post(url).status_code, (401, 403))
        self.assertEqual(H5PPackage.objects.get().status, "draft")

    def test_staff_with_course_permission_only(self):
        staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        client = APIClient()
        client.force_authenticate(staff)
        self.assertEqual(self.post_pkg(client=client).status_code, 403)
        self.assertEqual(client.get(self.list_url).status_code, 403)

    def test_staff_with_change_course_permission_can_upload_approve_and_reject(self):
        staff = User.objects.create_user(email="s2@t.com", password=PW, is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="change_course", content_type__app_label="courses"))
        client = APIClient()
        client.force_authenticate(User.objects.get(pk=staff.pk))  # fresh object: no cached permissions
        resp = self.post_pkg(client=client)
        self.assertEqual(resp.status_code, 201, resp.content)
        pid = resp.json()["id"]
        self.assertEqual(client.get(self.list_url).status_code, 200)
        self.assertEqual(client.post(f"/api/v1/admin/h5p/{pid}/approve/").status_code, 200)
        self.assertEqual(H5PPackage.objects.get(pk=pid).reviewed_by_id, staff.pk)
        self.assertEqual(client.post(f"/api/v1/admin/h5p/{pid}/reject/").status_code, 200)

    def test_errors_carry_english_and_arabic_text(self):
        ok = self.post_pkg()
        dup = self.post_pkg()
        self.assertEqual(dup.status_code, 409)
        self.assertEqual(dup.json()["message"]["ar"], "تم رفع هذه الحزمة من قبل.")
        self.assertEqual(dup.json()["message"]["en"], "This package was already uploaded.")
        nofile = self.api.post(self.list_url, {}, format="multipart")
        self.assertEqual((nofile.status_code, nofile.json()["message"]["code"]), (400, "file_required"))
        url = f"/api/v1/admin/h5p/{ok.json()['id']}/approve/"
        self.api.post(url)
        again = self.api.post(url)
        self.assertEqual((again.status_code, again.json()["message"]["ar"]), (409, "يمكن اعتماد المسودة فقط."))
        shutil.rmtree(h5p_package.package_dir(ok.json()["id"]))
        other = self.post_pkg(make_zip(h5p={"title": "Second"}))
        shutil.rmtree(h5p_package.package_dir(other.json()["id"]))
        gone = self.api.post(f"/api/v1/admin/h5p/{other.json()['id']}/approve/")
        self.assertEqual((gone.status_code, gone.json()["message"]["code"]), (409, "files_missing"))

    def test_upload_failure_leaves_no_files_behind(self):
        with mock.patch("api.courses.views_h5p.record", side_effect=RuntimeError("audit down")):
            client = APIClient(raise_request_exception=False)
            client.force_authenticate(self.admin)
            resp = self.post_pkg(client=client)
        self.assertEqual(resp.status_code, 500)
        self.assertFalse(H5PPackage.objects.exists())
        self.assertEqual(os.listdir(self.tmp), [])

    def test_deleting_a_package_or_its_course_removes_the_files(self):
        pkg = self.approved()
        folder = h5p_package.package_dir(pkg.pk)
        self.assertTrue(folder.is_dir())
        with self.captureOnCommitCallbacks(execute=True):
            pkg.delete()
        self.assertFalse(folder.exists())
        second = self.approved(make_zip(h5p={"title": "Second"}))
        folder2 = h5p_package.package_dir(second.pk)
        with self.captureOnCommitCallbacks(execute=True):
            H5PPackage.objects.filter(pk=second.pk).delete()
        self.assertFalse(folder2.exists())

    def test_reject_removes_the_files(self):
        pkg = self.approved()
        with self.captureOnCommitCallbacks(execute=True):
            self.api.post(f"/api/v1/admin/h5p/{pkg.pk}/reject/")
        self.assertFalse(h5p_package.package_dir(pkg.pk).exists())


class ServeTests(H5PBase):
    def fetch(self, url, client=None):
        resp = (client or Client()).get(url)
        if resp.streaming:
            # The test client wraps a streamed body so that reading it to the end closes the file and
            # fires request_finished with close_old_connections disconnected. Calling resp.close()
            # ourselves would fire it with that handler connected and close the Postgres test connection.
            resp.body = b"".join(resp.streaming_content)
        return resp

    def test_approved_package_is_served_with_headers_and_relative_assets_work(self):
        pkg = self.approved()
        resp = self.mint(pkg)
        self.assertEqual(resp.status_code, 200, resp.content)
        base = resp.json()["url"]
        self.assertTrue(base.startswith(f"/h5p-content/{pkg.sha256}/"))
        for rel, ctype in (("content/content.json", "application/json"), ("H5P.MultiChoice-1.16/lib.js", "javascript"),
                           ("images/a.png", "image/png")):
            got = self.fetch(base + rel)
            self.assertEqual(got.status_code, 200, rel)
            self.assertIn(ctype, got["Content-Type"])
            self.assertEqual(got["Content-Security-Policy"], h5p_package.CSP)
            self.assertEqual(got["X-Content-Type-Options"], "nosniff")
            self.assertEqual(got["X-Frame-Options"], "SAMEORIGIN")
            self.assertEqual(got["Access-Control-Allow-Origin"], "*")  # P27-08b: the sealed frame has an opaque origin
            self.assertNotIn("Content-Disposition", got)
        vtt = self.fetch(base + "captions/en.vtt")
        self.assertEqual(vtt["Content-Disposition"], "attachment")

    def test_draft_and_rejected_never_served(self):
        pkg = self.approved()
        token, _ = h5p_package.make_token(pkg)
        url = f"/h5p-content/{pkg.sha256}/{token}/content/content.json"
        self.assertEqual(self.fetch(url).status_code, 200)
        for status in ("draft", "rejected"):
            H5PPackage.objects.filter(pk=pkg.pk).update(status=status)
            self.assertEqual(self.fetch(url).status_code, 404, status)

    def test_revoked_after_minting_is_404(self):
        pkg = self.approved()
        base = self.mint(pkg).json()["url"]
        self.assertEqual(self.fetch(base + "content/content.json").status_code, 200)
        self.assertEqual(self.api.post(f"/api/v1/admin/h5p/{pkg.pk}/reject/").status_code, 200)
        self.assertEqual(self.fetch(base + "content/content.json").status_code, 404)

    def test_wrong_and_expired_tokens_are_404(self):
        pkg = self.approved()
        token, _ = h5p_package.make_token(pkg)
        pid, expires, sig = token.split("-")
        rel = "content/content.json"
        for bad in (f"{pid}-{expires}-{'0' * 64}", f"{pid}-{int(expires) + 1}-{sig}", f"{pid}-{expires}", "junk", f"x-{expires}-{sig}"):
            self.assertEqual(self.fetch(f"/h5p-content/{pkg.sha256}/{bad}/{rel}").status_code, 404, bad)
        self.assertEqual(self.fetch(f"/h5p-content/{'f' * 64}/{token}/{rel}").status_code, 404)
        with mock.patch("services.h5p_package.time") as clock:
            clock.time.return_value = int(expires) + 1
            self.assertEqual(self.fetch(f"/h5p-content/{pkg.sha256}/{token}/{rel}").status_code, 404)
        self.assertEqual(self.fetch(f"/h5p-content/{pkg.sha256}/{token}/{rel}").status_code, 200)

    def test_token_for_package_a_does_not_open_package_b(self):
        a = self.approved()
        b = self.approved(make_zip(h5p={"title": "Other"}))
        token_a, _ = h5p_package.make_token(a)
        self.assertEqual(self.fetch(f"/h5p-content/{b.sha256}/{token_a}/content/content.json").status_code, 404)
        self.assertEqual(self.fetch(f"/h5p-content/{a.sha256}/{token_a}/content/content.json").status_code, 200)

    def test_paths_that_leave_the_package_folder_are_404(self):
        pkg = self.approved()
        other = H5PPackage.objects.get(pk=pkg.pk)
        secret = os.path.join(self.tmp, "secret.json")
        with open(secret, "w") as f:
            f.write("{}")
        base = self.mint(other).json()["url"]
        for rel in ("../secret.json", "../../secret.json", "%2e%2e/secret.json", "content/../../secret.json", "missing.js", "content"):
            self.assertEqual(self.fetch(base + rel).status_code, 404, rel)
        self.assertIsNone(h5p_package.resolve_file(pkg.pk, "../secret.json"))

    def test_post_is_not_allowed(self):
        pkg = self.approved()
        base = self.mint(pkg).json()["url"]
        self.assertEqual(Client().post(base + "content/content.json").status_code, 405)

    def test_flag_off_is_404_everywhere_but_auth_comes_first(self):
        pkg = self.approved()
        base = self.mint(pkg).json()["url"]
        with override_settings(H5P_EMBED_ENABLED=False):
            self.assertEqual(self.fetch(base + "content/content.json").status_code, 404)
            self.assertEqual(self.api.get(self.list_url).status_code, 404)
            self.assertEqual(self.api.post(f"/api/v1/admin/h5p/{pkg.pk}/approve/").status_code, 404)
            self.assertEqual(self.mint(pkg).status_code, 404)
            # Anonymous callers get the auth answer, never the flag answer.
            self.assertIn(APIClient().get(self.list_url).status_code, (401, 403))
            self.assertIn(APIClient().get(f"/api/v1/courses/{self.course.slug}/h5p/{pkg.pk}/url/").status_code, (401, 403))
        for value in ("true", 1, None):
            with override_settings(H5P_EMBED_ENABLED=value):
                self.assertEqual(self.fetch(base + "content/content.json").status_code, 404, repr(value))


class MintTests(H5PBase):
    def test_no_entitlement_gives_402_and_no_url(self):
        pkg = self.approved()
        with mock.patch("api.courses.access_gate.feature_on", return_value=False):
            resp = self.learner_api.get(f"/api/v1/courses/{self.course.slug}/h5p/{pkg.pk}/url/")
        self.assertEqual(resp.status_code, 402)
        self.assertIsNone(resp.json()["url"])
        self.assertEqual(resp.json()["message"]["ar"], "هذا المحتوى غير مشمول في خطتك.")

    def test_mint_reply_carries_attribution(self):
        pkg = self.approved()
        body = self.mint(pkg).json()
        self.assertEqual(body["attribution"], {"title": "Quiz", "author": "Ada Author", "source": "https://example.com/original",
                                               "licence": "CC BY 4.0", "licence_url": ""})

    def test_entitlement_lookup_uses_the_cards_h5p_key(self):
        pkg = self.approved()
        with mock.patch("api.courses.access_gate.feature_on", return_value=True) as has:
            self.learner_api.get(f"/api/v1/courses/{self.course.slug}/h5p/{pkg.pk}/url/")
        self.assertEqual(has.call_args.args[1], "cards.h5p")

    def test_not_enrolled_is_403_and_staff_may_preview(self):
        pkg = self.approved()
        stranger = User.objects.create_user(email="x@t.com", password=PW)
        client = APIClient()
        client.force_authenticate(stranger)
        denied = self.mint(pkg, client=client)
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(denied.json()["message"]["ar"], "أنت غير مسجل في هذه الدورة.")
        self.assertEqual(self.mint(pkg, client=self.api).status_code, 200)
        self.assertEqual(APIClient().get(f"/api/v1/courses/{self.course.slug}/h5p/{pkg.pk}/url/").status_code, 401)

    def test_other_course_package_and_unapproved_package_refused(self):
        pkg = self.approved()
        other = Course.objects.create(
            title="Other", slug="other", description="d", category=self.course.category, difficulty="beginner",
            duration_hours=1, instructor=self.teacher, status="published",
        )
        CourseEnrollment.objects.create(user=self.learner, course=other)
        self.assertEqual(self.mint(pkg, course=other).status_code, 404)
        draft = self.post_pkg(make_zip(h5p={"title": "Draft"}))
        self.assertEqual(self.learner_api.get(f"/api/v1/courses/{self.course.slug}/h5p/{draft.json()['id']}/url/").status_code, 404)


class LearnerDataTests(H5PBase):
    def test_xapi_event_is_registered_cascades_and_defaults_to_self_reported(self):
        pkg = self.approved()
        ev = H5PXapiEvent.objects.create(user=self.learner, package=pkg, verb_id="answered", score_scaled=None)
        self.assertTrue(ev.self_reported)
        self.assertIsNone(ev.score_scaled)  # no score is null, never a made-up number
        self.assertIn(ev, learner_data_registry.collect_learner_rows(self.learner)["courses.H5PXapiEvent"])
        self.learner.delete()
        self.assertFalse(H5PXapiEvent.objects.exists())

    def test_package_delete_removes_events(self):
        pkg = self.approved()
        H5PXapiEvent.objects.create(user=self.learner, package=pkg, verb_id="completed", score_scaled=1.0)
        pkg.delete()
        self.assertFalse(H5PXapiEvent.objects.exists())
