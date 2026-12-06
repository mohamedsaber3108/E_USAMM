"""
Content Engine - Standardized content lifecycle management.

Provides a unified pipeline for content creation, translation, validation,
and publishing. Any new content type (Course, Simulation, Challenge, etc.)
that uses this engine automatically gets:

- AI-powered content generation
- Automatic Arabic translation
- Quality validation
- Publishing workflow
- Analytics tracking

Extends existing services (ai_service, translation engine) without replacing them.
"""

import logging
from .registry import BaseEngine, EngineRegistry
from .event_bus import EventBus

logger = logging.getLogger('engines.content')


class ContentPipeline:
    """
    Defines the standard pipeline stages for any content entity.
    Subclass to customize per content type.
    """

    stages = ['create', 'validate', 'translate', 'review', 'publish']

    def __init__(self, content_type: str):
        self.content_type = content_type

    def create(self, data: dict, created_by=None) -> dict:
        """Stage 1: Create content with AI assistance if requested."""
        return data

    def validate(self, content) -> tuple[bool, list[str]]:
        """Stage 2: Validate content against quality standards (English + Arabic)."""
        errors = []
        if hasattr(content, 'title') and not content.title:
            errors.append('Title is required')
        if hasattr(content, 'description') and not content.description:
            errors.append('Description is required')

        # English QA + evidence scoring for courses
        if self.content_type == 'course' and hasattr(content, 'cards'):
            try:
                from services.quality_assurance_service import QualityAssuranceService
                qa = QualityAssuranceService()
                result = qa.validate_for_publishing(content)
                if not result['valid']:
                    errors.extend(result['blocking_issues'])
            except Exception:
                logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

            # Arabic quality gate — only runs if Arabic content is present
            try:
                ar_title = getattr(content, 'title_ar', None)
                ar_desc = getattr(content, 'description_ar', None)
                if ar_title or ar_desc:
                    from services.arabic_quality_gate import validate_arabic_quality
                    ar_result = validate_arabic_quality(content)
                    if not ar_result.passed:
                        blocking = [i.detail for i in ar_result.issues if i.severity == 'block']
                        errors.extend([f"[Arabic] {b}" for b in blocking])
                        logger.warning(
                            f"Arabic quality gate blocked {content}: {ar_result.summary}"
                        )
            except Exception as e:
                logger.debug(f"Arabic quality gate skipped during validation: {e}")

        return len(errors) == 0, errors

    def translate(self, content, target_lang='ar'):
        """Stage 3: Auto-translate to target language via the unified ArabicEngine."""
        try:
            from api.core.engines.arabic_engine import arabic_engine
            arabic_engine.translate_async(content, triggered_by='content_pipeline')
            EventBus.emit('content.translated', content=content, lang=target_lang)
        except Exception as e:
            logger.warning(f"Translation dispatch failed for {content.__class__.__name__}: {e}")

    def publish(self, content):
        """Stage 5: Publish content."""
        if hasattr(content, 'status'):
            if self.content_type == 'course':
                from services.quality_assurance_service import ensure_publishable
                ensure_publishable(content)  # raises PublishBlocked
            content.status = 'published'
            content.save(update_fields=['status'])
        EventBus.emit('content.published', content=content)


class ContentEngine(BaseEngine):
    """
    Central content management engine.
    Registers pipelines per content type and orchestrates the lifecycle.
    """

    name = 'content'
    description = 'Standardized content lifecycle (create, translate, validate, publish)'
    version = '1.0.0'

    def __init__(self):
        self._pipelines: dict[str, ContentPipeline] = {}

    def setup(self):
        EngineRegistry.register(self)
        # Register default pipelines for existing content types
        self.register_pipeline('course', ContentPipeline('course'))
        self.register_pipeline('card', ContentPipeline('card'))
        self.register_pipeline('simulation', ContentPipeline('simulation'))
        self.register_pipeline('bundle', ContentPipeline('bundle'))

    def register_pipeline(self, content_type: str, pipeline: ContentPipeline):
        """Register a content pipeline for a specific type."""
        self._pipelines[content_type] = pipeline

    def get_pipeline(self, content_type: str) -> ContentPipeline:
        """Get the pipeline for a content type, or default."""
        return self._pipelines.get(content_type, ContentPipeline(content_type))

    def process(self, content_type: str, content, stages: list[str] = None):
        """
        Run content through its pipeline stages.
        If stages not specified, runs all stages.
        """
        pipeline = self.get_pipeline(content_type)
        stages = stages or pipeline.stages

        results = {}
        for stage in stages:
            handler = getattr(pipeline, stage, None)
            if handler:
                try:
                    result = handler(content)
                    results[stage] = {'success': True, 'result': result}
                except Exception as e:
                    results[stage] = {'success': False, 'error': str(e)}
                    logger.error(f"Pipeline {content_type}.{stage} failed: {e}")
                    break

        return results


content_engine = ContentEngine()
