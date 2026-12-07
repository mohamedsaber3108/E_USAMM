from api.practice.models import ItemTemplate


def create_published(**kw):
    """Test fixture: a published template without a validation report.

    The publish guard (P14 T7) refuses that through save(), so the status is
    set with a queryset update. Only tests that are not about the guard use it.
    """
    kw["status"] = "draft"
    tpl = ItemTemplate.objects.create(**kw)
    ItemTemplate.objects.filter(pk=tpl.pk).update(status="published")
    tpl.status = "published"
    return tpl
