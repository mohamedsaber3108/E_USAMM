"""Seal legacy plain staff TOTP keys (P18-S2-T06).

Rows made before sealing keep the real key in the django-otp device column and
have an empty sealed field. This moves the key into StaffMFAState (sealed with
services.secret_box) and puts random filler in the device column.

Dry run by default. --apply writes. Safe to run again: rows whose sealed field
is already set are skipped. Output is counts only, never key values.
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.users import staff_mfa
from api.users.models import StaffMFAState
from services import secret_box


class Command(BaseCommand):
    help = "Encrypt plain staff TOTP keys. Dry run unless --apply is given."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true",
                            help="Write the changes. Without it nothing is written.")

    def handle(self, *args, **opts):
        apply = opts["apply"]
        model = staff_mfa._device_model()
        total = done = skipped = 0
        for device in model.objects.filter(name=staff_mfa.DEVICE_NAME).iterator():
            total += 1
            field = "encrypted_totp_key" if device.confirmed else "encrypted_pending_key"
            state = StaffMFAState.objects.filter(user_id=device.user_id).first()
            if (state is not None and getattr(state, field)) or not device.key:
                skipped += 1
                continue
            done += 1
            if not apply:
                continue
            try:
                sealed = secret_box.encrypt(device.key)
            except secret_box.SecretBoxUnavailable:
                raise CommandError("Secret box key is not configured. Nothing written.") from None
            with transaction.atomic():
                state, _ = StaffMFAState.objects.get_or_create(user_id=device.user_id)
                setattr(state, field, sealed)
                state.save(update_fields=[field])
                device.key = staff_mfa.default_key()
                device.save(update_fields=["key"])
        mode = "APPLIED" if apply else "DRY RUN (nothing written, use --apply)"
        self.stdout.write(
            f"{mode}: devices={total} to_encrypt={done} already_encrypted={skipped}")
