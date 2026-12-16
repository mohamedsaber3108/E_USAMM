"""
Quality Assurance Service - Course Quality Scoring and Validation.

Calculates quality scores for AI-generated courses based on:
- Completeness (40 points)
- Card type balance (30 points)
- Bilingual content (30 points)

Minimum score for approval: 70/100
"""

import logging
import math
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from django.db.models import Count

logger = logging.getLogger(__name__)


# Card type distribution targets (from COURSE_CONTENT_STANDARDS.md)
CARD_DISTRIBUTION_TARGETS = {
    "knowledge": {"min": 0.40, "target": 0.45, "max": 0.60},
    "quiz": {"min": 0.20, "target": 0.275, "max": 0.35},
    "action": {"min": 0.10, "target": 0.175, "max": 0.25},
    "discussion": {"min": 0.05, "target": 0.075, "max": 0.15},
    "power": {"min": 0.00, "target": 0.05, "max": 0.10},
}

# Minimum cards per course
MIN_CARDS = 10

# Publish gate floor: "minimum 35, not a fixed target" (ADR-P16-001).
PUBLISH_MIN_CARDS_FLOOR = 35

# Minimum quality score for approval
MIN_QUALITY_SCORE = 70


@dataclass
class QualityScore:
    """Quality score result with breakdown"""
    total: int
    completeness: int
    balance: int
    translations: int
    details: Dict[str, Any]
    passed: bool
    recommendations: List[str]


class QualityAssuranceService:
    """
    Service for calculating and validating course quality scores.
    
    Scoring breakdown:
    - Completeness: 0-40 points
    - Balance: 0-30 points
    - Translations: 0-30 points
    
    Total: 0-100 points
    Minimum for approval: 70 points
    """
    
    def _load_domain_standard(self, course) -> dict:
        """
        Load QualityStandard for the course's domain via knowledge_service.
        Falls back to module-level globals if no standard exists.
        """
        domain = getattr(course, "domain", None)
        if not domain and hasattr(course, "category") and course.category:
            domain = getattr(course.category, "domain", None)

        if not domain:
            return None

        try:
            from services.knowledge_service import get_knowledge_service
            ks = get_knowledge_service()
            standard = ks.get_quality_standard(domain)
            if standard:
                return standard
        except Exception as e:
            logger.warning(f"Failed to load domain standard: {e}")

        return None

    def calculate_quality_score(self, course) -> QualityScore:
        """
        Calculate the quality score for a course.

        Loads per-domain QualityStandard if available; otherwise falls back to
        module-level constants.

        Args:
            course: Course model instance

        Returns:
            QualityScore with total score and breakdown
        """
        # Load domain-specific standards (or None to use globals)
        standard = self._load_domain_standard(course)

        # Resolve effective thresholds
        effective_min_cards = (
            standard["min_cards_per_course"] if standard else MIN_CARDS
        )
        effective_min_score = (
            standard["min_quality_score"] if standard else MIN_QUALITY_SCORE
        )
        effective_distribution = (
            self._normalize_distribution(standard["card_distribution"])
            if standard and standard.get("card_distribution")
            else CARD_DISTRIBUTION_TARGETS
        )

        details = {}
        recommendations = []

        # Calculate each component (pass effective config)
        completeness_score, completeness_details = self._calculate_completeness(
            course, min_cards=effective_min_cards
        )
        balance_score, balance_details = self._calculate_balance(
            course, distribution_targets=effective_distribution
        )
        translation_score, translation_details = self._calculate_translations(course)

        # Combine details
        details["completeness"] = completeness_details
        details["balance"] = balance_details
        details["translations"] = translation_details
        details["domain_standard_used"] = standard is not None

        # Calculate total
        total = completeness_score + balance_score + translation_score

        # Generate recommendations
        recommendations = self._generate_recommendations(
            completeness_details, balance_details, translation_details
        )

        # Determine if passed using domain-specific threshold
        passed = total >= effective_min_score

        return QualityScore(
            total=total,
            completeness=completeness_score,
            balance=balance_score,
            translations=translation_score,
            details=details,
            passed=passed,
            recommendations=recommendations,
        )

    @staticmethod
    def _normalize_distribution(card_dist: dict) -> dict:
        """
        Convert QualityStandard.card_distribution (integer percentages like
        {'knowledge': 45, 'quiz': 30}) into the fraction-based format used
        internally ({'knowledge': {'min': 0.35, 'target': 0.45, 'max': 0.55}}).
        """
        if not card_dist:
            return CARD_DISTRIBUTION_TARGETS

        normalized = {}
        for card_type, value in card_dist.items():
            if isinstance(value, dict):
                normalized[card_type] = value
            else:
                pct = value / 100.0 if value > 1 else value
                normalized[card_type] = {
                    "min": max(0, pct - 0.10),
                    "target": pct,
                    "max": min(1.0, pct + 0.10),
                }

        # Fill in any missing types from defaults
        for card_type, default in CARD_DISTRIBUTION_TARGETS.items():
            if card_type not in normalized:
                normalized[card_type] = default

        return normalized
    
    def _calculate_completeness(self, course, min_cards: int = None) -> tuple:
        """
        Calculate completeness score (0-40 points).

        Breakdown:
        - Has title (5 pts)
        - Has description (5 pts)
        - Has learning outcomes (10 pts)
        - Has prerequisites (5 pts)
        - Minimum cards met (10 pts)
        - All cards have content (5 pts)
        """
        effective_min_cards = min_cards if min_cards is not None else MIN_CARDS

        score = 0
        details = {
            "has_title": False,
            "has_description": False,
            "has_learning_outcomes": False,
            "has_prerequisites": False,
            "min_cards": False,
            "all_cards_have_content": False,
            "min_cards_required": effective_min_cards,
        }

        # Check title (5 pts)
        if course.title and len(course.title.strip()) > 0:
            score += 5
            details["has_title"] = True

        # Check description (5 pts)
        if course.description and len(course.description.strip()) > 50:
            score += 5
            details["has_description"] = True

        # Check learning outcomes (10 pts)
        outcomes = course.learning_outcomes or course.what_you_learn or []
        if outcomes and len(outcomes) >= 5:
            score += 10
            details["has_learning_outcomes"] = True
        elif outcomes and len(outcomes) >= 3:
            score += 5  # Partial credit

        # Check prerequisites (5 pts)
        if course.prerequisites and len(course.prerequisites.strip()) > 0:
            score += 5
            details["has_prerequisites"] = True
        elif course.difficulty == "beginner":
            score += 5
            details["has_prerequisites"] = True

        # Check minimum cards (10 pts)
        cards = course.cards.filter(is_active=True)
        card_count = cards.count()
        if card_count >= effective_min_cards:
            score += 10
            details["min_cards"] = True
        elif card_count >= effective_min_cards * 0.5:
            score += 5  # Partial credit

        # Check all cards have content (5 pts)
        if card_count > 0:
            cards_with_content = cards.exclude(content="").exclude(content__isnull=True).count()
            if cards_with_content == card_count:
                score += 5
                details["all_cards_have_content"] = True
            elif cards_with_content >= card_count * 0.8:
                score += 3  # Partial credit

        return score, details
    
    def _calculate_balance(self, course, distribution_targets: dict = None) -> tuple:
        """
        Calculate card type balance score (0-30 points).

        Uses per-domain distribution_targets if provided, else module globals.
        """
        targets_map = distribution_targets or CARD_DISTRIBUTION_TARGETS

        score = 0
        details = {
            "card_counts": {},
            "card_percentages": {},
            "balance_scores": {},
        }

        # Get card counts by type
        cards = course.cards.filter(is_active=True)
        total_cards = cards.count()

        if total_cards == 0:
            return 0, details

        # Count by type
        card_counts = {}
        for card_type in ["knowledge", "quiz", "action", "discussion", "power"]:
            count = cards.filter(card_type=card_type).count()
            card_counts[card_type] = count
            percentage = (count / total_cards) * 100 if total_cards > 0 else 0
            details["card_counts"][card_type] = count
            details["card_percentages"][card_type] = round(percentage, 1)

        # Score each card type
        for card_type, targets in targets_map.items():
            actual_pct = card_counts.get(card_type, 0) / total_cards if total_cards > 0 else 0

            # Check if within range
            if targets["min"] <= actual_pct <= targets["max"]:
                if card_type == "knowledge":
                    score += 10
                    details["balance_scores"][card_type] = 10
                elif card_type == "quiz":
                    score += 10
                    details["balance_scores"][card_type] = 10
                elif card_type == "action":
                    score += 5
                    details["balance_scores"][card_type] = 5
                elif card_type == "discussion":
                    score += 5
                    details["balance_scores"][card_type] = 5
                elif card_type == "power":
                    details["balance_scores"][card_type] = 0
            else:
                distance = abs(actual_pct - targets["target"])
                max_points = 10 if card_type in ["knowledge", "quiz"] else 5
                partial = max(0, max_points - int(distance * 20))
                if card_type != "power":
                    score += partial
                details["balance_scores"][card_type] = partial

        return score, details
    
    def _calculate_translations(self, course) -> tuple:
        """
        Calculate bilingual content score (0-30 points).
        
        Breakdown:
        - All fields bilingual (15 pts)
        - Arabic quality check (15 pts)
        """
        score = 0
        details = {
            "title_bilingual": False,
            "description_bilingual": False,
            "outcomes_bilingual": False,
            "cards_bilingual": 0,
            "total_cards": 0,
            "arabic_quality_score": 0,
        }
        
        # Check course-level fields (10 pts)
        bilingual_fields_count = 0
        
        if course.title_ar and len(course.title_ar.strip()) > 0:
            details["title_bilingual"] = True
            bilingual_fields_count += 1
        
        if course.description_ar and len(course.description_ar.strip()) > 0:
            details["description_bilingual"] = True
            bilingual_fields_count += 1
        
        outcomes_ar = course.what_you_learn_ar or []
        outcomes_en = course.what_you_learn or course.learning_outcomes or []
        if outcomes_ar and len(outcomes_ar) >= len(outcomes_en) * 0.8:
            details["outcomes_bilingual"] = True
            bilingual_fields_count += 1
        
        # Score for bilingual fields (up to 10 pts)
        score += min(10, bilingual_fields_count * 3.5)
        
        # Check cards bilingual (5 pts)
        cards = course.cards.filter(is_active=True)
        total_cards = cards.count()
        details["total_cards"] = total_cards
        
        if total_cards > 0:
            bilingual_cards = 0
            for card in cards:
                if card.title_ar and card.content_ar:
                    bilingual_cards += 1
            
            details["cards_bilingual"] = bilingual_cards
            bilingual_pct = bilingual_cards / total_cards
            
            if bilingual_pct >= 1.0:
                score += 5
            elif bilingual_pct >= 0.8:
                score += 3
            elif bilingual_pct >= 0.5:
                score += 1
        
        # Arabic quality check (15 pts)
        # This would ideally use an AI model to check translation quality
        # For now, we do basic checks
        quality_score = self._check_arabic_quality(course)
        details["arabic_quality_score"] = quality_score
        score += quality_score
        
        return int(score), details
    
    def _check_arabic_quality(self, course) -> int:
        """
        Check Arabic content quality (0-15 points).
        
        Basic checks:
        - No empty Arabic fields
        - Arabic text contains Arabic characters
        - No obvious machine translation artifacts
        """
        score = 0
        
        # Check title
        if course.title_ar:
            if self._contains_arabic(course.title_ar):
                score += 3
        
        # Check description
        if course.description_ar:
            if self._contains_arabic(course.description_ar):
                score += 4
            # Check for reasonable length
            if len(course.description_ar) >= len(course.description or "") * 0.5:
                score += 2
        
        # Check cards
        cards = course.cards.filter(is_active=True)[:5]  # Sample first 5
        arabic_cards = 0
        for card in cards:
            if card.title_ar and card.content_ar:
                if self._contains_arabic(card.title_ar) and self._contains_arabic(card.content_ar):
                    arabic_cards += 1
        
        if len(cards) > 0:
            arabic_pct = arabic_cards / len(cards)
            score += int(arabic_pct * 6)  # Up to 6 points
        
        return min(15, score)
    
    def _contains_arabic(self, text: str) -> bool:
        """Check if text contains Arabic characters"""
        if not text:
            return False
        for char in text:
            if '\u0600' <= char <= '\u06FF':
                return True
        return False
    
    def _generate_recommendations(
        self,
        completeness: dict,
        balance: dict,
        translations: dict
    ) -> List[str]:
        """Generate improvement recommendations based on score details"""
        recommendations = []
        
        # Completeness recommendations
        if not completeness.get("has_title"):
            recommendations.append("Add a course title")
        if not completeness.get("has_description"):
            recommendations.append("Add a course description (minimum 50 characters)")
        if not completeness.get("has_learning_outcomes"):
            recommendations.append("Add at least 5 learning outcomes")
        if not completeness.get("has_prerequisites"):
            recommendations.append("Add prerequisites (or 'None' for beginner courses)")
        if not completeness.get("min_cards"):
            recommendations.append(f"Add more cards (minimum {MIN_CARDS} required)")
        if not completeness.get("all_cards_have_content"):
            recommendations.append("Ensure all cards have content")
        
        # Balance recommendations
        percentages = balance.get("card_percentages", {})
        for card_type, pct in percentages.items():
            targets = CARD_DISTRIBUTION_TARGETS.get(card_type, {})
            if card_type != "power":  # Power is optional
                if pct < targets.get("min", 0) * 100:
                    recommendations.append(
                        f"Add more {card_type} cards (current: {pct}%, target: {int(targets['min']*100)}-{int(targets['max']*100)}%)"
                    )
                elif pct > targets.get("max", 1) * 100:
                    recommendations.append(
                        f"Reduce {card_type} cards (current: {pct}%, target: {int(targets['min']*100)}-{int(targets['max']*100)}%)"
                    )
        
        # Translation recommendations
        if not translations.get("title_bilingual"):
            recommendations.append("Add Arabic title translation")
        if not translations.get("description_bilingual"):
            recommendations.append("Add Arabic description translation")
        if translations.get("cards_bilingual", 0) < translations.get("total_cards", 0):
            recommendations.append("Translate remaining cards to Arabic")
        
        return recommendations
    
    def calculate_evidence_score(self, course) -> Dict[str, Any]:
        """
        Calculate evidence/citation score for a course (bonus dimension).
        Does NOT affect the base 100-point QA score — this is supplementary.

        Returns dict with:
        - evidence_score: 0-100
        - citation_count: total citations
        - source_credibility_avg: avg credibility of cited sources
        - recommendations: list of evidence-related suggestions
        """
        from django.contrib.contenttypes.models import ContentType
        from api.knowledge.models import ContentCitation, QualityStandard

        result = {
            "evidence_score": 0,
            "citation_count": 0,
            "source_credibility_avg": 0,
            "cards_with_citations": 0,
            "recommendations": [],
        }

        try:
            # Get content type for cards
            from api.courses.models import Card
            card_ct = ContentType.objects.get_for_model(Card)
            course_ct = ContentType.objects.get_for_model(course)

            # Count course-level citations
            course_citations = ContentCitation.objects.filter(
                content_type=course_ct, object_id=course.pk
            )

            # Count card-level citations
            card_ids = course.cards.filter(is_active=True).values_list("id", flat=True)
            card_citations = ContentCitation.objects.filter(
                content_type=card_ct, object_id__in=card_ids
            )

            total_citations = course_citations.count() + card_citations.count()
            result["citation_count"] = total_citations

            # Unique cards with citations
            cited_card_ids = card_citations.values_list("object_id", flat=True).distinct()
            result["cards_with_citations"] = len(cited_card_ids)

            # Average credibility
            all_citation_source_ids = (
                list(course_citations.values_list("source__credibility", flat=True)) +
                list(card_citations.values_list("source__credibility", flat=True))
            )
            if all_citation_source_ids:
                result["source_credibility_avg"] = round(
                    sum(all_citation_source_ids) / len(all_citation_source_ids), 1
                )

            # Load domain standard
            standard = None
            if hasattr(course, 'category') and course.category and hasattr(course.category, 'domain'):
                try:
                    standard = QualityStandard.objects.get(domain=course.category.domain)
                except QualityStandard.DoesNotExist:
                    pass

            min_sources = standard.min_sources_per_course if standard else 3

            # Score calculation (0-100)
            score = 0

            # Has any citations (25 pts)
            if total_citations > 0:
                score += 25

            # Meets minimum source requirement (25 pts)
            unique_sources = set(
                list(course_citations.values_list("source_id", flat=True)) +
                list(card_citations.values_list("source_id", flat=True))
            )
            if len(unique_sources) >= min_sources:
                score += 25
            elif len(unique_sources) > 0:
                score += int(25 * (len(unique_sources) / min_sources))

            # Coverage — % of knowledge cards with citations (25 pts)
            knowledge_cards = course.cards.filter(is_active=True, card_type="knowledge")
            knowledge_count = knowledge_cards.count()
            if knowledge_count > 0:
                coverage = len(cited_card_ids) / knowledge_count
                score += int(25 * min(coverage, 1.0))

            # Source quality — avg credibility (25 pts)
            if result["source_credibility_avg"] >= 4:
                score += 25
            elif result["source_credibility_avg"] >= 3:
                score += 18
            elif result["source_credibility_avg"] >= 2:
                score += 10

            result["evidence_score"] = min(100, score)

            # Recommendations
            if total_citations == 0:
                result["recommendations"].append("Add citations to knowledge sources")
            if len(unique_sources) < min_sources:
                result["recommendations"].append(
                    f"Add more sources (have {len(unique_sources)}, need {min_sources})"
                )
            if knowledge_count > 0 and len(cited_card_ids) < knowledge_count * 0.3:
                result["recommendations"].append(
                    "Cite sources in more knowledge cards (aim for 30%+ coverage)"
                )

        except Exception as e:
            logger.warning(f"Evidence score calculation failed: {e}")
            result["recommendations"].append("Evidence scoring unavailable")

        return result

    def validate_source_authority(self, course) -> Dict[str, Any]:
        """
        Phase 2.3: Check if the course's cited sources meet the domain's
        required_minimum_tier from QualityStandard.

        Returns:
            {
                "passed": bool,
                "sources_checked": int,
                "sources_blocked": list of {"title", "tier", "reason"},
                "minimum_tier_required": str or None,
            }
        """
        from django.contrib.contenttypes.models import ContentType
        from api.knowledge.models import KnowledgeSource, ContentCitation, QualityStandard

        result = {
            "passed": True,
            "sources_checked": 0,
            "sources_blocked": [],
            "minimum_tier_required": None,
        }

        try:
            # Get domain standard
            domain = getattr(course, "domain", None)
            if not domain and hasattr(course, "category") and course.category:
                domain = getattr(course.category, "domain", None)

            if not domain:
                return result

            try:
                standard = QualityStandard.objects.get(domain=domain)
            except QualityStandard.DoesNotExist:
                return result

            min_tier = standard.required_minimum_tier
            if not min_tier:
                return result

            result["minimum_tier_required"] = min_tier

            # Get all sources cited by this course
            course_ct = ContentType.objects.get_for_model(course)
            from api.courses.models import Card
            card_ct = ContentType.objects.get_for_model(Card)
            card_ids = course.cards.filter(is_active=True).values_list("id", flat=True)

            cited_source_ids = set(
                ContentCitation.objects.filter(
                    content_type=course_ct, object_id=course.pk
                ).values_list("source_id", flat=True)
            ) | set(
                ContentCitation.objects.filter(
                    content_type=card_ct, object_id__in=card_ids
                ).values_list("source_id", flat=True)
            )

            if not cited_source_ids:
                return result

            tier_order = ["community", "secondary", "professional", "official"]
            min_idx = tier_order.index(min_tier) if min_tier in tier_order else 0

            sources = KnowledgeSource.objects.filter(id__in=cited_source_ids)
            result["sources_checked"] = sources.count()
            result["authority_scores"] = []

            for source in sources:
                tier = source.authority_tier or "community"
                cur_idx = tier_order.index(tier) if tier in tier_order else 0
                if cur_idx < min_idx:
                    result["sources_blocked"].append({
                        "title": source.title,
                        "tier": tier,
                        "reason": f"Source tier '{tier}' below domain minimum '{min_tier}'",
                    })

                # Phase 1.2: compute + persist the GRADE-style auditable score
                # for every cited source, regardless of tier-block outcome above.
                try:
                    from services.source_authority_service import (
                        compute_authority_score,
                        persist_modifiers,
                    )
                    score_result = compute_authority_score(
                        source, content_object=course, domain_standard=standard,
                    )
                    if score_result["modifiers"]:
                        persist_modifiers(source, course, score_result["modifiers"])
                    result["authority_scores"].append({
                        "source_id": source.pk,
                        "title": source.title,
                        **score_result,
                    })
                except Exception:
                    logger.exception(
                        "compute_authority_score failed for source id=%s on course id=%s; "
                        "tier-based blocking above is unaffected.",
                        source.pk, getattr(course, "id", None),
                    )

            result["passed"] = len(result["sources_blocked"]) == 0

        except Exception as e:
            logger.warning(f"Source authority validation failed: {e}")

        return result

    @staticmethod
    def _publish_floor():
        """(floor, mode) from settings; mode is 'warn' or 'block'."""
        from django.conf import settings

        try:
            floor = int(getattr(settings, "PUBLISH_MIN_CARDS_FLOOR", PUBLISH_MIN_CARDS_FLOOR))
        except (TypeError, ValueError):
            floor = PUBLISH_MIN_CARDS_FLOOR
        mode = str(getattr(settings, "PUBLISH_FLOOR_MODE", "warn")).strip().lower()
        if mode not in ("warn", "block"):
            mode = "warn"
        return floor, mode

    @staticmethod
    def _has_human_review(course) -> bool:
        """True if the latest audit is approved by a reviewer AND newer than the last content change."""
        return QualityAssuranceService._review_state(course) == "ok"

    @staticmethod
    def _review_state(course) -> str:
        """'ok', 'missing' (no valid approval) or 'stale' (approval older than a card or lesson edit)."""
        from django.contrib.contenttypes.models import ContentType
        from api.knowledge.models import GenerationAudit

        if getattr(course, "pk", None) is None:
            return "missing"
        latest = (
            GenerationAudit.objects.filter(
                content_type=ContentType.objects.get_for_model(course),
                object_id=course.pk,
            )
            .order_by("-created_at", "-id")
            .first()
        )
        if not (
            latest and latest.status == "approved" and latest.reviewed_by_id is not None
        ):
            return "missing"
        # The fingerprint saved at approval time must equal the current one.
        # It covers field values, adds and deletes, and bulk update() calls.
        # The fingerprint carries an HMAC signature. A missing or bad signature,
        # or no fingerprint at all, counts as stale (re-approval needed).
        # The hash does not cover modules, course fields or quiz data (ADR-P16-004).
        if not latest.fingerprint_matches(course):
            return "stale"
        return "ok"

    def validate_for_publishing(self, course) -> Dict[str, Any]:
        """
        Validate if a course is ready for publishing.

        Uses per-domain QualityStandard thresholds when available.

        Returns:
            {
                "valid": bool,
                "quality_score": QualityScore,
                "evidence_score": dict (supplementary),
                "blocking_issues": list,
                "warnings": list,
            }
        """
        quality_score = self.calculate_quality_score(course)
        blocking_issues = []
        warnings = []

        # Load domain standard for thresholds
        standard = self._load_domain_standard(course)
        # Domain minimum always blocks. The global floor blocks only in block mode.
        effective_min_cards = (
            standard.get("min_cards_per_course", MIN_CARDS) if standard else MIN_CARDS
        )
        floor, floor_mode = self._publish_floor()
        effective_min_score = (
            standard.get("min_quality_score", MIN_QUALITY_SCORE) if standard else MIN_QUALITY_SCORE
        )
        effective_min_sources = (
            standard.get("min_sources_per_course", 0) if standard else 0
        )
        require_peer_review = (
            standard.get("require_peer_review", False) if standard else False
        )

        # Check minimum requirements
        cards_count = course.cards.filter(is_active=True).count()

        if cards_count < effective_min_cards:
            blocking_issues.append(
                f"Minimum {effective_min_cards} cards required (current: {cards_count})"
            )
        elif cards_count < floor:
            if floor_mode == "block":
                blocking_issues.append(
                    f"Minimum {floor} cards required (current: {cards_count})"
                )
            else:
                warnings.append(
                    f"Below the {floor}-card publishing floor (current: {cards_count}). "
                    f"ADR-P16-001: the floor is {floor} cards (default {PUBLISH_MIN_CARDS_FLOOR}), a minimum "
                    f"and not a fixed target; it warns now and blocks once block mode is on."
                )

        if not course.title:
            blocking_issues.append("Course title is required")

        if not course.description:
            blocking_issues.append("Course description is required")

        if quality_score.total < effective_min_score:
            blocking_issues.append(
                f"Quality score must be at least {effective_min_score} (current: {quality_score.total})"
            )

        # Evidence score
        evidence_score = self.calculate_evidence_score(course)

        # Citation count check (blocking if domain requires sources)
        if effective_min_sources > 0:
            citation_count = evidence_score.get("citation_count", 0)
            if citation_count < effective_min_sources:
                blocking_issues.append(
                    f"Minimum {effective_min_sources} source citations required "
                    f"(current: {citation_count})"
                )

        # Peer review gate
        if require_peer_review:
            review_state = self._review_state(course)
            if review_state == "stale":
                blocking_issues.append(
                    "This domain requires peer review before publishing "
                    "(content changed since it was approved)"
                )
            elif review_state != "ok":
                blocking_issues.append(
                    "This domain requires peer review before publishing"
                )

        # Phase 2.3: Source authority validation
        authority_result = self.validate_source_authority(course)
        if not authority_result["passed"]:
            for blocked in authority_result["sources_blocked"]:
                blocking_issues.append(
                    f"Source '{blocked['title']}' blocked: {blocked['reason']}"
                )

        # Phase 2.4: Arabic Quality Gate (only meaningful once Arabic content exists)
        arabic_quality_result = None
        if course.title_ar or course.description_ar:
            try:
                from services.arabic_quality_gate import validate_arabic_quality, quality_result_to_dict
                gate_result = validate_arabic_quality(course)
                arabic_quality_result = quality_result_to_dict(gate_result)
                for issue in gate_result.issues:
                    if issue.severity == "block":
                        blocking_issues.append(f"Arabic quality [{issue.location}]: {issue.detail}")
                    else:
                        warnings.append(f"Arabic quality [{issue.location}]: {issue.detail}")
            except Exception:
                logger.exception(
                    "Arabic Quality Gate failed to run for course id=%s; "
                    "not blocking publish on a gate-execution error.",
                    getattr(course, "id", None),
                )

        # Phase 2.6: EN<->AR Parity Checker (flags drift, never auto-blocks per spec)
        parity_result = None
        if course.title_ar or course.description_ar:
            try:
                from services.parity_checker import check_parity, parity_report_to_dict
                report = check_parity(course)
                parity_result = parity_report_to_dict(report)
                for drift in report.drifts:
                    warnings.append(f"EN/AR parity [{drift.dimension}]: {drift.explanation}")
            except Exception:
                logger.exception(
                    "Parity Checker failed to run for course id=%s; "
                    "not blocking publish on a checker-execution error.",
                    getattr(course, "id", None),
                )

        # P02 task 7: card quality rules. Warnings only unless CARD_QUALITY_BLOCKING.
        card_quality = []
        try:
            from django.conf import settings
            from services.card_quality_rules import check_course_cards

            card_quality = [
                w.as_dict()
                for w in check_course_cards(course.cards.filter(is_active=True).order_by("order"))
            ]
            blocking_mode = getattr(settings, "CARD_QUALITY_BLOCKING", False)
            for w in card_quality:
                text = f"Card quality [{w['code']}]: {w['message']}"
                (blocking_issues if blocking_mode else warnings).append(text)
        except Exception:
            logger.exception("Card quality rules failed for course id=%s", getattr(course, "id", None))

        # P23 A4: card richness (gate 11). Warnings only unless CARD_RICHNESS_BLOCKING.
        try:
            from services import card_richness

            blocking_mode = card_richness.blocking_enabled()
            richness = card_richness.score_course(course)
            for text in card_richness.course_findings(richness):
                (blocking_issues if blocking_mode else warnings).append(text)
            warnings.extend(card_richness.a11y_findings(richness))  # P27-07a: always WARN
        except Exception:
            logger.exception("Card richness failed for course id=%s", getattr(course, "id", None))

        # P17 T2: Card Grammar on published scenes. Warn mode only; a missing module is skipped.
        # P17 T9: the glossary rule reads the termbase (global terms plus the course's domain).
        try:
            from services.card_grammar import check_course_cards
            from services.scene_parity import termbase_glossary

            domain = getattr(getattr(course, "category", None), "domain", None)
            glossary = termbase_glossary(domain) or None
            for f in check_course_cards(course.cards.filter(is_active=True).order_by("order"), glossary):
                warnings.append(f"Card grammar [{f['rule']}] card {f['card_id']}: {f['message']}")
        except ImportError:
            pass
        except Exception:
            logger.exception("Card grammar failed for course id=%s", getattr(course, "id", None))

        # Warnings (non-blocking)
        if not course.title_ar:
            warnings.append("Arabic title is missing")

        if not course.description_ar:
            warnings.append("Arabic description is missing")

        if quality_score.translations < 20:
            warnings.append("Bilingual content quality is low")

        if evidence_score["evidence_score"] < 25 and effective_min_sources == 0:
            warnings.append("Course has no knowledge source citations")

        valid = len(blocking_issues) == 0

        # P16 T3: keep the result on the latest audit. A write error never changes the verdict.
        try:
            from services.knowledge_service import record_quality_result

            record_quality_result(
                course,
                quality_score.total,
                valid,
                {
                    "blocking_issues": list(blocking_issues),
                    "warnings": list(warnings),
                    "min_quality_score": effective_min_score,
                },
            )
        except Exception:
            logger.exception(
                "Could not record the quality result for course id=%s", getattr(course, "id", None)
            )

        return {
            "valid": valid,
            "quality_score": quality_score,
            "evidence_score": evidence_score,
            "source_authority": authority_result,
            "arabic_quality": arabic_quality_result,
            "parity": parity_result,
            "card_quality": card_quality,
            "blocking_issues": blocking_issues,
            "warnings": warnings,
        }


class PublishBlocked(Exception):
    """Raised by ensure_publishable when the quality gate refuses a course."""

    def __init__(self, result: Dict[str, Any]):
        self.result = result
        self.blocking_issues = list(result.get("blocking_issues", []))
        super().__init__("; ".join(str(i) for i in self.blocking_issues) or "quality gate blocked publishing")

    def payload(self) -> Dict[str, Any]:
        """Gate details for an API response body."""
        return {
            "valid": False,
            "blocking_issues": self.blocking_issues,
            "warnings": list(self.result.get("warnings", [])),
        }


def ensure_publishable(course, actor=None, *, override: bool = False, request=None) -> Dict[str, Any]:
    """The ONE gate every route that sets a course to published must call.

    Returns the validate_for_publishing result when the course may go live.
    Raises PublishBlocked otherwise. A gate error fails closed (blocked).
    Override: only the AI-generate API had one (force=true). It is allowed only
    for a superuser or a member of the "publish_gate_override" group, never a
    gate error. The AdminAuditLog row is written by Course.save after the save worked.
    On success the course instance is marked cleared, so Course.save lets it through.
    """
    from api.courses.publish_guard import can_override_publish_gate, mark_cleared

    gate_error = False
    try:
        result = get_quality_assurance_service().validate_for_publishing(course)
    except Exception:
        # The detail goes to the log only. The caller gets a generic message.
        logger.error("Quality gate failed for course %s", getattr(course, "pk", None), exc_info=True)
        gate_error = True
        result = {
            "valid": False,
            "blocking_issues": ["The quality check could not run. Try again; if it keeps failing, ask an admin."],
            "warnings": [],
        }
    if result.get("valid"):
        mark_cleared(course)
        return result
    if override and not gate_error and can_override_publish_gate(actor):
        mark_cleared(course, actor, result.get("blocking_issues", []), request)
        return result
    raise PublishBlocked(result)


# Singleton instance
_qa_service = None


def get_quality_assurance_service() -> QualityAssuranceService:
    """Get or create the QualityAssuranceService singleton"""
    global _qa_service
    if _qa_service is None:
        _qa_service = QualityAssuranceService()
    return _qa_service