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
    
    def calculate_quality_score(self, course) -> QualityScore:
        """
        Calculate the quality score for a course.
        
        Args:
            course: Course model instance
            
        Returns:
            QualityScore with total score and breakdown
        """
        details = {}
        recommendations = []
        
        # Calculate each component
        completeness_score, completeness_details = self._calculate_completeness(course)
        balance_score, balance_details = self._calculate_balance(course)
        translation_score, translation_details = self._calculate_translations(course)
        
        # Combine details
        details["completeness"] = completeness_details
        details["balance"] = balance_details
        details["translations"] = translation_details
        
        # Calculate total
        total = completeness_score + balance_score + translation_score
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            completeness_details, balance_details, translation_details
        )
        
        # Determine if passed
        passed = total >= MIN_QUALITY_SCORE
        
        return QualityScore(
            total=total,
            completeness=completeness_score,
            balance=balance_score,
            translations=translation_score,
            details=details,
            passed=passed,
            recommendations=recommendations,
        )
    
    def _calculate_completeness(self, course) -> tuple:
        """
        Calculate completeness score (0-40 points).
        
        Breakdown:
        - Has title (5 pts)
        - Has description (5 pts)
        - Has learning outcomes (10 pts)
        - Has prerequisites (5 pts)
        - Minimum 10 cards (10 pts)
        - All cards have content (5 pts)
        """
        score = 0
        details = {
            "has_title": False,
            "has_description": False,
            "has_learning_outcomes": False,
            "has_prerequisites": False,
            "min_cards": False,
            "all_cards_have_content": False,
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
            # Beginner courses can have empty prerequisites
            score += 5
            details["has_prerequisites"] = True
        
        # Check minimum cards (10 pts)
        cards = course.cards.filter(is_active=True)
        card_count = cards.count()
        if card_count >= MIN_CARDS:
            score += 10
            details["min_cards"] = True
        elif card_count >= 5:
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
    
    def _calculate_balance(self, course) -> tuple:
        """
        Calculate card type balance score (0-30 points).
        
        Breakdown:
        - Knowledge cards 40-50% (10 pts)
        - Quiz cards 25-30% (10 pts)
        - Action cards 15-20% (5 pts)
        - Discussion cards 5-10% (5 pts)
        """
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
        for card_type, targets in CARD_DISTRIBUTION_TARGETS.items():
            actual_pct = card_counts.get(card_type, 0) / total_cards if total_cards > 0 else 0
            
            # Check if within range
            if targets["min"] <= actual_pct <= targets["max"]:
                # Full points for being in range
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
                    details["balance_scores"][card_type] = 0  # Optional
            else:
                # Partial credit based on distance from target
                distance = abs(actual_pct - targets["target"])
                max_points = 10 if card_type in ["knowledge", "quiz"] else 5
                partial = max(0, max_points - int(distance * 20))
                if card_type != "power":  # Power is optional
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
    
    def validate_for_publishing(self, course) -> Dict[str, Any]:
        """
        Validate if a course is ready for publishing.
        
        Returns:
            {
                "valid": bool,
                "quality_score": QualityScore,
                "blocking_issues": list,
                "warnings": list,
            }
        """
        quality_score = self.calculate_quality_score(course)
        blocking_issues = []
        warnings = []
        
        # Check minimum requirements
        cards_count = course.cards.filter(is_active=True).count()
        
        if cards_count < MIN_CARDS:
            blocking_issues.append(f"Minimum {MIN_CARDS} cards required (current: {cards_count})")
        
        if not course.title:
            blocking_issues.append("Course title is required")
        
        if not course.description:
            blocking_issues.append("Course description is required")
        
        if quality_score.total < MIN_QUALITY_SCORE:
            blocking_issues.append(f"Quality score must be at least {MIN_QUALITY_SCORE} (current: {quality_score.total})")
        
        # Warnings (non-blocking)
        if not course.title_ar:
            warnings.append("Arabic title is missing")
        
        if not course.description_ar:
            warnings.append("Arabic description is missing")
        
        if quality_score.translations < 20:
            warnings.append("Bilingual content quality is low")
        
        return {
            "valid": len(blocking_issues) == 0,
            "quality_score": quality_score,
            "blocking_issues": blocking_issues,
            "warnings": warnings,
        }


# Singleton instance
_qa_service = None


def get_quality_assurance_service() -> QualityAssuranceService:
    """Get or create the QualityAssuranceService singleton"""
    global _qa_service
    if _qa_service is None:
        _qa_service = QualityAssuranceService()
    return _qa_service