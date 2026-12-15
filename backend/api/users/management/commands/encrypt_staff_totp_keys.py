"""Seal legacy plain staff TOTP keys (P18-S2-T06, ADR-P18-007).

Rows made before sealing keep the real key in the django-otp device column and
have an empty sealed field. Verify does NOT read the plain column, so such a
user cannot pass MFA until this command seals the key. It moves the key into
StaffMFAState (sealed with services.secret_box) and puts random filler in the
device column.

Dry run by default. --apply writes. Safe to run again. Output is counts only,
never key values. Per row, inside one transaction: lock the state and device,
check again that the row still needs sealing, seal, decrypt to prove the round
trip, only then write the filler.
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.users import staff_mfa
from api.users.models import StaffMFAState
from services import secret_box


def key_configured():
    try:
        secret_box.encrypt("probe")
    except secret_box.SecretBoxUnavailable:
        return False
    return True


class Command(BaseCommand):
    help = "Encrypt plain staff TOTP keys. Dry run unless --apply is given."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true",
                            help="Write the changes. Without it nothing is written.")

    def _seal_row(self, device_id, apply):
        """Return one of: to_encrypt, sealed, already_sealed, empty_key, gone, failed."""
        model = staff_mfa._device_model()
        with transaction.atomic():
            device = (model.objects.select_for_update().filter(pk=device_id).first())
            if device is None:
                return "gone"
            state, _ = StaffMFAState.objects.get_or_create(user_id=device.user_id)
            state = StaffMFAState.objects.select_for_update().get(pk=state.pk)
            field = "encrypted_totp_key" if device.confirmed else "encrypted_pending_key"
            if getattr(state, field):
                return "already_sealed"
            if not device.key:
                return "empty_key"
            if not apply:
                return "to_encrypt"
            plain = device.key
            sealed = secret_box.encrypt(plain)
            if secret_box.decrypt(sealed) != plain:
                return "failed"
            setattr(state, field, sealed)
            state.save(update_fields=[field])
            device.key = staff_mfa.default_key()
            device.save(update_fields=["key"])
            staff_mfa._audit(device.user, "mfa_key_seal", confirmed=device.confirmed)
            return "sealed"

    def handle(self, *args, **opts):
        apply = opts["apply"]
        configured = key_configured()
        if apply and not configured:
            raise CommandError("Secret box key is not configured. Nothing written.")
        model = staff_mfa._device_model()
        ids, seen, extra = [], set(), 0
        rows = model.objects.filter(name=staff_mfa.DEVICE_NAME).order_by(
            "user_id", "-confirmed", "pk").values_list("pk", "user_id", "confirmed")
        for pk, user_id, confirmed in rows:
            if (user_id, confirmed) in seen:
                extra += 1  # a 2nd device of the same kind for one user
                continue
            seen.add((user_id, confirmed))
            ids.append(pk)
        counts = {"to_encrypt": 0, "sealed": 0, "already_sealed": 0,
                  "empty_key": 0, "gone": 0, "failed": 0}
        for pk in ids:
            counts[self._seal_row(pk, apply)] += 1
        mode = "APPLIED" if apply else "DRY RUN (nothing written, use --apply)"
        self.stdout.write(
            f"{mode}: key_configured={'yes' if configured else 'no'} "
            f"devices={len(ids) + extra} to_encrypt={counts['to_encrypt']} "
            f"sealed={counts['sealed']} already_sealed={counts['already_sealed']} "
            f"empty_key={counts['empty_key']} skipped_extra_device={extra} "
            f"failed={counts['failed']}")
        if counts["failed"]:
            raise CommandError(
                f"{counts['failed']} row(s) failed the round-trip check and were not changed.")
