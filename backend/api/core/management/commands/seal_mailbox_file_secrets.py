"""P06-S2-T10: move mailbox credential files into the encrypted column. Dry run by default.

For each GmailAccount with no stored secret and a credentials_file that exists
inside the backend folder, the file text is encrypted with services.secret_box
(GmailAccount.set_secret) and saved. Nothing is deleted: the file stays, so the
change is reversible (clear secret_ciphertext and the old file path is used again).

  manage.py seal_mailbox_file_secrets            # dry run, writes nothing
  manage.py seal_mailbox_file_secrets --apply    # encrypt and save, one audit row each

Output has ids and states only. File text, paths outside the backend folder and
secret values are never printed.
"""
import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.core import audit
from api.core.models import GmailAccount
from services import secret_box


def read_credentials_file(name):
    """Return (text, None) or (None, reason). Only a plain file inside BASE_DIR is read."""
    base = settings.BASE_DIR.resolve()
    path = (base / (name or "")).resolve()
    if not name or base not in path.parents:
        return None, "path_outside_backend"
    if not path.is_file():
        return None, "file_missing"
    if path.stat().st_size > GmailAccount.MAX_SECRET_LEN * 2:
        return None, "file_too_large"
    try:
        return path.read_text(encoding="utf-8"), None
    except (OSError, UnicodeError):
        return None, "file_unreadable"


REQUIRED_KEYS = {
    "gmail_oauth": ("client_id", "client_secret", "refresh_token"),  # what the adapter's token loader needs
    "gmail_service_account": ("client_email", "private_key"),
}


def check_shape(provider, text):
    """None when the file has the JSON shape the provider's adapter reads, else a reason.

    A Google client-secrets file (no refresh token) is skipped: sealing it would
    switch the mailbox from the working file-token path to a secret that cannot send.
    """
    keys = REQUIRED_KEYS.get(provider)
    if keys is None:
        return "provider_has_no_file_form"
    try:
        data = json.loads(text)
    except ValueError:
        return "file_not_json"
    if not isinstance(data, dict) or any(not data.get(k) for k in keys):
        return "file_shape_not_usable"
    return None


class Command(BaseCommand):
    help = "Encrypt mailbox credential files into GmailAccount.secret_ciphertext (dry run unless --apply)."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Write the encrypted values. Default is a dry run.")

    def handle(self, *args, **opts):
        apply = opts["apply"]
        try:
            secret_box.encrypt("probe")
            key_ok = True
        except secret_box.SecretBoxUnavailable as exc:
            key_ok = False
            if apply:
                raise CommandError(f"Master key problem: {exc}. Nothing was changed.")
        self.stdout.write(f"key_configured: {'yes' if key_ok else 'no'}")
        counts = {}
        for box in GmailAccount.objects.filter(secret_ciphertext="").order_by("pk"):
            text, problem = read_credentials_file(box.credentials_file)
            if problem is None and (not text.strip() or len(text) > GmailAccount.MAX_SECRET_LEN):
                problem = "file_empty_or_too_long"
            if problem is None:
                problem = check_shape(box.provider, text)
            if problem is None and not key_ok:
                problem = "no_master_key"  # dry run only: never "would_seal" without a key
            if problem is None:
                box.set_secret(text)  # encrypts first; sets fields on this in-memory copy only
                if box.get_secret() != text:  # round trip must give back the exact file text
                    problem = "verify_failed"
            if problem is None and apply:
                with transaction.atomic():
                    locked = GmailAccount.objects.select_for_update().get(pk=box.pk)
                    if locked.has_secret:  # set by someone else since the read: keep theirs
                        problem = "already_set"
                    else:
                        locked.secret_ciphertext, locked.secret_fingerprint = box.secret_ciphertext, box.secret_fingerprint
                        locked.save(update_fields=["secret_ciphertext", "secret_fingerprint", "updated_at"])
                        audit.record(
                            None, "update", "GmailAccount", object_id=locked.pk,
                            object_repr=f"mailbox {locked.pk} ({locked.provider})",
                            changes={"op": "credential_set", "source": "seal_mailbox_file_secrets",
                                     # keyed hash only: the "...tail" part of the fingerprint is file text
                                     "fingerprint": "#" + locked.secret_fingerprint.rsplit("#", 1)[-1]},
                            reason="seal credential file into the encrypted column")
            state = problem or ("sealed" if apply else "would_seal")
            counts[state] = counts.get(state, 0) + 1
            self.stdout.write(f"mailbox {box.pk}: {state}")
        mode = "APPLIED" if apply else "DRY RUN (nothing written)"
        self.stdout.write(f"{mode}: " + (", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "no mailboxes to check"))
