"""Learner data registry (P27-01, plan section 11.9).

One list of (model label, user field) for tables that hold learner rows. A person who exports or deletes
an account reads `collect_learner_rows(user)`. No automatic account-export job was found on main
(legal/views.py queues export and delete requests for manual handling), so this is the single list that
manual handling and a later job both use. A table must also use on_delete=CASCADE on the user field.

New learner tables add ONE line below, in this order: P27-02 (ReviewItem, ReviewLog), P27-04a (HintUse,
ConceptMasteryShadow), P27-08a (H5PXapiEvent), P27-15 (ExperimentAssignment). A label whose app model
is not installed yet is skipped, so a line can be added in the same PR that adds the model.
BktSkillParams holds no learner id and is not listed.
"""

from django.apps import apps

LEARNER_DATA = [
    # (model label "app_label.ModelName", name of the field that points at the user)
    ("analytics.LearningEvent", "actor"),  # includes the P27 self_reported events
    ("learning.HintUse", "user"),  # P27-04a
    ("learning.ConceptMasteryShadow", "user"),  # P27-04a
    ("courses.H5PXapiEvent", "user"),  # P27-08a
    ("gamification.RoomPoint", "user"),  # E4: room points (its tracking rows are LearningEvent, listed above)
    ("analytics.ExperimentAssignment", "user"),  # P27-15
    ("learning.ReviewItem", "user"),  # J02 / P27-02
    ("learning.ReviewLog", "user"),  # J02 / P27-02
    ("notifications.InboxMessage", "user"),  # C5a: mail a learner sent to a staff mailbox
]


# Tables that can hold a person's data with no user link (mail from an unverified or unknown sender).
# Matched on the person's email address, case-insensitive. Export and erase read these rows too.
SENDER_DATA = [
    ("notifications.InboxMessage", "sender_email"),  # C5a
]


def installed_entries():
    """Yield (model, user_field) for each listed model that exists. Unknown labels are skipped."""
    for label, field in LEARNER_DATA:
        try:
            model = apps.get_model(label)
        except (LookupError, ValueError):
            continue
        yield model, field


def collect_learner_rows(user):
    """Return {model label: QuerySet} with this user's rows from every registered table."""
    if user is None or getattr(user, "pk", None) is None:
        return {}
    rows = {
        model._meta.label: model._default_manager.filter(**{field: user})
        for model, field in installed_entries()
    }
    email = (getattr(user, "email", "") or "").strip()
    if email:
        for label, field in SENDER_DATA:
            try:
                model = apps.get_model(label)
            except (LookupError, ValueError):
                continue
            rows[f"{model._meta.label}#{field}"] = model._default_manager.filter(**{f"{field}__iexact": email})
    return rows
