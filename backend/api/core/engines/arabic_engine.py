"""
Arabic Engine — Unified Bilingual Content Orchestrator

This is the single authoritative entry point for all Arabic content
operations on the E-USAM platform. It replaces ad-hoc calls scattered
across the codebase with a coherent pipeline:

    ┌─────────────────────────────────────────────────────────────────────┐
    │                      ArabicEngine.translate(obj)                    │
    │                                                                     │
    │  1. Detect content type  →  dispatch to the correct translator      │
    │  2. Translate all _ar fields (batch, single AI call per object)     │
    │  3. Run ArabicQualityGate  →  block on scaffolding / short content  │
    │  4. Persist results  →  update TranslationJob                       │
    │  5. Emit arabic.translated event on EventBus                        │
    └─────────────────────────────────────────────────────────────────────┘

Supported content types (all dispatchable via translate() or translate_async()):
  - Course  (+ all Cards, Modules, Lessons)
  - Badge
  - Challenge / GlobalChallenge
  - CareerGoal / Roadmap / RoadmapStage
  - Bundle
  - SimulationTemplate
  - Notification (inline — no async needed)

Arabic dialect policy:
  - Educational content (courses, badges, challenges, careers, bundles,
    simulations): Modern Standard Arabic — فصحى
  - Conversational AI responses (coach, nudges, notifications): Egyptian
    colloquial Arabic (enforced via dialect_policy.py instructions in
    the AI coach and nudge generator)

Usage:
    from api.core.engines.arabic_engine import arabic_engine

    # Translate a single object (sync — use in management commands)
    job = arabic_engine.translate(course)

    # Queue async (use in signals / views)
    arabic_engine.translate_async(course)

    # Bulk backfill a model class (management command)
    arabic_engine.backfill(Course, batch_size=10)

    # Quality check only (no translation)
    result = arabic_engine.quality_check(course)
"""

import logging
from typing import Any, Optional

from .registry import BaseEngine, EngineRegistry
from .event_bus import EventBus

logger = logging.getLogger('engines.arabic')


# ─── Content type registry ─────────────────────────────────────────────────

def _model_label(obj) -> str:
    """Return 'appname.ModelName' for a model instance or class."""
    meta = getattr(obj, '_meta', None) or getattr(obj, 'Meta', None)
    if meta:
        return f"{meta.app_label}.{meta.model_name}"
    return type(obj).__name__.lower()


# ─── Field maps — what gets translated per content type ────────────────────

FIELD_MAPS = {
    # (model_label, field_en, field_ar, max_length | None)
    'courses.course': [
        ('title',          'title_ar',          200),
        ('subtitle',       'subtitle_ar',        300),
        ('description',    'description_ar',     None),
        ('meta_description','meta_description_ar', 160),
        ('prerequisites',  'prerequisites_ar',   None),
        ('instructor_bio', 'instructor_bio_ar',  None),
    ],
    'courses.coursemodule': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
    'courses.lesson': [
        ('title', 'title_ar', 200),
    ],
    'gamification.badge': [
        ('title',       'title_ar',       100),
        ('description', 'description_ar', None),
    ],
    'gamification.challenge': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
    'gamification.globalchallenge': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
    'careers.careergoal': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
    'careers.roadmap': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
    'careers.roadmapstage': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
    'careers.roadmapmilestone': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
    'courses.coursebundle': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
    # bundles app uses a different model path
    'bundles.bundle': [
        ('name',        'name_ar',        200),
        ('description', 'description_ar', None),
    ],
    'simulations.simulationtemplate': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
    'simulations.careerjourney': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
    'knowledge.knowledgesource': [
        ('title',       'title_ar',       500),
        ('description', 'description_ar', None),
    ],
    'knowledge.sourcecollection': [
        ('title',       'title_ar',       300),
        ('description', 'description_ar', None),
    ],
    'onboarding.learningpath': [
        ('title',       'title_ar',       200),
        ('description', 'description_ar', None),
    ],
}


# ─── The Engine ────────────────────────────────────────────────────────────

class ArabicEngine(BaseEngine):
    """
    Unified orchestrator for all Arabic/bilingual content on the platform.

    Responsibilities:
      - Dispatch translation to the right strategy (legacy course engine vs.
        generic field translator)
      - Run the Arabic quality gate after every translation
      - Persist TranslationJob records for every object processed
      - Emit EventBus events consumed by analytics / notifications
      - Provide a bulk backfill API for management commands
    """

    name = 'arabic'
    description = 'Unified bilingual content engine (translation + quality + dialect)'
    version = '2.0.0'

    def setup(self):
        EngineRegistry.register(self)
        logger.info("ArabicEngine v2.0 registered")

    # ── Public API ───────────────────────────────────────────────────────

    def translate(self, obj, triggered_by: str = 'auto', run_quality: bool = True):
        """
        Synchronously translate a single object to Arabic.
        Returns a TranslationJob instance (or None if unsupported type).

        Use this in management commands and tests.
        For web requests use translate_async().
        """
        label = _model_label(obj)
        logger.info(f"ArabicEngine.translate: {label} pk={obj.pk}")

        # Course uses the full pipeline (cards + modules + lessons)
        if label == 'courses.course':
            return self._translate_course_full(obj, triggered_by, run_quality)

        # All other supported types use the generic path
        if label in FIELD_MAPS:
            return self._translate_generic(obj, label, triggered_by, run_quality)

        logger.warning(f"ArabicEngine: unsupported type {label}, skipping")
        return None

    def translate_async(self, obj, triggered_by: str = 'signal'):
        """
        Queue translation via django-rq.
        Safe to call from signals — does not block the request.
        """
        import django_rq
        queue = django_rq.get_queue('default')
        queue.enqueue(
            _translate_worker,
            _model_label(obj),
            obj.pk,
            triggered_by,
        )
        logger.info(f"ArabicEngine: queued translation for {_model_label(obj)} pk={obj.pk}")

    def quality_check(self, obj):
        """
        Run the Arabic quality gate on an object without translating.
        Returns ArabicQualityResult.
        """
        label = _model_label(obj)
        try:
            from services.arabic_quality_gate import validate_arabic_quality
            return validate_arabic_quality(obj)
        except Exception as e:
            logger.warning(f"Quality check failed for {label} pk={obj.pk}: {e}")
            return None

    def backfill(self, model_class, batch_size: int = 10, dry_run: bool = False):
        """
        Bulk translate all objects of a model that are missing Arabic content.

        Args:
            model_class: Django model class (e.g., Course, Badge)
            batch_size: Translate in batches to avoid memory pressure
            dry_run: If True, log what would be translated but don't save

        Returns:
            dict with {'processed': int, 'skipped': int, 'errors': int}
        """
        from django.db import models as django_models

        label = _model_label(model_class)
        field_map = FIELD_MAPS.get(label, [])
        if not field_map:
            logger.warning(f"backfill: no field map for {label}")
            return {'processed': 0, 'skipped': 0, 'errors': 0}

        # Build Q filter: any EN field has content AND corresponding AR field is empty
        from django.db.models import Q
        missing_ar_filter = Q()
        for en_field, ar_field, _ in field_map:
            missing_ar_filter |= (
                Q(**{f'{en_field}__isnull': False}) &
                ~Q(**{f'{en_field}': ''}) &
                (Q(**{f'{ar_field}__isnull': True}) | Q(**{f'{ar_field}': ''}))
            )

        qs = model_class.objects.filter(missing_ar_filter)
        total = qs.count()
        logger.info(f"backfill: {total} {label} objects need Arabic content")

        stats = {'processed': 0, 'skipped': 0, 'errors': 0}

        for i in range(0, total, batch_size):
            batch = list(qs[i:i + batch_size])
            for obj in batch:
                if dry_run:
                    logger.info(f"[dry-run] would translate {label} pk={obj.pk}")
                    stats['processed'] += 1
                    continue
                try:
                    job = self.translate(obj, triggered_by='backfill')
                    if job:
                        stats['processed'] += 1
                    else:
                        stats['skipped'] += 1
                except Exception as e:
                    logger.error(f"backfill error on {label} pk={obj.pk}: {e}")
                    stats['errors'] += 1

        logger.info(f"backfill complete: {stats}")
        return stats

    # ── Private methods ──────────────────────────────────────────────────

    def _translate_course_full(self, course, triggered_by: str, run_quality: bool):
        """
        Full course translation: metadata + all cards + modules + lessons.
        Delegates to translation/engine.py for the heavy lifting.
        """
        from api.translation.engine import translate_course as _legacy_translate
        from api.courses.models import CourseModule, Lesson

        # Step 1: Translate course metadata + cards (legacy engine handles this well)
        job = _legacy_translate(course.id, triggered_by=triggered_by)

        # Step 2: Translate modules
        for module in CourseModule.objects.filter(course=course):
            self._translate_generic(module, 'courses.coursemodule',
                                    triggered_by, run_quality=False)

        # Step 3: Translate lessons
        for lesson in Lesson.objects.filter(module__course=course):
            self._translate_generic(lesson, 'courses.lesson',
                                    triggered_by, run_quality=False)

        # Step 4: Quality gate on the whole course
        if run_quality:
            self._run_quality_gate(course, job)

        # Step 5: Emit event
        try:
            EventBus.emit('arabic.translated',
                          content_type='course',
                          object_id=course.pk,
                          triggered_by=triggered_by)
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

        return job

    def _translate_generic(self, obj, label: str, triggered_by: str,
                            run_quality: bool = True):
        """
        Translate any supported object using FIELD_MAPS.
        Batches all fields into a single AI call.
        """
        from api.translation.engine import translate_fields, get_glossary_context
        from api.translation.validators import contains_scaffolding

        field_map = FIELD_MAPS.get(label, [])
        if not field_map:
            return None

        # Collect fields that need translation
        fields_to_translate = {}
        for en_field, ar_field, _max_len in field_map:
            en_val = getattr(obj, en_field, None)
            ar_val = getattr(obj, ar_field, None)
            if en_val and not ar_val:
                fields_to_translate[en_field] = en_val

        if not fields_to_translate:
            return None  # Already translated or no content

        # Determine context string
        context = self._build_context(obj, label)

        # Single AI call for all fields
        result = translate_fields(fields_to_translate, context=context)
        if not result:
            return None

        # Write back to the object
        saved_fields = []
        for en_field, ar_field, max_len in field_map:
            if en_field in result and result[en_field]:
                val = result[en_field]
                if isinstance(val, str) and not contains_scaffolding(val):
                    if max_len:
                        val = val[:max_len]
                    setattr(obj, ar_field, val)
                    saved_fields.append(ar_field)

        if saved_fields:
            # Use _skip_translation_signal guard if the model has it
            obj._skip_translation_signal = True
            obj.save(update_fields=saved_fields)

            # Log to TranslationJob
            job = self._create_job(label, obj.pk, saved_fields, triggered_by)

            # Quality check
            if run_quality:
                self._run_quality_gate(obj, job)

            # Emit event
            try:
                EventBus.emit('arabic.translated',
                              content_type=label,
                              object_id=obj.pk,
                              triggered_by=triggered_by)
            except Exception:
                logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

            logger.info(f"Translated {label} pk={obj.pk}: {saved_fields}")
            return job

        return None

    def _build_context(self, obj, label: str) -> str:
        """Build a context hint string for the AI translator."""
        parts = [f"Content type: {label}"]
        for field in ('title', 'name'):
            val = getattr(obj, field, None)
            if val:
                parts.append(f"Title: {val}")
                break
        for field in ('difficulty', 'category', 'domain'):
            val = getattr(obj, field, None)
            if val:
                label_str = str(val)
                parts.append(f"{field.capitalize()}: {label_str}")
                break
        return ', '.join(parts)

    def _create_job(self, content_type: str, object_id: int,
                    fields: list, triggered_by: str):
        """Persist a TranslationJob record."""
        try:
            from api.translation.models import TranslationJob
            return TranslationJob.objects.create(
                content_type=content_type,
                object_id=object_id,
                triggered_by=triggered_by,
                status='completed',
                fields_translated=fields,
            )
        except Exception as e:
            logger.warning(f"Could not create TranslationJob: {e}")
            return None

    def _run_quality_gate(self, obj, job=None):
        """Run ArabicQualityGate; flag the TranslationJob if issues found."""
        try:
            from services.arabic_quality_gate import validate_arabic_quality
            result = validate_arabic_quality(obj)
            if job and not result.passed:
                job.flagged_for_review = True
                job.confidence_score = result.score / 100.0
                job.save(update_fields=['flagged_for_review', 'confidence_score'])
                logger.warning(
                    f"Arabic quality gate failed for {_model_label(obj)} "
                    f"pk={obj.pk}: {result.summary}"
                )
            return result
        except Exception as e:
            logger.debug(f"Quality gate skipped: {e}")
            return None


# ── Module-level singleton ────────────────────────────────────────────────

arabic_engine = ArabicEngine()


# ── Worker function (must be module-level for django-rq pickle) ───────────

def _translate_worker(model_label: str, object_id: int, triggered_by: str):
    """
    RQ worker entry point.
    Resolves the object from DB, then calls arabic_engine.translate().
    """
    from django.apps import apps

    app_label, model_name = model_label.split('.')
    try:
        model_class = apps.get_model(app_label, model_name)
        obj = model_class.objects.get(pk=object_id)
        arabic_engine.translate(obj, triggered_by=triggered_by)
    except Exception as e:
        logger.error(
            f"_translate_worker failed for {model_label} pk={object_id}: {e}",
            exc_info=True,
        )
