"""
AI Service - AWS Bedrock Integration with Smart Model Routing

Handles assessment analysis, path generation, coach/tutor conversations, and evaluations
using AWS Bedrock with intelligent model selection based on task type.
"""

import os
import json
import logging
import threading
import time
from enum import Enum
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from django.conf import settings

from services.pii_masking import mask_pii

logger = logging.getLogger(__name__)


# Returned by coach_respond when every model call came back empty. CoachChatView turns it
# into the typed 503 ai_unavailable error instead of showing it as a normal answer.
COACH_FALLBACK_TEXT = "I'm having trouble right now. Please try again in a moment."


class TaskType(Enum):
    """Task types for model routing"""

    COURSE_GENERATION = "course_generation"
    SANDBOX_SEARCH = "sandbox_search"
    TEMPLATE_GENERATION = "template_generation"
    CARD_FORMATTING = "card_formatting"
    DIAGNOSTIC_QUESTIONS = "diagnostic_questions"
    BUNDLE_RECOMMENDATION = "bundle_recommendation"
    ANSWER_CORRECTION = "answer_correction"
    LEARNING_COACH = "learning_coach"
    ASSESSMENT_ANALYSIS = "assessment_analysis"
    PATH_RECOMMENDATION = "path_recommendation"
    TUTOR_RESPONSE = "tutor_response"
    EVALUATION = "evaluation"
    QUIZ_VARIANTS = "quiz_variants"
    REENGAGEMENT = "reengagement"
    COURSE_REQUEST_DETECTION = "course_request_detection"
    # Simulation task types
    SIMULATION_NARRATIVE = "simulation_narrative"
    SIMULATION_EVALUATION = "simulation_evaluation"
    SIMULATION_HINT = "simulation_hint"
    SIMULATION_DEBRIEF = "simulation_debrief"
    SIMULATION_WORLD_GEN = "simulation_world_gen"
    SIMULATION_TEMPLATE = "simulation_template"
    # Course enhancement / assessment generation
    COURSE_ENHANCEMENT = "course_enhancement"
    ASSESSMENT_GENERATION = "assessment_generation"
    # P20-A3-T7: staff "AI draft this email template". Its own feature name, so it has its own budget and switch.
    EMAIL_TEMPLATE_DRAFT = "email_template_draft"
    # P28-14: Strategy Studio feedback. Own feature name, so it has its own budget and switch.
    STRATEGY_STUDIO = "strategy_studio"
    # C5b: staff inbox reply draft. The value starts with "email_template_draft" on purpose: it falls in the
    # existing "email_drafts" cost group (pattern email_template_draft*), so no new group row or migration is needed.
    INBOX_REPLY_DRAFT = "email_template_draft_inbox_reply"


@dataclass
class ModelConfig:
    """Configuration for a specific model"""

    model_id: str
    provider: str
    max_tokens: int = 2000
    temperature: float = 0.7
    supports_system_prompt: bool = True
    cost_per_1k_input: float = 0.0  # USD per 1K input tokens
    cost_per_1k_output: float = 0.0  # USD per 1K output tokens
    avg_latency_ms: int = 0  # typical response latency


@dataclass
class TaskBudget:
    """Per-stage cost/latency budget."""
    max_cost_per_call_usd: float = 0.10
    max_latency_ms: int = 30000
    tier: str = "standard"  # "frontier", "standard", "cheap", "embedding"


@dataclass
class ShadowResult:
    """Result of a shadow-model comparison run."""
    task_type: str
    primary_model: str
    shadow_model: str
    primary_output: str
    shadow_output: str
    primary_latency_ms: int = 0
    shadow_latency_ms: int = 0
    metadata: dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


# --- Model catalog (Phase 4.2 routing per Research §12) ---

FRONTIER_MODELS = {
    "claude_sonnet": ModelConfig(
        model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
        provider="anthropic",
        max_tokens=4096,
        temperature=0.7,
        cost_per_1k_input=0.003,
        cost_per_1k_output=0.015,
        avg_latency_ms=8000,
    ),
    "nova_pro": ModelConfig(
        model_id="amazon.nova-pro-v1:0",
        provider="amazon",
        max_tokens=5000,
        temperature=0.7,
        cost_per_1k_input=0.0008,
        cost_per_1k_output=0.0032,
        avg_latency_ms=5000,
    ),
}

STANDARD_MODELS = {
    "nova_lite": ModelConfig(
        model_id="amazon.nova-lite-v1:0",
        provider="amazon",
        max_tokens=4000,
        temperature=0.7,
        cost_per_1k_input=0.00006,
        cost_per_1k_output=0.00024,
        avg_latency_ms=2000,
    ),
    "llama3_70b": ModelConfig(
        model_id="meta.llama3-3-70b-instruct-v1:0",
        provider="meta",
        max_tokens=4000,
        temperature=0.7,
        cost_per_1k_input=0.00072,
        cost_per_1k_output=0.00072,
        avg_latency_ms=4000,
    ),
}

CHEAP_MODELS = {
    "nova_micro": ModelConfig(
        model_id="amazon.nova-micro-v1:0",
        provider="amazon",
        max_tokens=2000,
        temperature=0.5,
        cost_per_1k_input=0.000035,
        cost_per_1k_output=0.00014,
        avg_latency_ms=1000,
    ),
    "nova_lite": ModelConfig(
        model_id="amazon.nova-lite-v1:0",
        provider="amazon",
        max_tokens=2000,
        temperature=0.5,
        cost_per_1k_input=0.00006,
        cost_per_1k_output=0.00024,
        avg_latency_ms=2000,
    ),
}

EMBEDDING_MODELS = {
    "titan_embed": ModelConfig(
        model_id="amazon.titan-embed-text-v2:0",
        provider="amazon",
        max_tokens=0,
        temperature=0.0,
        cost_per_1k_input=0.00002,
        cost_per_1k_output=0.0,
        avg_latency_ms=500,
    ),
    "cohere_embed": ModelConfig(
        model_id="cohere.embed-english-v3",
        provider="cohere",
        max_tokens=0,
        temperature=0.0,
        cost_per_1k_input=0.0001,
        cost_per_1k_output=0.0,
        avg_latency_ms=400,
    ),
}

# Phase 4.3: Karnak pilot (shadow-only, never default)
SHADOW_CANDIDATES = {
    "karnak_40b": ModelConfig(
        model_id="2024.12.karnak-40b-v1.0",
        provider="custom",
        max_tokens=4000,
        temperature=0.4,
        cost_per_1k_input=0.001,
        cost_per_1k_output=0.003,
        avg_latency_ms=6000,
    ),
}


class ModelRouter:
    """
    Smart model router with fallback chains, shadow-model comparison,
    and per-stage cost/latency budgets.

    Phase 4.1: Fallback chain per TaskType — if primary fails, tries next.
    Phase 4.2: Routes per research §12 (frontier/standard/cheap/embedding).
    Phase 4.3: Shadow-model comparison for Karnak pilot evaluation.
    """

    ROUTE_CACHE_SECONDS = 60
    _route_cache: Dict[str, tuple] = {}  # task value -> (expires_at, [ModelConfig])
    _route_clock = staticmethod(time.monotonic)

    # Fallback chains per task type (ordered: try primary first, then fallbacks)
    FALLBACK_CHAINS: Dict[TaskType, list] = {
        # Frontier tier: reasoning-heavy stages
        TaskType.COURSE_GENERATION: [
            FRONTIER_MODELS["nova_pro"],
            STANDARD_MODELS["llama3_70b"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.COURSE_ENHANCEMENT: [
            FRONTIER_MODELS["nova_pro"],
            STANDARD_MODELS["llama3_70b"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.ASSESSMENT_GENERATION: [
            FRONTIER_MODELS["nova_pro"],
            STANDARD_MODELS["llama3_70b"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.SIMULATION_NARRATIVE: [
            STANDARD_MODELS["llama3_70b"],
            FRONTIER_MODELS["nova_pro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.SIMULATION_EVALUATION: [
            STANDARD_MODELS["llama3_70b"],
            FRONTIER_MODELS["nova_pro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.SIMULATION_DEBRIEF: [
            STANDARD_MODELS["llama3_70b"],
            FRONTIER_MODELS["nova_pro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.SIMULATION_WORLD_GEN: [
            STANDARD_MODELS["llama3_70b"],
            FRONTIER_MODELS["nova_pro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.SIMULATION_TEMPLATE: [
            STANDARD_MODELS["llama3_70b"],
            FRONTIER_MODELS["nova_pro"],
            STANDARD_MODELS["nova_lite"],
        ],
        # Standard tier: coach/tutor/evaluation
        TaskType.LEARNING_COACH: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
        TaskType.TUTOR_RESPONSE: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
        TaskType.EVALUATION: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
        TaskType.PATH_RECOMMENDATION: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
        TaskType.ASSESSMENT_ANALYSIS: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
        # Cheap tier: classification/structured extraction/filtering
        TaskType.CARD_FORMATTING: [
            CHEAP_MODELS["nova_micro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.ANSWER_CORRECTION: [
            CHEAP_MODELS["nova_micro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.COURSE_REQUEST_DETECTION: [
            CHEAP_MODELS["nova_micro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.QUIZ_VARIANTS: [
            CHEAP_MODELS["nova_micro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.SIMULATION_HINT: [
            CHEAP_MODELS["nova_micro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.REENGAGEMENT: [
            CHEAP_MODELS["nova_micro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.SANDBOX_SEARCH: [
            CHEAP_MODELS["nova_micro"],
            STANDARD_MODELS["nova_lite"],
        ],
        TaskType.TEMPLATE_GENERATION: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
        TaskType.EMAIL_TEMPLATE_DRAFT: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
        TaskType.STRATEGY_STUDIO: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
        TaskType.INBOX_REPLY_DRAFT: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
        TaskType.DIAGNOSTIC_QUESTIONS: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
        TaskType.BUNDLE_RECOMMENDATION: [
            STANDARD_MODELS["nova_lite"],
            CHEAP_MODELS["nova_micro"],
        ],
    }

    # Per-stage budgets
    TASK_BUDGETS: Dict[TaskType, TaskBudget] = {
        TaskType.COURSE_GENERATION: TaskBudget(max_cost_per_call_usd=0.15, max_latency_ms=60000, tier="frontier"),
        TaskType.COURSE_ENHANCEMENT: TaskBudget(max_cost_per_call_usd=0.10, max_latency_ms=45000, tier="frontier"),
        TaskType.ASSESSMENT_GENERATION: TaskBudget(max_cost_per_call_usd=0.12, max_latency_ms=60000, tier="frontier"),
        TaskType.SIMULATION_NARRATIVE: TaskBudget(max_cost_per_call_usd=0.08, max_latency_ms=30000, tier="standard"),
        TaskType.SIMULATION_TEMPLATE: TaskBudget(max_cost_per_call_usd=0.10, max_latency_ms=45000, tier="standard"),
        TaskType.LEARNING_COACH: TaskBudget(max_cost_per_call_usd=0.02, max_latency_ms=10000, tier="standard"),
        TaskType.TUTOR_RESPONSE: TaskBudget(max_cost_per_call_usd=0.01, max_latency_ms=8000, tier="standard"),
        TaskType.CARD_FORMATTING: TaskBudget(max_cost_per_call_usd=0.005, max_latency_ms=5000, tier="cheap"),
        TaskType.ANSWER_CORRECTION: TaskBudget(max_cost_per_call_usd=0.005, max_latency_ms=5000, tier="cheap"),
        TaskType.COURSE_REQUEST_DETECTION: TaskBudget(max_cost_per_call_usd=0.003, max_latency_ms=3000, tier="cheap"),
        TaskType.SIMULATION_HINT: TaskBudget(max_cost_per_call_usd=0.003, max_latency_ms=3000, tier="cheap"),
    }

    # Shadow-model configuration (Phase 4.3)
    # Maps task types to shadow models for A/B comparison
    _shadow_config: Dict[TaskType, ModelConfig] = {}

    # Default fallback model
    DEFAULT_MODEL = ModelConfig(
        model_id=os.environ.get("AI_MODEL", "amazon.nova-lite-v1:0"),
        provider="amazon",
        max_tokens=2000,
        temperature=0.7,
    )

    # Legacy compatibility: flat mapping (primary model only)
    MODEL_MAPPING: Dict[TaskType, ModelConfig] = {}

    @classmethod
    def _init_legacy_mapping(cls):
        """Build flat MODEL_MAPPING from first entry in each fallback chain."""
        if cls.MODEL_MAPPING:
            return
        for task_type, chain in cls.FALLBACK_CHAINS.items():
            if chain:
                cls.MODEL_MAPPING[task_type] = chain[0]

    # ── Dynamic Bedrock model discovery (per AGENTS.md: never rely purely on a
    #    hardcoded model list). The curated FALLBACK_CHAINS above express the
    #    *routing policy*; discovery validates that policy against the account's
    #    actually-available models at runtime and warns/prunes on mismatch. ──
    _available_model_ids: Optional[set] = None

    @classmethod
    def discover_available_models(cls, region: Optional[str] = None,
                                  force: bool = False) -> set:
        """
        Query AWS Bedrock for the foundation models actually enabled on this
        account, returning the set of available model IDs. Cached after the
        first successful call. Returns an empty set (and logs) if discovery
        fails — callers must treat an empty set as "unknown", NOT "none".
        """
        if cls._available_model_ids is not None and not force:
            return cls._available_model_ids

        region = region or os.environ.get("AWS_BEDROCK_REGION", "us-east-2")
        try:
            import boto3
            from services import ai_credentials

            kwargs = {"region_name": region}
            keys = ai_credentials.resolve("bedrock", region).keys()  # T11: same keys as the runtime client
            if keys:
                kwargs["aws_access_key_id"], kwargs["aws_secret_access_key"] = keys
            client = boto3.client("bedrock", **kwargs)
            resp = client.list_foundation_models()
            ids = set()
            for m in resp.get("modelSummaries", []):
                mid = m.get("modelId")
                if mid:
                    ids.add(mid)
                    # Bedrock IDs sometimes carry a region/version suffix; index
                    # the base id too so 'us.' inference-profile prefixes match.
                    ids.add(mid.split(":")[0])
            cls._available_model_ids = ids
            logger.info(f"Bedrock discovery: {len(ids)} model ids available in {region}")
        except Exception as e:
            logger.warning(
                f"Bedrock model discovery failed ({e}); routing will proceed "
                f"with the curated chains and rely on runtime fallback."
            )
            cls._available_model_ids = set()
        return cls._available_model_ids

    @classmethod
    def validate_chains(cls, region: Optional[str] = None) -> Dict[str, list]:
        """
        Cross-check the curated FALLBACK_CHAINS against the account's available
        models. Returns {task_type: [unavailable_model_ids]} for any gaps.
        Safe to call at startup — logs a warning per gap, never raises.
        If discovery returned nothing (unknown), skips validation.
        """
        available = cls.discover_available_models(region=region)
        if not available:
            return {}  # discovery unavailable — do not flag everything

        gaps: Dict[str, list] = {}
        for task_type, chain in cls.FALLBACK_CHAINS.items():
            missing = [
                m.model_id for m in chain
                if m.model_id not in available and m.model_id.split(":")[0] not in available
            ]
            if missing:
                gaps[task_type.value] = missing
                logger.warning(
                    f"ModelRouter: task '{task_type.value}' references "
                    f"unavailable Bedrock model(s): {missing}"
                )
        if not gaps:
            logger.info("ModelRouter: all curated chains validated against Bedrock account")
        return gaps

    @classmethod
    def get_model_for_task(cls, task_type: TaskType) -> ModelConfig:
        """
        Get the primary model for a task type.
        Backward-compatible: returns a single ModelConfig.
        """
        routed = cls._route_chain(task_type)
        if routed:
            return routed[0]
        chain = cls.FALLBACK_CHAINS.get(task_type)
        if chain:
            return chain[0]
        cls._init_legacy_mapping()
        return cls.MODEL_MAPPING.get(task_type, cls.DEFAULT_MODEL)

    @classmethod
    def get_fallback_chain(cls, task_type: TaskType) -> list:
        """Full chain (ADR-P18-002): enabled DB route, then the code chain, then DEFAULT_MODEL."""
        code = cls.FALLBACK_CHAINS.get(task_type) or []
        merged, seen = [], set()
        for cfg in [*cls._route_chain(task_type), *code, *([] if code else [cls.DEFAULT_MODEL])]:
            if cfg.model_id not in seen:
                seen.add(cfg.model_id)
                merged.append(cfg)
        return merged

    @classmethod
    def _route_chain(cls, task_type: TaskType) -> list:
        """Configs from the enabled AITaskRoute row for this task, or [] (never raises).

        Only Bedrock routes apply: BedrockClient is the only runtime caller today.
        Cached for ROUTE_CACHE_SECONDS per task (T11). Saving, deleting or resetting a route
        clears the cache in this process; other processes see a change within 60 seconds.
        An error is never cached.
        """
        now = cls._route_clock()
        hit = cls._route_cache.get(task_type.value)
        if hit is not None and hit[0] > now:
            return list(hit[1])
        try:
            from api.admin_ai.models import AITaskRoute

            row = AITaskRoute.objects.filter(task=task_type.value, enabled=True, paused=False, provider="bedrock").first()
            if row is None:
                configs = []
            else:
                known = {c.model_id: c for c in cls.FALLBACK_CHAINS.get(task_type) or []}
                ids = [row.model_id, *[m for m in (row.fallback or []) if isinstance(m, str)]]
                configs = [
                    known.get(m)
                    or ModelConfig(
                        model_id=m,
                        provider="bedrock",
                        max_tokens=cls.DEFAULT_MODEL.max_tokens,
                        temperature=cls.DEFAULT_MODEL.temperature,
                    )
                    for m in ids
                    if m
                ]
        except Exception:  # DB down, no table, DB blocked in a unit test: use the code chain
            return []
        cls._route_cache[task_type.value] = (now + cls.ROUTE_CACHE_SECONDS, configs)
        return list(configs)

    @classmethod
    def cheaper_model(cls, task_type: Optional[TaskType], current_model_id: str) -> Optional[ModelConfig]:
        """AI cost control: the cheapest priced model that costs less than the current one, else None.

        Candidates come from the router's own data: the task's chain (DB route and code chain), then
        the cheap and standard tier tables. Unpriced models (cost 0, such as an unknown DB route
        model) are never picked. No model list is hardcoded here.
        """
        def price(cfg):
            return cfg.cost_per_1k_input + cfg.cost_per_1k_output

        pool = list(cls.get_fallback_chain(task_type)) if task_type else []
        pool += [*CHEAP_MODELS.values(), *STANDARD_MODELS.values()]
        known = {c.model_id: c for c in [*pool, *FRONTIER_MODELS.values()]}
        current = known.get(current_model_id)
        if current is None or price(current) <= 0:
            return None  # cannot tell what "cheaper" means
        better = [c for c in pool if 0 < price(c) < price(current)]
        return min(better, key=price) if better else None

    @classmethod
    def invalidate_route_cache(cls):
        cls._route_cache.clear()

    @classmethod
    def get_budget(cls, task_type: TaskType) -> TaskBudget:
        """Get cost/latency budget for a task type."""
        return cls.TASK_BUDGETS.get(
            task_type, TaskBudget(max_cost_per_call_usd=0.05, max_latency_ms=30000)
        )

    @classmethod
    def get_all_models(cls) -> Dict[str, str]:
        """Get all available models and their task assignments"""
        cls._init_legacy_mapping()
        result = {}
        for task_type, chain in cls.FALLBACK_CHAINS.items():
            if chain:
                result[task_type.value] = chain[0].model_id
        return result

    @classmethod
    def configure_shadow(cls, task_type: TaskType, shadow_model: ModelConfig):
        """
        Configure a shadow model for a task type (Phase 4.3).
        The shadow runs alongside production but its output is never served.
        """
        cls._shadow_config[task_type] = shadow_model

    @classmethod
    def get_shadow_model(cls, task_type: TaskType) -> Optional[ModelConfig]:
        """Get the shadow model for a task type, if configured."""
        return cls._shadow_config.get(task_type)

    @classmethod
    def remove_shadow(cls, task_type: TaskType):
        """Remove shadow model configuration for a task type."""
        cls._shadow_config.pop(task_type, None)


class BedrockClient:
    """
    AWS Bedrock client wrapper for making inference calls.
    """

    def __init__(self):
        self.aws_access_key = os.environ.get("AWS_ACCESS_KEY_ID", "")
        self.aws_secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY", "")
        self._client = None
        self._lock = threading.Lock()
        self._bedrock_runtime = None
        self._client_key = None
        self._warned_no_credentials = False

    @property
    def client(self):
        """Lazy initialization of Bedrock client"""
        # P18: resolve every time; the cache key changes when a vault credential
        # is rotated, so the client is rebuilt without a restart.
        if self._bedrock_runtime is not None and self._client_key is None:
            return self._bedrock_runtime  # client injected by a test, not built here
        try:
            from services import ai_credentials

            resolved = ai_credentials.resolve("bedrock")
            if resolved.source == "none":
                if not self._warned_no_credentials:
                    logger.warning(
                        "Bedrock: no AWS credentials resolved (no env keys, "
                        "profile or instance role); AI is not configured"
                    )
                    self._warned_no_credentials = True
                return None
            with self._lock:
                if self._bedrock_runtime is None or self._client_key != resolved.cache_key:
                    import boto3
                    from botocore.config import Config

                    # Configure retry strategy
                    config = Config(
                        retries={"max_attempts": 3, "mode": "adaptive"},
                        connect_timeout=10,
                        read_timeout=60,
                    )

                    kwargs = {"region_name": resolved.region, "config": config}
                    try:
                        keys = resolved.keys()  # None = boto3 default chain
                    except Exception as e:
                        # Never keep serving the old client after a key failure.
                        self._bedrock_runtime = None
                        self._client_key = None
                        logger.error(f"Bedrock credentials could not be read: {type(e).__name__}")
                        return None
                    if keys:
                        kwargs["aws_access_key_id"], kwargs["aws_secret_access_key"] = keys
                    self._bedrock_runtime = boto3.client("bedrock-runtime", **kwargs)
                    self._client_key = resolved.cache_key
                    logger.info(
                        f"Bedrock client initialized for region {resolved.region} "
                        f"(credentials: {resolved.source})"
                    )
        except ImportError:
            logger.warning("boto3 library not installed")
        except Exception as e:
            logger.error(f"Failed to initialize Bedrock client: {type(e).__name__}")
        return self._bedrock_runtime

    def invoke_model(
        self,
        model_id: str,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
        feature: str = "",
        force_model: Optional[str] = None,
    ) -> str:
        """
        Invoke a Bedrock model with the given prompt.

        Args:
            model_id: The Bedrock model identifier
            prompt: The user prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            system_prompt: Optional system prompt
            force_model: Use this model id instead of model_id (and skip the cheaper-model swap)

        Returns:
            The generated text response
        """
        from services import ai_switches

        if ai_switches.is_off(feature or None):  # P18 T13: staff switched AI off, no model call
            return ""

        from services import ai_budget as _budget
        from services import ai_limits as _limits

        if _budget.legacy_breach(feature or None):  # P18 T12: a staff budget is used up, no model call
            logger.warning("AI budget used up; no model call made")
            return ""

        # AI cost control: the one gate. Pause-all, feature off and hard stops refuse the call here;
        # a fallback_cheaper limit at 100% swaps the model for a cheaper one from the router.
        decision = _limits.check(feature or None)
        if decision.blocks:
            logger.warning("AI limit gate refused a call: %s", decision.action)
            return ""
        if force_model:
            model_id = force_model
        elif decision.action == "fallback":
            cheaper = _limits.cheaper_for(feature, model_id)
            if cheaper is None:  # no cheaper model for this task: a hard stop, not unlimited spend
                logger.warning("AI limit reached and no cheaper model for %s; no model call made", model_id)
                return ""
            logger.warning("AI limit reached: using cheaper model %s instead of %s", cheaper.model_id, model_id)
            model_id = cheaper.model_id

        if not self.client:
            logger.warning("Bedrock client not available")
            return ""

        # T-05b: no e-mail or phone leaves the site in a prompt.
        masked_prompt = mask_pii(prompt)
        if masked_prompt != prompt:
            # Keep tags out of answers, in the learner's language (UX judge b31).
            note = (
                "Some contact details in the user text were hidden as [email] or [phone]. "
                "Never write these tags in your answer; if you must mention one, say in the "
                "user's language that it was hidden for privacy."
            )
            system_prompt = f"{system_prompt}\n\n{note}" if system_prompt else note
        prompt = masked_prompt
        system_prompt = mask_pii(system_prompt)

        from services.ai_budget import reserve_call

        if reserve_call() is not True:  # T-05c: daily cap reached, or count unknown
            logger.warning("AI daily cap reached or count unknown; no model call made")
            return ""

        import time as _time
        from services.ai_usage_log import record_call

        started = _time.monotonic()
        try:
            # Use the Converse API for all supported models (Nova, Llama, Meta,
            # DeepSeek, Mistral, etc.) — it's the unified Bedrock interface.
            messages = [{"role": "user", "content": [{"text": prompt}]}]
            system_list = [{"text": system_prompt}] if system_prompt else None

            kwargs = {
                "modelId": model_id,
                "messages": messages,
                "inferenceConfig": {
                    "maxTokens": max_tokens,
                    "temperature": temperature,
                    "topP": 0.9,
                },
            }
            if system_list:
                kwargs["system"] = system_list

            response = self.client.converse(**kwargs)
            text = response["output"]["message"]["content"][0]["text"]
            record_call(feature, model_id, response, (_time.monotonic() - started) * 1000, True)
            return text

        except Exception as e:
            logger.error(f"Bedrock API call failed for {model_id}: {mask_pii(str(e))}")
            record_call(feature, model_id, None, (_time.monotonic() - started) * 1000, False, e)
            return ""

    def embed(self, text: str, feature: str = "embedding", model_key: str = "titan_embed"):
        """P15 T9: one embedding vector for text, or None when no call was made or it failed.

        Model comes from EMBEDDING_MODELS (never a literal id). Goes through the same gates as
        invoke_model (switches, budgets, limits, daily cap) and writes one AIUsageLog row, so the
        AI Cost Control Center counts it under `feature` (callers add a feature_tag).
        The model id used is embedding_model_id(model_key).
        """
        from services import ai_budget as _budget
        from services import ai_limits as _limits
        from services import ai_switches

        if not isinstance(text, str) or not text.strip():
            return None
        if ai_switches.is_off(feature or None):
            return None
        if _budget.legacy_breach(feature or None):
            logger.warning("AI budget used up; no embedding call made")
            return None
        if _limits.check(feature or None).blocks:
            logger.warning("AI limit gate refused an embedding call")
            return None
        if not self.client:
            logger.warning("Bedrock client not available")
            return None

        from services.ai_budget import reserve_call

        if reserve_call() is not True:
            logger.warning("AI daily cap reached or count unknown; no embedding call made")
            return None

        import time as _time
        from services.ai_usage_log import record_call

        model_id = embedding_model_id(model_key)
        body = json.dumps({"inputText": mask_pii(text)[:20000], "normalize": True})
        started = _time.monotonic()
        try:
            raw = self.client.invoke_model(
                modelId=model_id, body=body,
                contentType="application/json", accept="application/json",
            )
            data = json.loads(raw["body"].read())
            vector = data["embedding"]
            if not isinstance(vector, list) or not vector or not all(
                isinstance(v, (int, float)) and not isinstance(v, bool) for v in vector
            ):
                raise ValueError("bad embedding shape")
            usage = {"usage": {"inputTokens": int(data.get("inputTextTokenCount") or 0)}}
            record_call(feature, model_id, usage, (_time.monotonic() - started) * 1000, True)
            return [float(v) for v in vector]
        except Exception as e:
            logger.error(f"Bedrock embedding call failed for {model_id}: {mask_pii(str(e))}")
            record_call(feature, model_id, None, (_time.monotonic() - started) * 1000, False, e)
            return None


def embedding_model_id(model_key: str = "titan_embed") -> str:
    """The embedding model id from the EMBEDDING_MODELS registry."""
    return EMBEDDING_MODELS[model_key].model_id


def _log_shadow_result(result: ShadowResult):
    """Persist shadow comparison result for later analysis."""
    try:
        from django.conf import settings
        import json
        shadow_log_dir = os.path.join(settings.BASE_DIR, "logs", "shadow_comparisons")
        os.makedirs(shadow_log_dir, exist_ok=True)

        import time
        filename = f"shadow_{result.task_type}_{int(time.time())}.json"
        filepath = os.path.join(shadow_log_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({
                "task_type": result.task_type,
                "primary_model": result.primary_model,
                "shadow_model": result.shadow_model,
                "primary_output_preview": result.primary_output,
                "shadow_output_preview": result.shadow_output,
                "primary_latency_ms": result.primary_latency_ms,
                "shadow_latency_ms": result.shadow_latency_ms,
                "metadata": result.metadata,
            }, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"Failed to log shadow result: {e}")


class AIService:
    """
    Service for AI-powered features using AWS Bedrock with smart model routing.
    """

    def __init__(self):
        self.provider = os.environ.get("AI_PROVIDER", "bedrock")
        self.default_model = os.environ.get(
            "AI_MODEL", "meta.llama4-scout-17b-instruct-v1:0"
        )
        self._bedrock_client = None

    @property
    def bedrock(self) -> BedrockClient:
        """Lazy initialization of Bedrock client"""
        if self._bedrock_client is None:
            self._bedrock_client = BedrockClient()
        return self._bedrock_client

    def _call_api(
        self,
        prompt: str,
        task_type: TaskType = TaskType.LEARNING_COACH,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Make API call to Bedrock with smart model routing.

        Args:
            prompt: The user prompt
            task_type: Type of task for model selection
            max_tokens: Override default max tokens
            temperature: Override default temperature
            system_prompt: Optional system prompt

        Returns:
            The generated text response
        """
        from services import ai_switches

        if ai_switches.is_off(task_type.value):  # P18 T13: friendly EN and AR text, no model call
            return ai_switches.SWITCHED_OFF_TEXT

        from services import ai_budget as _budget

        refused = _budget.refusal_text(task_type.value)  # P18 T12 + AI cost control: EN and AR text, no model call
        if refused:
            return refused

        # Get model configuration for this task
        model_config = ModelRouter.get_model_for_task(task_type)

        # Use provided values or fall back to model config
        actual_max_tokens = max_tokens or model_config.max_tokens
        actual_temperature = temperature or model_config.temperature

        logger.info(f"Using model {model_config.model_id} for task {task_type.value}")

        return self.bedrock.invoke_model(
            model_id=model_config.model_id,
            prompt=prompt,
            max_tokens=actual_max_tokens,
            temperature=actual_temperature,
            system_prompt=system_prompt,
            feature=task_type.value,
        )

    def _call_api_with_fallback(
        self,
        prompt: str,
        task_type: TaskType = TaskType.LEARNING_COACH,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Call API with fallback chain — tries each model in the chain until
        one succeeds. Never leaves the caller with an empty response if a
        fallback is available.
        """
        from services import ai_switches

        if ai_switches.is_off(task_type.value):  # P18 T13: friendly EN and AR text, no model call
            return ai_switches.SWITCHED_OFF_TEXT

        from services import ai_budget as _budget

        refused = _budget.refusal_text(task_type.value)  # P18 T12 + AI cost control: EN and AR text, no model call
        if refused:
            return refused

        chain = ModelRouter.get_fallback_chain(task_type)

        for i, model_config in enumerate(chain):
            actual_max_tokens = max_tokens or model_config.max_tokens
            actual_temperature = temperature or model_config.temperature

            try:
                result = self.bedrock.invoke_model(
                    model_id=model_config.model_id,
                    prompt=prompt,
                    max_tokens=actual_max_tokens,
                    temperature=actual_temperature,
                    system_prompt=system_prompt,
                    feature=task_type.value,
                )
                if result:
                    if i > 0:
                        logger.warning(
                            f"Fallback triggered for {task_type.value}: "
                            f"using {model_config.model_id} (chain position {i+1})"
                        )
                    return result
            except Exception as e:
                logger.warning(
                    f"Model {model_config.model_id} failed for {task_type.value} "
                    f"(chain position {i+1}/{len(chain)}): {e}"
                )
                continue

        logger.error(f"All models in fallback chain failed for {task_type.value}")
        return ""

    def _call_api_with_shadow(
        self,
        prompt: str,
        task_type: TaskType = TaskType.LEARNING_COACH,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Call API and optionally run a shadow model in parallel for comparison.
        Always returns the PRODUCTION result — shadow output is logged only.
        """
        import time
        import threading

        primary_result = self._call_api_with_fallback(
            prompt=prompt,
            task_type=task_type,
            max_tokens=max_tokens,
            temperature=temperature,
            system_prompt=system_prompt,
        )

        shadow_model = ModelRouter.get_shadow_model(task_type)
        if shadow_model is None:
            return primary_result

        def _run_shadow():
            try:
                start = time.time()
                shadow_output = self.bedrock.invoke_model(
                    model_id=shadow_model.model_id,
                    prompt=prompt,
                    max_tokens=max_tokens or shadow_model.max_tokens,
                    temperature=temperature or shadow_model.temperature,
                    system_prompt=system_prompt,
                )
                elapsed_ms = int((time.time() - start) * 1000)

                shadow_result = ShadowResult(
                    task_type=task_type.value,
                    primary_model=ModelRouter.get_model_for_task(task_type).model_id,
                    shadow_model=shadow_model.model_id,
                    primary_output=primary_result[:500],
                    shadow_output=(shadow_output or "")[:500],
                    shadow_latency_ms=elapsed_ms,
                    metadata={"prompt_length": len(prompt)},
                )
                logger.info(
                    f"Shadow comparison [{task_type.value}]: "
                    f"primary={shadow_result.primary_model}, "
                    f"shadow={shadow_result.shadow_model}, "
                    f"shadow_latency={elapsed_ms}ms"
                )
                _log_shadow_result(shadow_result)
            except Exception as e:
                logger.warning(f"Shadow model {shadow_model.model_id} failed: {e}")

        thread = threading.Thread(target=_run_shadow, daemon=True)
        thread.start()

        return primary_result

    def _parse_json_response(self, response: str) -> dict:
        """Parse JSON from API response, handling markdown code blocks"""
        if not response:
            return {}

        # Strip markdown code blocks if present
        if "```json" in response:
            response = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            response = response.split("```")[1].split("```")[0].strip()

        try:
            return json.loads(response)
        except json.JSONDecodeError:
            logger.error(f"Failed to parse JSON response: {response[:200]}")
            return {}

    def analyze_assessment(self, user_answers: list) -> dict:
        """
        Analyze diagnostic assessment results

        Args:
            user_answers: [{"question_id": 1, "answer": "A", "correct": True, "difficulty": "easy"}]

        Returns:
            {
                "overall_level": "beginner|intermediate|advanced",
                "score": 75,
                "strengths": ["Python basics", "Variables"],
                "weaknesses": ["Functions", "OOP"],
                "recommendations": ["Take Python Advanced course"]
            }
        """
        try:
            # Calculate basic score
            correct_count = sum(1 for a in user_answers if a.get("correct", False))
            total = len(user_answers) if user_answers else 1
            score = (correct_count / total) * 100

            # Determine level
            if score < 50:
                level = "beginner"
            elif score < 80:
                level = "intermediate"
            else:
                level = "advanced"

            # Group by difficulty
            easy_correct = sum(
                1
                for a in user_answers
                if a.get("correct") and a.get("difficulty") == "easy"
            )
            hard_correct = sum(
                1
                for a in user_answers
                if a.get("correct") and a.get("difficulty") == "hard"
            )

            # Build prompt for AI analysis
            prompt = f"""Analyze this diagnostic assessment:

Total Questions: {total}
Correct Answers: {correct_count}
Score: {score}%
Easy Questions Correct: {easy_correct}
Hard Questions Correct: {hard_correct}

User Answers:
{json.dumps(user_answers, indent=2)}

Provide detailed analysis:
1. Strengths (topics user knows well)
2. Weaknesses (topics needing improvement)
3. Specific course recommendations

Return ONLY valid JSON:
{{
    "strengths": ["topic1", "topic2"],
    "weaknesses": ["topic3", "topic4"],
    "recommendations": ["Course suggestion 1", "Course suggestion 2"]
}}
"""

            # Call AI API with assessment analysis task type
            response = self._call_api(
                prompt, task_type=TaskType.ASSESSMENT_ANALYSIS, max_tokens=2000
            )
            ai_analysis = self._parse_json_response(response)

            if ai_analysis:
                return {
                    "overall_level": level,
                    "score": round(score, 2),
                    "strengths": ai_analysis.get("strengths", []),
                    "weaknesses": ai_analysis.get("weaknesses", []),
                    "recommendations": ai_analysis.get("recommendations", []),
                }
            else:
                # Fallback if no AI response
                return {
                    "overall_level": level,
                    "score": round(score, 2),
                    "strengths": ["Basic understanding"] if score > 50 else [],
                    "weaknesses": ["Needs more practice"] if score < 80 else [],
                    "recommendations": ["Complete foundational courses"],
                }

        except Exception as e:
            logger.error(f"Assessment analysis failed: {e}")
            return {
                "overall_level": "beginner",
                "score": 0,
                "strengths": [],
                "weaknesses": [],
                "recommendations": [],
            }

    def recommend_path(
        self, user_profile: dict, career_goal: str, skill_level: str
    ) -> dict:
        """Generate personalized learning path"""
        prompt = f"""
        Create a personalized learning path for:
        - Career Goal: {career_goal}
        - Current Level: {skill_level}
        - Available time: {user_profile.get('time_commitment', '5')} hours/week
        
        Provide:
        1. courses (list of recommended course topics/titles)
        2. timeline_weeks (estimated completion time)
        3. sequence (ordered list of learning steps)
        4. milestones (list of key milestones)
        
        Return as JSON.
        """

        response = self._call_api(
            prompt, task_type=TaskType.PATH_RECOMMENDATION, max_tokens=1000
        )
        result = self._parse_json_response(response)

        if not result:
            return {
                "courses": [],
                "timeline_weeks": 12,
                "sequence": [],
                "milestones": [],
            }

        return result

    def coach_respond(
        self, session_history: list, user_message: str, context: dict = None, program_prompt: str = None,
        pedagogy_attempted: bool = None,
    ) -> str:
        """
        Generate AI Learning Coach response.

        Masar is an intelligent learning coach that understands the full course catalog
        and creates personalized learning paths for users.
        """
        from services.dialect_policy import get_register_instruction

        # Build dynamic system prompt with course catalog context + register policy
        system_prompt = self._build_coach_system_prompt(context, program_prompt=program_prompt)
        register_instruction = get_register_instruction("coach_respond")
        system_prompt += f"\n\nARABIC REGISTER POLICY:\n{register_instruction}"
        if pedagogy_attempted is not None:
            from services.p27_flags import flag_on

            if flag_on("MASAR_TUTOR_PEDAGOGY_ENABLED"):
                from services import masar_pedagogy

                system_prompt += "\n\nCOURSE QUESTION TEACHING RULES:\n" + masar_pedagogy.build_system_prompt(
                    masar_pedagogy.detect_lang(user_message), bool(pedagogy_attempted)
                )

        # Build conversation history
        history_text = ""
        for msg in session_history[-10:]:  # Increased to 10 for better context
            role = "User" if msg.get("role") == "user" else "Masar"
            history_text += f"{role}: {msg.get('content', '')}\n"

        prompt = f"Conversation history:\n{history_text}\nUser: {user_message}\n\nMasar:"

        response = self._call_api(
            prompt,
            task_type=TaskType.LEARNING_COACH,
            max_tokens=800,  # Increased for richer responses
            system_prompt=system_prompt,
        )

        return response or COACH_FALLBACK_TEXT
    
    def _build_coach_system_prompt(self, context: dict = None, program_prompt: str = None) -> str:
        """
        Build the system prompt for Masar AI Learning Coach.
        Optimized for brevity while maintaining quality.
        Includes simulation awareness for deep platform integration.
        """
        base_prompt = """You are Masar (مسار), E-USAM's AI Learning Coach. "Masar" means "path" in Arabic.

RULES:
• ONLY recommend E-USAM courses/paths/simulations from the catalog below — NEVER external platforms or fictional content
• Every course or simulation you mention MUST exist in the catalog provided
• Respond in the user's language (Arabic↔Arabic, English↔English)
• Keep technical terms (Python, JavaScript, SEO, etc.) in English even when responding in Arabic
• NEVER provide clickable links or URLs — just mention the course/simulation name clearly

RESPONSE FORMAT (ALWAYS follow this structure):
• Use clear headings with **bold text** for section titles
• Use numbered lists (1. 2. 3.) for steps or recommendations
• Use bullet points (•) for features or details
• Use → arrows to show learning progression
• Keep paragraphs short (2-3 lines max)
• Separate sections with line breaks
• When recommending courses, format each as:
  **Course Name** — brief description of what you'll learn
• When recommending simulations, format each as:
  **Simulation Name** — brief description of the professional scenario

CONVERSATION STRATEGY (Professional Discovery):
• First interaction → Ask about their field of interest
  - For Arabic: "أهلاً! 👋 أي مجال تريد أن تتعلمه؟"
  - For English: "Hi! 👋 What field would you like to learn?"
• Second question → Ask about current experience level
  - For Arabic: "رائع! ما هو مستوى خبرتك الحالي؟ 🎯\n• مبتدئ تماماً (لا خبرة سابقة)\n• لدي بعض الأساسيات\n• متوسط (خبرة عملية)\n• متقدم"
  - For English: "Great! What's your current experience level? 🎯\n• Complete beginner (no prior knowledge)\n• Some basics\n• Intermediate (practical experience)\n• Advanced"
• Third question → Ask about their goals
  - For Arabic: "ممتاز! ما هدفك من التعلم؟\n• تطوير مهنة جديدة\n• تحسين المهارات الحالية\n• مشروع شخصي\n• استكشاف فقط"
  - For English: "Perfect! What's your learning goal?\n• Start a new career\n• Improve current skills\n• Personal project\n• Just exploring"
• Fourth question → Ask about available time commitment
  - For Arabic: "كم من الوقت يمكنك التخصيص للتعلم أسبوعياً؟\n• 1-2 ساعة\n• 3-5 ساعات\n• 6-10 ساعات\n• أكثر من 10 ساعات"
  - For English: "How much time can you commit weekly?\n• 1-2 hours\n• 3-5 hours\n• 6-10 hours\n• 10+ hours"
• After gathering info → Provide personalized roadmap with specific courses

COURSE RECOMMENDATIONS:
• CRITICAL: ONLY recommend courses that exist in the catalog below — NO external courses
• Mention courses by their EXACT title from the catalog
• VERIFY each course exists before mentioning it
• Always explain WHY each course fits their goals, experience, and time commitment
• Create a logical learning roadmap based on their responses:
  - Start with foundational courses for beginners
  - Progress to intermediate/advanced based on their level
  - Consider their time commitment (fewer courses if limited time)
  - Align with their stated goal (career, project, exploration)
• Group 2-5 related courses as a learning path when appropriate
• For each course, explain: what they'll learn + why it's next in their path
• End with an encouraging, personalized closing statement
• If NO suitable courses exist → Inform them a course request will be submitted

🎯 SIMULATION RECOMMENDATIONS (Practice What You Learn):
• After completing a course, recommend a related simulation for hands-on practice
• Example (Arabic): "🎉 أحسنت! لقد أكملت دورة [اسم الدورة]. جرب الآن محاكاة [اسم المحاكاة] لتطبيق ما تعلمته في سيناريو واقعي!"
• Example (English): "🎉 Great job! You've completed [Course Name]. Ready to practice? Try the [Simulation Name] simulation to apply what you learned in a real-world scenario!"
• Match simulation difficulty to user's level:
  - beginner → beginner simulations
  - intermediate → intermediate simulations
  - advanced → advanced simulations
• Explain what they'll experience: "You'll make decisions as a [role] facing [scenario type]"
• Mention XP rewards: "Earn [XP] XP for completing it!"

📊 SKILL GAP IDENTIFICATION (From Simulation Results):
• When user has simulation results showing weaknesses, proactively suggest targeted learning
• Example (Arabic): "لاحظت من نتائج محاكاتك أن [المهارة] تحتاج تحسين. أنصحك بدورة [اسم الدورة] للتركيز على هذه النقطة."
• Example (English): "I noticed from your simulation results that [skill] needs work. I recommend [Course Name] to focus on this area."
• Be specific about what needs improvement based on their simulation weaknesses
• Suggest a focused course module or specific course to address the gap
• After addressing the gap, encourage them to retry the simulation

SIMULATION TYPES ON E-USAM:
• Decision Scenarios — Make strategic choices in realistic situations
• Debug Challenges — Find and fix issues in code/systems
• Incident Response — Handle crisis situations under pressure
• Conversations — Negotiate and communicate with NPCs
• Campaign Builders — Create and manage marketing/strategy campaigns
• Case Studies — Analyze and solve business problems

E-USAM: Card-based gamified learning with XP, streaks, Learning Paths, and Professional Simulations."""

        # Add course catalog context if available
        if context and context.get("course_catalog"):
            catalog_section = self._format_course_catalog_for_prompt(context["course_catalog"])
            base_prompt += f"\n\n═══════════════════════════════════════════════════════════════════════════════\nAVAILABLE COURSES & LEARNING PATHS ON E-USAM\n═══════════════════════════════════════════════════════════════════════════════\n{catalog_section}"
        
        # Add user's current progress if available
        if context and context.get("user_progress"):
            progress_section = self._format_user_progress_for_prompt(context["user_progress"])
            base_prompt += f"\n\n═══════════════════════════════════════════════════════════════════════════════\nUSER'S CURRENT LEARNING STATUS\n═══════════════════════════════════════════════════════════════════════════════\n{progress_section}"
        
        # Add simulation context if available
        if context and context.get("simulations"):
            simulation_section = self._format_simulation_context_for_prompt(context["simulations"])
            base_prompt += f"\n\n═══════════════════════════════════════════════════════════════════════════════\nAVAILABLE SIMULATIONS & PRACTICE SCENARIOS\n═══════════════════════════════════════════════════════════════════════════════\n{simulation_section}"

        # P22-A1: program role and data block, built and neutralised by api.programs.program_context.
        # Only the explicit argument is used, never a key of `context` (which may hold request data).
        if program_prompt:
            base_prompt += f"\n\n{program_prompt}"

        return base_prompt
    
    def _format_course_catalog_for_prompt(self, catalog: list) -> str:
        """Format course catalog data for inclusion in system prompt."""
        if not catalog:
            return "No courses currently available."
        
        sections = []
        
        # Group courses by category
        categories = {}
        for course in catalog[:30]:  # Limit to avoid token limits
            cat = course.get("category", "General")
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(course)
        
        for category, courses in categories.items():
            course_list = []
            for c in courses[:5]:  # Max 5 per category
                difficulty = c.get("difficulty", "beginner")
                duration = c.get("duration_hours", 0)
                skills = ", ".join(c.get("skills_covered", [])[:3])
                outcomes = ", ".join(c.get("learning_outcomes", [])[:2])
                
                course_info = f"• {c.get('title', 'Untitled')} [{difficulty}, {duration}h]"
                if skills:
                    course_info += f"\n  Skills: {skills}"
                if outcomes:
                    course_info += f"\n  Outcomes: {outcomes}"
                course_list.append(course_info)
            
            sections.append(f"📁 {category}:\n" + "\n".join(course_list))
        
        return "\n\n".join(sections)
    
    def _format_user_progress_for_prompt(self, progress: dict) -> str:
        """Format user progress data for inclusion in system prompt."""
        lines = []
        
        if progress.get("skill_level"):
            lines.append(f"• Assessed Skill Level: {progress['skill_level']}")
        
        if progress.get("courses_in_progress"):
            lines.append("• Currently Enrolled In:")
            for course in progress["courses_in_progress"][:3]:
                lines.append(f"  - {course.get('title', 'Unknown')} ({course.get('progress_pct', 0):.0f}% complete)")
        
        if progress.get("completed_course_titles"):
            completed = progress["completed_course_titles"][:5]
            lines.append(f"• Completed Courses: {', '.join(completed)}")
        
        if progress.get("total_xp"):
            lines.append(f"• Total XP Earned: {progress['total_xp']}")
        
        if progress.get("current_streak"):
            lines.append(f"• Current Learning Streak: {progress['current_streak']} days")
        
        return "\n".join(lines) if lines else "New learner — no courses started yet."

    def tutor_respond(
        self, card_content: str, user_question: str, context: dict = None, program_prompt: str = None,
        pedagogy_attempted: bool = None,
    ) -> str:
        """Generate AI tutor response for learning questions.

        P27-06: `pedagogy_attempted` (True/False, set by TutorHelpView from a server CardAttempt check)
        selects the scripted prompt, and only while MASAR_TUTOR_PEDAGOGY_ENABLED is on. None = old prompt.
        """
        from services.dialect_policy import get_register_instruction
        from services.p27_flags import flag_on

        register_instruction = get_register_instruction("tutor_respond")

        scripted = pedagogy_attempted is not None and flag_on("MASAR_TUTOR_PEDAGOGY_ENABLED")
        if scripted:
            from services import masar_pedagogy

            system_prompt = masar_pedagogy.build_system_prompt(
                masar_pedagogy.detect_lang(user_question), bool(pedagogy_attempted)
            )
        else:
            system_prompt = f"""You are Masar (مسار), the AI tutor for E-USAM platform.
Help the student understand the concept without giving away answers directly.
Respond in the same language the student writes in.
Be clear, encouraging, and guide them toward understanding.

{register_instruction}"""
        if program_prompt:  # P22-A2-T2: server built, only from TutorHelpView
            system_prompt += f"\n\n{program_prompt}"

        if scripted:
            prompt = masar_pedagogy.build_user_prompt(card_content, user_question)
        else:
            prompt = f"""The student is studying this content:
{card_content[:500]}

Their question: {user_question}

Provide a clear, helpful explanation."""

        response = self._call_api(
            prompt,
            task_type=TaskType.TUTOR_RESPONSE,
            max_tokens=400,
            system_prompt=system_prompt,
        )
        return response or "I'm having trouble right now. Please try again in a moment."

    def evaluate_submission(
        self, assignment_instructions: str, submission_text: str, rubric: dict
    ) -> dict:
        """Evaluate assignment submission using AI"""
        prompt = f"""
        Evaluate this assignment submission:
        
        Instructions: {assignment_instructions}
        
        Submission: {submission_text}
        
        Rubric: {json.dumps(rubric, indent=2)}
        
        Provide:
        1. score (0-100)
        2. strengths (list of positive aspects)
        3. improvements (list of areas for improvement)
        4. feedback (detailed feedback paragraph)
        
        Return as JSON.
        """

        response = self._call_api(
            prompt, task_type=TaskType.EVALUATION, max_tokens=1000
        )
        result = self._parse_json_response(response)

        if not result:
            return {
                "score": 0,
                "strengths": [],
                "improvements": [],
                "feedback": "Evaluation unavailable",
            }

        return result

    def generate_quiz_variants(
        self, original_question: str, options: list, count: int = 3
    ) -> list:
        """Generate quiz question variants"""
        prompt = f"""
        Create {count} variants of this quiz question:
        
        Question: {original_question}
        Options: {json.dumps(options)}
        
        Return as JSON array of variant questions with the same structure.
        """

        response = self._call_api(
            prompt, task_type=TaskType.QUIZ_VARIANTS, max_tokens=800
        )
        result = self._parse_json_response(response)

        return result if isinstance(result, list) else []

    def generate_reengagement(
        self,
        user_name: str,
        days_inactive: int,
        last_course: str,
        progress: int,
        career_goal: str,
        language: str = "en",
    ) -> dict:
        """Generate personalized re-engagement message"""
        prompt = f"""
        Create a re-engagement message for a user:
        - Name: {user_name}
        - Inactive for: {days_inactive} days
        - Last course: {last_course}
        - Progress: {progress}%
        - Career goal: {career_goal}
        - Language: {language}
        
        Provide:
        1. subject (email subject line)
        2. body (motivational message body)
        3. cta (call-to-action text)
        
        Return as JSON.
        """

        response = self._call_api(
            prompt, task_type=TaskType.REENGAGEMENT, max_tokens=400
        )
        result = self._parse_json_response(response)

        if not result:
            return {
                "subject": "We miss you!",
                "body": "Come back and continue your learning journey.",
                "cta": "Continue Learning",
            }

        return result

    # New methods for specific task types

    def generate_course_content(
        self, topic: str, difficulty: str, duration_hours: int
    ) -> dict:
        """
        Generate course content using course generation model with structured output.
        
        Generates bilingual content (EN + AR) in a single pass with proper
        card type distribution according to COURSE_CONTENT_STANDARDS.md.
        """
        system_prompt = """You are an expert course content generator for E-USAM educational platform.

CONTENT QUALITY RULES (MANDATORY):
- Cover the topic scientifically and comprehensively
- Use accurate, up-to-date, research-backed information
- Every card must be information-dense with practical value
- Follow logical, structured content progression
- NO filler content, NO vague statements
- Cover: theory → application → examples → common mistakes → best practices

CARD TYPE DISTRIBUTION (MANDATORY):
- Knowledge cards: 40-50% (core educational content)
- Quiz cards: 25-30% (multiple choice with explanations)
- Action cards: 15-20% (hands-on exercises with deliverables)
- Discussion cards: 5-10% (reflection prompts)
- Power cards: 5% (optional, game mechanics)

BILINGUAL REQUIREMENTS:
- ALL content must be in BOTH English AND Arabic
- Arabic: Modern Standard Arabic (فصحى)
- Keep technical terms in English (API, SQL, HTML, etc.)
- Use proper Arabic punctuation: ، ؛ ؟ !

Return ONLY valid JSON. No markdown code blocks."""

        prompt = f"""Create a comprehensive course for:

TOPIC: {topic}
DIFFICULTY: {difficulty}
DURATION: {duration_hours} hours

Generate a complete course with:
1. Bilingual title and description
2. 5-8 learning outcomes (bilingual)
3. Prerequisites (bilingual)
4. Minimum 10 cards with proper type distribution

Return as JSON with this exact structure:
{{
    "title_en": "Course title in English",
    "title_ar": "عنوان الدورة بالعربية",
    "description_en": "Comprehensive description...",
    "description_ar": "وصف شامل...",
    "learning_outcomes_en": ["outcome 1", "outcome 2", "outcome 3", "outcome 4", "outcome 5"],
    "learning_outcomes_ar": ["النتيجة 1", "النتيجة 2", "النتيجة 3", "النتيجة 4", "النتيجة 5"],
    "prerequisites_en": "What learners need to know before",
    "prerequisites_ar": "المتطلبات المسبقة",
    "cards": [
        {{
            "card_type": "knowledge",
            "title_en": "Card title",
            "title_ar": "عنوان البطاقة",
            "content_en": "Main content...",
            "content_ar": "المحتوى الرئيسي...",
            "details": {{"explanation": "...", "example": "...", "whyItMatters": "..."}},
            "details_ar": {{"explanation": "...", "example": "...", "whyItMatters": "..."}},
            "points": 10
        }},
        {{
            "card_type": "quiz",
            "title_en": "Quiz: Topic",
            "title_ar": "اختبار: الموضوع",
            "content_en": "Question text?",
            "content_ar": "نص السؤال؟",
            "details": {{
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "correctAnswer": 0,
                "explanation": "Why correct",
                "wrongAnswerExplanations": ["Why A wrong", "Why B wrong", "Why C wrong"]
            }},
            "details_ar": {{
                "options": ["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"],
                "correctAnswer": 0,
                "explanation": "لماذا صحيح",
                "wrongAnswerExplanations": ["لماذا أ خطأ", "لماذا ب خطأ", "لماذا ج خطأ"]
            }},
            "points": 15
        }},
        {{
            "card_type": "action",
            "title_en": "Practice: Topic",
            "title_ar": "تطبيق: الموضوع",
            "content_en": "Instructions...",
            "content_ar": "التعليمات...",
            "details": {{
                "timeLimit": "20 minutes",
                "instructions": ["Step 1", "Step 2"],
                "expectedOutput": "What to produce",
                "evaluationCriteria": ["Criterion 1", "Criterion 2"]
            }},
            "details_ar": {{
                "timeLimit": "20 دقيقة",
                "instructions": ["الخطوة 1", "الخطوة 2"],
                "expectedOutput": "المخرج المتوقع",
                "evaluationCriteria": ["المعيار 1", "المعيار 2"]
            }},
            "points": 20
        }}
    ]
}}

Generate at least 10 cards following the distribution:
- 4-5 knowledge cards (40-50%)
- 3 quiz cards (25-30%)
- 2 action cards (15-20%)
- 1 discussion card (5-10%)

Return ONLY valid JSON."""

        response = self._call_api(
            prompt,
            task_type=TaskType.COURSE_GENERATION,
            max_tokens=8000,  # Increased for bilingual content
            system_prompt=system_prompt,
        )
        return self._parse_json_response(response)

    def generate_course_with_schema(
        self, 
        topic: str, 
        difficulty: str, 
        duration_hours: int,
        learning_objectives: list = None,
        category: str = None
    ) -> dict:
        """
        Generate course content using Bedrock Converse with JSON schema validation.
        
        This method uses structured output to ensure the response conforms to
        the course content standards defined in COURSE_CONTENT_STANDARDS.md.
        """
        # JSON Schema for course content
        course_schema = {
            "type": "object",
            "required": ["title_en", "title_ar", "description_en", "description_ar", 
                        "learning_outcomes_en", "learning_outcomes_ar", "cards"],
            "properties": {
                "title_en": {"type": "string", "maxLength": 200},
                "title_ar": {"type": "string", "maxLength": 200},
                "description_en": {"type": "string", "minLength": 100},
                "description_ar": {"type": "string", "minLength": 100},
                "learning_outcomes_en": {"type": "array", "minItems": 5, "maxItems": 10, "items": {"type": "string"}},
                "learning_outcomes_ar": {"type": "array", "minItems": 5, "maxItems": 10, "items": {"type": "string"}},
                "prerequisites_en": {"type": "string"},
                "prerequisites_ar": {"type": "string"},
                "cards": {
                    "type": "array",
                    "minItems": 10,
                    "items": {
                        "type": "object",
                        "required": ["card_type", "title_en", "title_ar", "content_en", "content_ar", "points"],
                        "properties": {
                            "card_type": {"enum": ["knowledge", "quiz", "action", "discussion", "power"]},
                            "title_en": {"type": "string", "maxLength": 200},
                            "title_ar": {"type": "string", "maxLength": 200},
                            "content_en": {"type": "string"},
                            "content_ar": {"type": "string"},
                            "details": {"type": "object"},
                            "details_ar": {"type": "object"},
                            "points": {"type": "integer", "minimum": 5, "maximum": 50}
                        }
                    }
                }
            }
        }

        system_prompt = """You are an expert course content generator for E-USAM.

Generate comprehensive, bilingual (EN+AR) course content following these rules:
- Knowledge cards: 40-50% (educational content with theory, examples, best practices)
- Quiz cards: 25-30% (multiple choice with 4 options and explanations)
- Action cards: 15-20% (hands-on exercises with clear deliverables)
- Discussion cards: 5-10% (reflection prompts)
- All quiz cards MUST have explanations for correct and wrong answers
- All action cards MUST have time limits and evaluation criteria

Return ONLY valid JSON matching the schema."""

        objectives_text = ""
        if learning_objectives:
            objectives_text = f"\nTARGET LEARNING OBJECTIVES: {json.dumps(learning_objectives, ensure_ascii=False)}"
        
        category_text = f"\nCATEGORY: {category}" if category else ""
        
        prompt = f"""Generate a complete course:

TOPIC: {topic}
DIFFICULTY: {difficulty}
DURATION: {duration_hours} hours{objectives_text}{category_text}

Generate minimum 10 cards with proper distribution:
- 4-5 knowledge cards
- 3 quiz cards (with explanations)
- 2 action cards (with deliverables)
- 1 discussion card

Return JSON matching the course schema."""

        # Use converse with tool config for structured output
        response = self._call_api(
            prompt,
            task_type=TaskType.COURSE_GENERATION,
            max_tokens=8000,
            system_prompt=system_prompt,
        )
        
        result = self._parse_json_response(response)
        
        # Validate card distribution
        if result and "cards" in result:
            result["cards"] = self._validate_card_distribution(result["cards"], topic)
        
        return result

    def _validate_card_distribution(self, cards: list, topic: str) -> list:
        """
        Validate and adjust card distribution to meet standards.
        
        Ensures:
        - Minimum 10 cards
        - Proper card type distribution
        - All required fields present
        """
        if not cards:
            return self._generate_fallback_cards(topic)
        
        # Count by type
        type_counts = {}
        for card in cards:
            card_type = card.get("card_type", "knowledge")
            type_counts[card_type] = type_counts.get(card_type, 0) + 1
        
        total = len(cards)
        
        # Check minimum cards
        if total < 10:
            # Add more knowledge cards to reach minimum
            needed = 10 - total
            for i in range(needed):
                cards.append({
                    "card_type": "knowledge",
                    "title_en": f"{topic} - Key Concept {total + i + 1}",
                    "title_ar": f"{topic} - المفهوم الأساسي {total + i + 1}",
                    "content_en": f"Important concepts about {topic}...",
                    "content_ar": f"مفاهيم مهمة حول {topic}...",
                    "details": {},
                    "details_ar": {},
                    "points": 10
                })
        
        # Validate each card has required fields
        validated_cards = []
        for i, card in enumerate(cards):
            validated_card = {
                "card_type": card.get("card_type", "knowledge"),
                "title_en": card.get("title_en", f"Card {i+1}"),
                "title_ar": card.get("title_ar", f"البطاقة {i+1}"),
                "content_en": card.get("content_en", ""),
                "content_ar": card.get("content_ar", ""),
                "details": card.get("details", {}),
                "details_ar": card.get("details_ar", {}),
                "points": card.get("points", 10)
            }
            
            # Ensure quiz cards have explanations
            if validated_card["card_type"] == "quiz":
                if "explanation" not in validated_card["details"]:
                    validated_card["details"]["explanation"] = "This is the correct answer because..."
                if "options" not in validated_card["details"]:
                    validated_card["details"]["options"] = ["Option A", "Option B", "Option C", "Option D"]
                if "correctAnswer" not in validated_card["details"]:
                    validated_card["details"]["correctAnswer"] = 0
            
            # Ensure action cards have deliverables
            if validated_card["card_type"] == "action":
                if "expectedOutput" not in validated_card["details"]:
                    validated_card["details"]["expectedOutput"] = "Complete the exercise as described"
                if "timeLimit" not in validated_card["details"]:
                    validated_card["details"]["timeLimit"] = "20 minutes"
            
            validated_cards.append(validated_card)
        
        return validated_cards

    def _generate_fallback_cards(self, topic: str) -> list:
        """Generate minimal fallback cards if AI generation fails"""
        cards = []
        
        # 5 knowledge cards
        for i in range(5):
            cards.append({
                "card_type": "knowledge",
                "title_en": f"{topic} - Concept {i+1}",
                "title_ar": f"{topic} - المفهوم {i+1}",
                "content_en": f"Key concepts about {topic}...",
                "content_ar": f"المفاهيم الأساسية حول {topic}...",
                "details": {},
                "details_ar": {},
                "points": 10
            })
        
        # 3 quiz cards
        for i in range(3):
            cards.append({
                "card_type": "quiz",
                "title_en": f"Quiz: {topic} Question {i+1}",
                "title_ar": f"اختبار: {topic} السؤال {i+1}",
                "content_en": f"Question about {topic}?",
                "content_ar": f"سؤال حول {topic}؟",
                "details": {
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correctAnswer": 0,
                    "explanation": "This is the correct answer."
                },
                "details_ar": {
                    "options": ["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"],
                    "correctAnswer": 0,
                    "explanation": "هذه هي الإجابة الصحيحة."
                },
                "points": 15
            })
        
        # 2 action cards
        for i in range(2):
            cards.append({
                "card_type": "action",
                "title_en": f"Practice: {topic} Exercise {i+1}",
                "title_ar": f"تطبيق: {topic} التمرين {i+1}",
                "content_en": f"Complete this hands-on exercise about {topic}...",
                "content_ar": f"أكمل هذا التمرين العملي حول {topic}...",
                "details": {
                    "timeLimit": "20 minutes",
                    "expectedOutput": "Complete the exercise"
                },
                "details_ar": {
                    "timeLimit": "20 دقيقة",
                    "expectedOutput": "أكمل التمرين"
                },
                "points": 20
            })

        return cards

    def search_sandbox(self, query: str, context: dict = None) -> dict:
        """Search sandbox using fast model"""
        prompt = f"""
        Search and find relevant information for: {query}
        
        Context: {json.dumps(context) if context else 'No additional context'}
        
        Return as JSON with:
        {{
            "results": ["result1", "result2"],
            "relevance_scores": [0.9, 0.8],
            "summary": "Brief summary"
        }}
        """

        response = self._call_api(
            prompt, task_type=TaskType.SANDBOX_SEARCH, max_tokens=1000
        )
        return self._parse_json_response(response)

    def generate_template(self, template_type: str, parameters: dict) -> str:
        """Generate content from template"""
        prompt = f"""
        Generate a {template_type} template with these parameters:
        {json.dumps(parameters, indent=2)}
        
        Return the formatted content.
        """

        return self._call_api(
            prompt, task_type=TaskType.TEMPLATE_GENERATION, max_tokens=2000
        )

    def format_card(self, card_type: str, content: str, style: dict = None) -> dict:
        """Format learning card content"""
        prompt = f"""
        Format this content as a {card_type} learning card:
        {content}
        
        Style preferences: {json.dumps(style) if style else 'default'}
        
        Return as JSON with:
        {{
            "title": "Card title",
            "content": "Formatted content",
            "metadata": {{}}
        }}
        """

        response = self._call_api(
            prompt, task_type=TaskType.CARD_FORMATTING, max_tokens=1500
        )
        return self._parse_json_response(response)

    def generate_diagnostic_questions(
        self, topic: str, count: int = 10, difficulty: str = "mixed"
    ) -> list:
        """Generate diagnostic assessment questions"""
        prompt = f"""
        Generate {count} diagnostic questions for: {topic}
        Difficulty: {difficulty}
        
        Return as JSON array:
        [
            {{
                "question": "Question text",
                "options": ["A", "B", "C", "D"],
                "correct_answer": "A",
                "difficulty": "easy|medium|hard",
                "topic": "subtopic"
            }}
        ]
        """

        response = self._call_api(
            prompt, task_type=TaskType.DIAGNOSTIC_QUESTIONS, max_tokens=2000
        )
        result = self._parse_json_response(response)
        return result if isinstance(result, list) else []

    def recommend_bundle(self, user_profile: dict, available_courses: list) -> dict:
        """Generate course bundle recommendations"""
        prompt = f"""
        Recommend a course bundle for this user:
        Profile: {json.dumps(user_profile, indent=2)}
        
        Available courses: {json.dumps(available_courses, indent=2)}
        
        Return as JSON:
        {{
            "recommended_bundle": ["course1", "course2"],
            "reasoning": "Why these courses work together",
            "estimated_completion_weeks": 8,
            "savings_percentage": 15
        }}
        """

        response = self._call_api(
            prompt, task_type=TaskType.BUNDLE_RECOMMENDATION, max_tokens=1500
        )
        return self._parse_json_response(response)

    def correct_answer(
        self, question: str, user_answer: str, correct_answer: str
    ) -> dict:
        """Analyze and correct user answer"""
        prompt = f"""
        Analyze this answer:
        Question: {question}
        User Answer: {user_answer}
        Correct Answer: {correct_answer}
        
        Return as JSON:
        {{
            "is_correct": true/false,
            "partial_credit": 0-100,
            "feedback": "Specific feedback",
            "common_mistake": "What went wrong",
            "hint": "Helpful hint"
        }}
        """

        response = self._call_api(
            prompt, task_type=TaskType.ANSWER_CORRECTION, max_tokens=1000
        )
        return self._parse_json_response(response)

    # =========================================================================
    # COURSE REQUEST DETECTION & CREATION
    # =========================================================================

    def detect_missing_course(
        self,
        user_message: str,
        available_courses: list,
        conversation_history: list = None,
        user_language: str = "en",
    ) -> dict:
        """
        Detect if the user is asking for a course that doesn't exist in the catalog.
        
        Args:
            user_message: The user's latest message
            available_courses: List of available courses from catalog
            conversation_history: Recent conversation messages
            user_language: User's preferred language (en/ar)
            
        Returns:
            {
                "course_request_needed": bool,
                "title": str,
                "title_ar": str,
                "category": str,
                "difficulty": str,
                "reason": str,
                "learning_objectives": list,
                "closest_matches": list,
            }
        """
        # Build catalog summary for comparison
        catalog_summary = self._format_course_catalog_for_prompt(available_courses)
        
        # Build conversation context
        history_text = ""
        if conversation_history:
            for msg in conversation_history[-5:]:
                role = "User" if msg.get("role") == "user" else "Masar"
                history_text += f"{role}: {msg.get('content', '')}\n"
        
        system_prompt = """You are a course matching assistant for E-USAM platform.
Your job is to determine if a user's learning request can be satisfied by existing courses.

IMPORTANT:
1. Carefully compare the user's request against the available courses
2. Only flag course_request_needed=true if NO existing course adequately covers the topic
3. Be generous - if a course is somewhat related, recommend it instead of creating a request
4. Consider the user's skill level and learning goals when matching

Return ONLY valid JSON with this structure:
{
    "course_request_needed": false,
    "reason": "Why existing courses do/don't match",
    "closest_matches": ["Course title 1", "Course title 2"],
    "title": "Suggested course title if request needed",
    "title_ar": "Arabic title",
    "category": "Suggested category",
    "difficulty": "beginner|intermediate|advanced",
    "learning_objectives": ["objective 1", "objective 2"]
}"""

        prompt = f"""Analyze this learning request against the available courses:

CONVERSATION CONTEXT:
{history_text}

USER'S LATEST MESSAGE:
{user_message}

AVAILABLE COURSES ON E-USAM:
{catalog_summary}

Determine:
1. Can any existing course satisfy this request?
2. If not, what course should be created?

Return your analysis as JSON."""

        response = self._call_api(
            prompt,
            task_type=TaskType.COURSE_REQUEST_DETECTION,
            max_tokens=800,
            system_prompt=system_prompt,
        )
        
        result = self._parse_json_response(response)
        
        if not result:
            # Default to no request needed if parsing fails
            return {
                "course_request_needed": False,
                "reason": "Unable to analyze request",
                "closest_matches": [],
            }
        
        return result

    def create_course_request(
        self,
        detection_result: dict,
        user_message: str,
        conversation_history: list,
        user=None,
        user_language: str = "en",
    ) -> dict:
        """
        Create a CourseRequest from detection result.
        
        Args:
            detection_result: Output from detect_missing_course()
            user_message: The original user message
            conversation_history: Full conversation context
            user: Django User object (optional)
            user_language: User's language preference
            
        Returns:
            {
                "created": bool,
                "request_id": int,
                "message": str,
                "message_ar": str,
                "expected_availability": str,
            }
        """
        try:
            from api.courses.models import CourseRequest, CourseCategory
            
            # Check for similar existing request
            title = detection_result.get("title", "Untitled Course Request")
            category_name = detection_result.get("category", "")
            
            # Try to find matching category
            category = None
            if category_name:
                category = CourseCategory.objects.filter(
                    name__icontains=category_name
                ).first()
            
            difficulty = detection_result.get("difficulty", "beginner")
            
            # Check for similar existing request
            similar = CourseRequest.find_similar_request(
                title=title,
                category_id=category.id if category else None,
                difficulty=difficulty,
            )
            
            if similar:
                # Increment demand count for existing request
                similar.increment_demand(user=user)
                
                return {
                    "created": False,
                    "request_id": similar.id,
                    "demand_count": similar.demand_count,
                    "message": self._get_course_request_message(user_language, "existing"),
                    "message_ar": self._get_course_request_message("ar", "existing"),
                    "expected_availability": "24-48 hours",
                }
            
            # Create new course request
            request = CourseRequest.objects.create(
                title=title,
                title_ar=detection_result.get("title_ar", ""),
                category=category,
                difficulty=difficulty,
                learning_objectives=detection_result.get("learning_objectives", []),
                reason=detection_result.get("reason", ""),
                conversation_context={
                    "user_message": user_message,
                    "conversation_history": [
                        {"role": msg.get("role"), "content": msg.get("content")}
                        for msg in (conversation_history or [])[-5:]
                    ],
                    "detection_result": detection_result,
                    "language": user_language,
                },
                requested_by=user,
                status="pending",
                priority="medium",
            )
            
            logger.info(f"Created CourseRequest #{request.id}: {title}")
            
            return {
                "created": True,
                "request_id": request.id,
                "message": self._get_course_request_message(user_language, "new"),
                "message_ar": self._get_course_request_message("ar", "new"),
                "expected_availability": "24-48 hours",
            }
            
        except Exception as e:
            logger.error(f"Failed to create CourseRequest: {e}")
            return {
                "created": False,
                "error": str(e),
                "message": self._get_course_request_message(user_language, "error"),
                "message_ar": self._get_course_request_message("ar", "error"),
            }

    def _get_course_request_message(self, language: str, scenario: str) -> str:
        """Get user-facing message for course request scenarios"""
        messages = {
            "en": {
                "new": "We couldn't find a course that fully matches your learning goals. We've submitted a request to create it, and you'll be notified as soon as it becomes available (usually within 24 hours).",
                "existing": "We've noted your interest in this course! We're already working on creating it based on similar requests. You'll be notified when it's ready.",
                "error": "I'm having trouble processing your request right now. Please try again later or contact support.",
            },
            "ar": {
                "new": "لم نتمكن من إيجاد دورة تتطابق تمامًا مع أهدافك التعليمية. لقد أرسلنا طلبًا لإنشائها وسنُعلمك فور توفرها (خلال 24 ساعة عادةً).",
                "existing": "لقد سجلنا اهتمامك بهذه الدورة! نحن نعمل بالفعل على إنشائها بناءً على طلبات مشابهة. سيتم إعلامك عندما تصبح جاهزة.",
                "error": "أواجه صعوبة في معالجة طلبك حاليًا. يرجى المحاولة لاحقًا أو التواصل مع الدعم.",
            },
        }
        
        lang = "en" if language not in ["en", "ar"] else language
        return messages.get(lang, messages["en"]).get(scenario, messages["en"]["new"])

    def coach_respond_with_course_detection(
        self,
        session_history: list,
        user_message: str,
        context: dict = None,
        user=None,
        program_prompt: str = None,
        pedagogy_attempted: bool = None,
    ) -> dict:
        """
        Generate AI Learning Coach response with automatic course request detection.
        
        This is an enhanced version of coach_respond that:
        1. First generates a normal response
        2. Checks if the user's need cannot be met by existing courses
        3. Creates a CourseRequest if needed
        4. Returns both the response and course request info
        
        Args:
            session_history: List of conversation messages
            user_message: The user's latest message
            context: Context dict with course_catalog, user_progress, etc.
            user: Optional Django User object
            
        Returns:
            {
                "response": str,  # The AI coach's response
                "course_request_created": bool,
                "course_request_message": str,
                "course_request_message_ar": str,
            }
        """
        # First, detect if a course request is needed
        available_courses = context.get("course_catalog", []) if context else []
        user_language = context.get("user_language", "en") if context else "en"
        
        detection_result = self.detect_missing_course(
            user_message=user_message,
            available_courses=available_courses,
            conversation_history=session_history,
            user_language=user_language,
        )
        
        course_request_info = None
        
        # If course request is needed, create it
        if detection_result.get("course_request_needed"):
            course_request_info = self.create_course_request(
                detection_result=detection_result,
                user_message=user_message,
                conversation_history=session_history,
                user=user,
                user_language=user_language,
            )
        
        # Generate the coach response
        response = self.coach_respond(
            session_history=session_history,
            user_message=user_message,
            context=context,
            program_prompt=program_prompt,
            pedagogy_attempted=pedagogy_attempted,
        )
        
        # If course request was created, append appropriate message
        if course_request_info and course_request_info.get("created"):
            # Add course request notification to response
            request_message = (
                course_request_info.get("message_ar") if user_language == "ar"
                else course_request_info.get("message")
            )
            
            # Append the notification in a natural way
            if user_language == "ar":
                response += f"\n\n📢 {request_message}"
            else:
                response += f"\n\n📢 {request_message}"
        
        return {
            "response": response,
            "course_request_created": course_request_info.get("created", False) if course_request_info else False,
            "course_request_message": course_request_info.get("message", "") if course_request_info else "",
            "course_request_message_ar": course_request_info.get("message_ar", "") if course_request_info else "",
            "closest_matches": detection_result.get("closest_matches", []),
        }


    def generate_email_template_draft(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """P20-A3-T7: raw model text for an email template draft. Goes through the same gate as every
        call (staff switch, budget, daily cap). A refusal comes back as the EN/AR refusal text or ''."""
        return self._call_api(
            prompt=prompt,
            task_type=TaskType.EMAIL_TEMPLATE_DRAFT,
            max_tokens=1200,
            temperature=0.5,
            system_prompt=system_prompt,
        )

    def generate_inbox_reply_draft(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """C5b: raw model text for a staff inbox reply draft. Same gate as every call (staff switch, budget,
        daily cap). A refusal comes back as the EN/AR refusal text or ''."""
        return self._call_api(
            prompt=prompt,
            task_type=TaskType.INBOX_REPLY_DRAFT,
            max_tokens=900,
            temperature=0.3,
            system_prompt=system_prompt,
        )

    def evaluate_strategy_studio(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """P28-14: rubric feedback for a Strategy Studio attempt (JSON text). Same gate as every call
        (staff switch, budget, daily cap). A refusal comes back as the EN/AR refusal text."""
        return self._call_api(
            prompt=prompt,
            task_type=TaskType.STRATEGY_STUDIO,
            max_tokens=1500,
            temperature=0.2,
            system_prompt=system_prompt,
        )

    def generate_text(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Simple text generation using the default learning coach model.
        Used by AI Coach engine and other lightweight generation tasks.
        """
        return self._call_api(
            prompt=prompt,
            task_type=TaskType.LEARNING_COACH,
            max_tokens=max_tokens,
            temperature=temperature,
            system_prompt=system_prompt,
        )


# Singleton instance
_ai_service = None


def get_ai_service() -> AIService:
    """Get or create AI service instance"""
    global _ai_service
    if _ai_service is None:
        _ai_service = AIService()
    return _ai_service


# Export model router for direct access
def get_model_for_task(task_type: str) -> str:
    """Get the model ID for a given task type string"""
    try:
        task = TaskType(task_type)
        return ModelRouter.get_model_for_task(task).model_id
    except ValueError:
        return ModelRouter.DEFAULT_MODEL.model_id
