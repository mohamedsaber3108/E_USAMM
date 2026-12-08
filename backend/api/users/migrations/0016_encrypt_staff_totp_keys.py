"""Move existing staff TOTP keys out of otp_totp's plain key column (ADR-P18-007).

Forward: seal each staff-totp device key with services.secret_box into
StaffMFAState (active key or pending key) and overwrite the column with random
filler. Reverse: decrypt and put the keys back. Needs AI_CREDENTIALS_MASTER_KEY
when any staff device exists; with no device the migration needs nothing.
"""
from django.db import migrations

DEVICE_NAME = "staff-totp"


def _device_model(apps):
    try:
        return apps.get_model("otp_totp", "TOTPDevice")
    except LookupError:
        return None


def seal_keys(apps, schema_editor):
    Device = _device_model(apps)
    if Device is None:
        return
    State = apps.get_model("users", "StaffMFAState")
    devices = list(Device.objects.filter(name=DEVICE_NAME))
    if not devices:
        return
    from django_otp.util import random_hex

    from services import secret_box
    try:
        secret_box.encrypt("probe")
    except secret_box.SecretBoxUnavailable as exc:
        raise RuntimeError(
            "Staff TOTP devices exist but %s is not usable; set it, then migrate. (%s)"
            % (secret_box.ENV_NAME, exc))
    for device in devices:
        state, _ = State.objects.get_or_create(user_id=device.user_id)
        field = "encrypted_totp_key" if device.confirmed else "encrypted_pending_key"
        if getattr(state, field):
            continue  # already sealed (re-run)
        setattr(state, field, secret_box.encrypt(device.key))
        state.save(update_fields=[field])
        device.key = random_hex(20)
        device.save(update_fields=["key"])


def unseal_keys(apps, schema_editor):
    Device = _device_model(apps)
    if Device is None:
        return
    State = apps.get_model("users", "StaffMFAState")
    sealed = State.objects.exclude(encrypted_totp_key="") | State.objects.exclude(encrypted_pending_key="")
    if not sealed.exists():
        return
    from services import secret_box
    for state in sealed:
        for field, confirmed in (("encrypted_totp_key", True), ("encrypted_pending_key", False)):
            token = getattr(state, field)
            if not token:
                continue
            device = Device.objects.filter(
                user_id=state.user_id, name=DEVICE_NAME, confirmed=confirmed).first()
            if device is not None:
                device.key = secret_box.decrypt(token)
                device.save(update_fields=["key"])
            setattr(state, field, "")
        state.save(update_fields=["encrypted_totp_key", "encrypted_pending_key"])


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0015_staff_stepup_pending_key"),
        ("otp_totp", "0003_add_timestamps"),
    ]

    operations = [migrations.RunPython(seal_keys, unseal_keys)]
