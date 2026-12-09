import os

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.core import audit
from services import secret_box


class Command(BaseCommand):
    help = (
        "P18-S2-T03: re-encrypt vault secrets under the current first master key. "
        "Dry run by default; --confirm writes. The old key(s) come from the env var named by "
        "--old-key-env. One transaction per row, one audit row per change. Never prints values."
    )

    def add_arguments(self, parser):
        parser.add_argument("--old-key-env", required=True, help="NAME of the env var holding the old key(s)")
        parser.add_argument("--confirm", action="store_true", help="write changes (default is a dry run)")

    def handle(self, *args, **options):
        name = options["old_key_env"]
        raw = os.environ.get(name, "")
        keys = [k.strip() for k in raw.split(",") if k.strip()]
        if not keys:
            raise CommandError(f"FAIL old key env {name} is not set")
        try:
            old_box = MultiFernet([Fernet(k.encode()) for k in keys])
            secret_box.encrypt("check")  # proves the new key is set and valid
        except (ValueError, TypeError):
            raise CommandError(f"FAIL old key env {name} holds an invalid key") from None
        except secret_box.SecretBoxUnavailable as exc:
            raise CommandError(f"FAIL new key: {exc}") from None

        from api.admin_ai.models import AIProviderCredential

        confirm = options["confirm"]
        changed = already = failed = 0
        for pk in list(
            AIProviderCredential.objects.exclude(encrypted_secret="").values_list("pk", flat=True)
        ):
            try:
                with transaction.atomic():
                    cred = AIProviderCredential.objects.select_for_update().get(pk=pk)
                    try:
                        secret_box.decrypt(cred.encrypted_secret)
                        already += 1  # the current keys already open it
                        continue
                    except secret_box.SecretBoxUnavailable:
                        pass
                    try:
                        plain = old_box.decrypt(cred.encrypted_secret.encode("ascii")).decode("utf-8")
                    except (InvalidToken, UnicodeError):
                        failed += 1
                        continue
                    if not confirm:
                        changed += 1
                        continue
                    cred.encrypted_secret = secret_box.encrypt(plain)
                    cred.fingerprint = secret_box.fingerprint(plain)
                    cred.save(update_fields=["encrypted_secret", "fingerprint"])
                    audit.record(
                        None,
                        "update",
                        "AIProviderCredential",
                        object_id=cred.pk,
                        object_repr=f"{cred.provider}/{cred.label}"[:200],
                        changes={"op": "reencrypt", "version": cred.version, "fingerprint": cred.fingerprint},
                        reason="reencrypt_ai_vault",
                    )
                    changed += 1
            except Exception as exc:  # the row rolled back; keep going, never print values
                failed += 1
                self.stderr.write(f"row {pk} failed: {type(exc).__name__}")
        mode = "APPLIED" if confirm else "DRY-RUN"
        line = f"reencrypt_ai_vault {mode} to_change={changed} already_current={already} failed={failed}"
        if failed:
            raise CommandError("FAIL " + line)
        self.stdout.write("OK " + line)
