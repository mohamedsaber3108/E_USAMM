"""Learner serializers for practice v2 (ADR-P14-003).

Allow-list only. Nothing here reads ``answer_key``, ``answer_spec`` (except to
build option lists that carry no marks), ``validation_report`` or the
``mcq_param`` shuffle seed. A new model field stays hidden until it is added
to a list below on purpose.
"""

from rest_framework import serializers

from api.courses.serializers import get_lang
from services.practice_generator import SchemaError, render_stem
from services.practice_graders import build_mcq_options
from services.practice_visuals import build_chart, build_log, build_regions

from .models import ItemInstance, ItemTemplate


def _pick(context, en, ar):
    return ar if (get_lang(context) == "ar" and ar) else en


def _shown(params):
    return {k: str(v) for k, v in (params or {}).items()}


def render_text(text, params):
    """Fill ``{slots}`` in author text. A bad slot leaves the text as written."""
    if not isinstance(text, str) or not text:
        return ""
    try:
        return render_stem(text, _shown(params), "text")
    except SchemaError:
        return text


class TemplateListSerializer(serializers.ModelSerializer):
    title = serializers.SerializerMethodField()

    class Meta:
        model = ItemTemplate
        fields = ["code", "family", "title", "bloom", "estimated_seconds"]

    def get_title(self, obj):
        return _pick(self.context, obj.title, obj.title_ar)


def build_inputs(instance, arabic=False):
    """What the learner may see to answer. No marks, no key, no seed."""
    family = instance.template.family
    key = instance.answer_key or {}
    if family == "chart_read":
        return {"type": "number", "has_unit": bool(key.get("unit")), "chart": build_chart(key, instance.params)}
    if family == "diagnosis_logs":
        return {
            "type": "single_choice",
            "options": build_mcq_options(key, instance.params, instance.seed),
            "log": build_log(key, instance.params),
        }
    if family == "design_critique":
        return {"type": "hotspots", "regions": build_regions(key, arabic)}
    if family == "mcq_param":
        return {"type": "single_choice", "options": build_mcq_options(key, instance.params, instance.seed)}
    if family == "multi_select":
        labels = key.get("labels") if isinstance(key.get("labels"), dict) else {}
        return {
            "type": "multi_choice",
            "options": [
                {"id": str(o), "text": render_text(str(labels.get(str(o), o)), instance.params)}
                for o in (key.get("options") or [])
            ],
        }
    if family == "numeric_calc":
        return {"type": "number", "has_unit": bool(key.get("unit"))}
    if family == "code_trace":
        return {"type": "text_output"}  # always a text area: its size must not hint at the answer
    if family == "sql_query":
        # ``schema_text`` is author text for the learner (tables and columns). schema_sql and expected_sql stay hidden.
        text = key.get("schema_text_ar") if arabic and key.get("schema_text_ar") else key.get("schema_text")
        return {"type": "sql_query", "schema": render_text(text, instance.params)}
    if family == "expression":
        names = key.get("variables")
        return {"type": "expression", "variables": [str(n) for n in names] if isinstance(names, list) else []}
    return {"type": "unsupported"}


class InstanceSerializer(serializers.ModelSerializer):
    template = serializers.CharField(source="template.code", read_only=True)
    family = serializers.CharField(source="template.family", read_only=True)
    title = serializers.SerializerMethodField()
    stem = serializers.SerializerMethodField()
    inputs = serializers.SerializerMethodField()
    hints_total = serializers.SerializerMethodField()

    class Meta:
        model = ItemInstance
        fields = ["id", "template", "family", "title", "stem", "inputs", "attempt_no", "hints_total"]

    def get_title(self, obj):
        return _pick(self.context, obj.template.title, obj.template.title_ar)

    def get_stem(self, obj):
        return _pick(self.context, obj.stem, obj.stem_ar)

    def get_inputs(self, obj):
        return build_inputs(obj, get_lang(self.context) == "ar")

    def get_hints_total(self, obj):
        hints = obj.template.hints
        return len(hints) if isinstance(hints, list) else 0
