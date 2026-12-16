"""Stable machine codes for English messages shown to staff (AR12a).

The English text stays in "detail"/"error" so existing clients keep working.
The code is added next to it as "code". The admin frontend maps the code to
English and Arabic text (frontend/src/i18n/modules/ar12a.*.json, adminErrors.*).

shortcut: messages sent through the shared _err helper are matched by text here
instead of passing a code at every call site. When a message is reworded, update
EXACT or PATTERNS, or the code falls back to "admin_ai.invalid_request".
"""
import re

EXACT = {
    "Send a JSON object.": "common.json_object_required",
    "Not found.": "common.not_found",
    "enabled must be true or false.": "common.enabled_not_boolean",
    'scope must be "global" or a known task.': "ai.scope_invalid",
    'period must be "daily" or "monthly".': "ai.period_invalid",
    "max_usd must be a number of 0 or more, or null.": "ai.max_usd_invalid",
    "alert_pct must be a whole number from 0 to 100.": "ai.alert_pct_invalid",
    "A limit with the same level, target, feature group, metric and period exists. Change it instead.": "ai.limit_exists",
    "Another limit has the same level, target, feature group, metric and period.": "ai.limit_duplicate",
    "override_type must be raise, lower, block or unlimited.": "ai.override_type_invalid",
    "amount is required for raise and lower.": "ai.override_amount_required",
    "A group with this key exists.": "ai.group_exists",
    "The key of a group cannot change: limits point to it.": "ai.group_key_locked",
    "Limits still use this group. Change or remove them first.": "ai.group_in_use",
    "paused must be true or false.": "ai.paused_not_boolean",
    "show_egp must be true or false.": "ai.show_egp_not_boolean",
    "Recent MFA check required.": "common.mfa_recent_required",
    "The credential vault is not available.": "ai.vault_unavailable",
    "provider is not known.": "ai.provider_unknown",
    "A credential with this provider and label exists.": "ai.credential_exists",
    "Could not save the credential.": "ai.credential_save_failed",
    "Only an active credential can be primary.": "ai.credential_not_active",
    "Credential is already primary.": "ai.credential_already_primary",
    "Another credential became primary first. Try again.": "ai.credential_primary_race",
    "Credential is already inactive.": "ai.credential_already_inactive",
    "task is not known.": "ai.task_unknown",
    "status must be pending, decided or all.": "ops.status_filter_invalid",
    "approve must be true or false.": "ops.approve_not_boolean",
    "year and month must be numbers.": "ops.year_month_not_numbers",
    "month must be 1-12 and year 2000-2100.": "ops.year_month_range",
    "kind must be backup or restore_test.": "ops.backup_kind_invalid",
    "happened_at must be an ISO date and time.": "ops.happened_at_invalid",
    "happened_at cannot be in the future.": "ops.happened_at_future",
    "ok must be true or false.": "ops.ok_not_boolean",
    "note must be text of 200 characters or fewer.": "ops.note_too_long",
    "key is not a known module.": "ops.module_unknown",
    "Send exactly one of enabled or kill_switch.": "ops.module_one_switch",
    "kill_switch must be true or false.": "ops.kill_switch_not_boolean",
    "reason is required, 200 characters or fewer.": "ops.reason_required",
    "Message is required": "admin_ai.message_required",
    "tag must be a tag id": "admin_ai.tag_invalid",
    "User not found": "admin_ai.user_not_found",
    "Cannot modify your own account": "admin_ai.self_modify",
    "title and body are required": "notifications.title_body_required",
}

PATTERNS = [
    (r"reason is required, \d+ characters or fewer\.", "ai.reason_required"),
    (r"label is required, \d+ characters or fewer\.", "ai.label_required"),
    (r"region must be text, \d+ characters or fewer\.", "ai.region_invalid"),
    (r"model_id is required, \d+ characters or fewer\.", "ai.model_id_required"),
    (r"fallback must be a list of up to \d+ model ids\.", "ai.fallback_invalid"),
    (r"user_ids must be a list of 1 to \d+ user ids\.", "ai.user_ids_invalid"),
    (r"user [^:]+: .*", "ai.user_override_failed"),
    (r"rotation_due_at must be an ISO date-time\..*", "ai.rotation_due_invalid"),
    (r"note must be text of \d+ characters or fewer\.", "ops.note_too_long"),
    (r"Unknown analytics type: .*", "admin_ai.analytics_type_unknown"),
    (r"\w+ must be true or false", "admin_ai.field_not_boolean"),
]

_COMPILED = [(re.compile(p + r"\Z"), c) for p, c in PATTERNS]
FALLBACK = "admin_ai.invalid_request"


def code_for(detail, default=None):
    """Return the stable code for an English message, or default."""
    if not isinstance(detail, str):
        return default
    if detail in EXACT:
        return EXACT[detail]
    for rx, code in _COMPILED:
        if rx.match(detail):
            return code
    return default


def with_code(payload, key="detail", default=None):
    """Add "code" to a response dict when the message at payload[key] has one."""
    if isinstance(payload, dict) and "code" not in payload:
        code = code_for(payload.get(key), default)
        if code:
            payload["code"] = code
    return payload
