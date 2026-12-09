from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from services import secret_box


class Command(BaseCommand):
    help = (
        "P18-S2-T02: check the AI vault. Fails when AI_CREDENTIALS_MASTER_KEY is missing or "
        "invalid, or when a stored secret cannot be decrypted. Prints counts only, never values."
    )

    def handle(self, *args, **options):
        try:
            secret_box.encrypt("check")  # proves the master key is set and valid
        except secret_box.SecretBoxUnavailable as exc:
            raise CommandError(f"FAIL master key: {exc}") from None

        from api.admin_ai.models import AIProviderCredential

        total = active = bad = 0
        for cred in AIProviderCredential.objects.exclude(encrypted_secret=""):
            total += 1
            active += 1 if cred.is_active else 0
            try:
                secret_box.decrypt(cred.encrypted_secret)
                state = "ok"
            except secret_box.SecretBoxUnavailable:
                bad += 1
                state = "UNDECRYPTABLE"
            self.stdout.write(f"  id={cred.pk} {cred.provider} fingerprint={cred.fingerprint} {state}")
        flag = "on" if getattr(settings, "AI_VAULT_ENABLED", False) else "off"
        line = f"check_ai_vault credentials={total} active={active} undecryptable={bad} AI_VAULT_ENABLED={flag}"
        if bad:
            raise CommandError("FAIL " + line)
        self.stdout.write("PASS " + line)
