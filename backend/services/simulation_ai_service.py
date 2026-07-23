"""
Simulation AI Service - Handles AI interactions for simulations.

Uses model routing:
- DeepSeek v3.2: Decision evaluation, debrief generation
- Mistral Large 3: Phase narrative generation
- Qwen3 Next 80B A3B: Quick hints, simple feedback
"""

import boto3
import json
from typing import Dict, Any, List, Optional
from services.ai_service import BedrockClient
from api.simulations.models import SimulationPhase, SimulationSession, SimulationAIConfig


class SimulationAIService:
    """Handles AI generation for simulation gameplay."""

    # FINAL RECOMMENDATION: Use DeepSeek v3 for EVERYTHING
    # Why: Best quality-to-cost ratio for educational content
    # Cost: ~$0.01-0.02 per simulation (acceptable for quality)
    # Quality: 90/100 - Excellent reasoning, context awareness, rubric following
    #
    # Alternative: meta.llama3-3-70b-instruct-v1:0 (cheaper but 85/100 quality)
    PRIMARY_MODEL = "us.deepseek.v3-2"  # Used for all simulation tasks

    def __init__(self):
        self.bedrock = boto3.client('bedrock-runtime', region_name='us-east-2')

    def _call_model(
        self,
        model_id: str,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """Call Bedrock model using Converse API."""
        try:
            response = self.bedrock.converse(
                modelId=model_id,
                messages=[{
                    "role": "user",
                    "content": [{"text": user_message}]
                }],
                system=[{"text": system_prompt}],
                inferenceConfig={
                    "temperature": temperature,
                    "maxTokens": max_tokens
                }
            )
            return response['output']['message']['content'][0]['text']
        except Exception as e:
            print(f"Error calling {model_id}: {e}")
            raise

    def generate_phase_narrative(
        self,
        phase: SimulationPhase,
        session_state: Dict[str, Any],
        language: str = 'en'
    ) -> str:
        """
        Generate dynamic narrative for a simulation phase.

        Uses Mistral Large 3 for creative storytelling.
        """
        # Use static narrative if provided
        if language == 'ar' and phase.static_narrative_ar:
            return phase.static_narrative_ar
        elif language == 'en' and phase.static_narrative:
            return phase.static_narrative

        # Get AI config
        ai_config = phase.template.ai_config
        if not ai_config:
            raise ValueError(f"No AI config for simulation {phase.template.title}")

        # Build context from session state
        context_parts = [
            f"Simulation: {phase.template.title}",
            f"Phase: {phase.title}",
            f"Current Resources: {json.dumps(session_state.get('resources_state', {}), indent=2)}",
            f"Recent Decisions: {json.dumps(session_state.get('decision_history', [])[-3:], indent=2)}",
            f"Environment State: {json.dumps(session_state.get('environment_state', {}), indent=2)}",
        ]

        # Select narrative prompt based on language
        narrative_prompt = phase.narrative_prompt_ar if language == 'ar' else phase.narrative_prompt

        system_prompt = ai_config.narrator_prompt + f"\n\nLanguage: {language.upper()}"

        user_message = f"""
Context:
{chr(10).join(context_parts)}

Task: {narrative_prompt}

Generate an engaging narrative (2-4 paragraphs) that:
1. Immerses the learner in the current situation
2. References their previous decisions if relevant
3. Sets up the stakes for this phase
4. Maintains consistent tone with previous phases
5. Responds in {language.upper()} language
"""

        return self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.8,
            max_tokens=1000
        )

    def evaluate_decision(
        self,
        phase: SimulationPhase,
        decision: Dict[str, Any],
        session_state: Dict[str, Any],
        language: str = 'en'
    ) -> Dict[str, Any]:
        """
        Evaluate a learner's decision and generate consequence.

        Uses DeepSeek v3.2 for high-quality reasoning.

        Returns:
        {
            'score': int,
            'consequence_narrative': str,
            'impact_summary': str,
            'resource_changes': dict,
            'environment_changes': dict
        }
        """
        ai_config = phase.template.ai_config
        if not ai_config:
            raise ValueError(f"No AI config for simulation {phase.template.title}")

        # Build evaluation context
        context = {
            'template': phase.template.title,
            'phase': phase.title,
            'decision': decision,
            'session_state': session_state,
            'rubric': ai_config.evaluation_rubric,
            'max_score': phase.max_phase_score
        }

        system_prompt = ai_config.evaluator_prompt + f"\n\nLanguage: {language.upper()}"

        user_message = f"""
Evaluate this decision:
{json.dumps(context, indent=2)}

Provide evaluation in this JSON structure:
{{
    "score": <0-{phase.max_phase_score}>,
    "consequence_narrative": "<2-3 sentences describing immediate consequence>",
    "impact_summary": "<1 sentence key takeaway>",
    "resource_changes": {{"resource_id": change_amount}},
    "environment_changes": {{"state_key": "new_value"}},
    "feedback_points": ["<specific observation>", "..."]
}}

Respond ONLY with valid JSON. No markdown, no explanations outside JSON.
Language: {language.upper()}
"""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.3,  # Lower temp for structured output
            max_tokens=1500
        )

        # Parse JSON response
        try:
            # Strip markdown if present
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Failed to parse AI response: {response_text}")
            # Fallback response
            return {
                'score': phase.max_phase_score // 2,
                'consequence_narrative': 'Your decision has been recorded.',
                'impact_summary': 'Continue to the next phase.',
                'resource_changes': {},
                'environment_changes': {},
                'feedback_points': []
            }

    def generate_hint(
        self,
        phase: SimulationPhase,
        session_state: Dict[str, Any],
        hint_level: int = 1,
        language: str = 'en'
    ) -> str:
        """
        Generate a hint for the current phase.

        Uses Qwen3 Next 80B A3B for cost-effective simple responses.

        Args:
            hint_level: 1=subtle, 2=moderate, 3=direct
        """
        ai_config = phase.template.ai_config
        if not ai_config:
            return "Consider your options carefully."

        hint_level_map = {
            1: "subtle (ask a guiding question)",
            2: "moderate (point toward a concept)",
            3: "direct (suggest a specific approach)"
        }

        system_prompt = ai_config.coach_prompt + f"\n\nLanguage: {language.upper()}"

        user_message = f"""
Phase: {phase.title}
Learner Role: {phase.template.learner_role}
Current State: {json.dumps(session_state, indent=2)}

Provide a {hint_level_map.get(hint_level, 'moderate')} hint (1-2 sentences).
Do NOT give away the answer. Help them think, don't think for them.
Language: {language.upper()}
"""

        return self._call_model(
            model_id=self.PRIMARY_MODEL,  # Same high-quality model for hints
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.6,
            max_tokens=200
        )

    def generate_debrief(
        self,
        session: SimulationSession,
        language: str = 'en'
    ) -> Dict[str, Any]:
        """
        Generate comprehensive debrief after simulation completion.

        Uses DeepSeek v3.2 for deep analysis.

        Returns:
        {
            'strengths': [...],
            'weaknesses': [...],
            'recommendations': [...],
            'decision_patterns': {...}
        }
        """
        ai_config = session.template.ai_config
        if not ai_config:
            return {
                'strengths': ['Completed the simulation'],
                'weaknesses': [],
                'recommendations': ['Try again for a higher score'],
                'decision_patterns': {}
            }

        system_prompt = ai_config.evaluator_prompt + f"""

You are now in DEBRIEF mode. Analyze the entire simulation run holistically.
Language: {language.upper()}
"""

        user_message = f"""
Analyze this complete simulation run:

Template: {session.template.title}
Final Score: {session.current_score}/{session.template.max_score}
Decisions Made: {session.decisions_made}
Hints Used: {session.hints_used}
Time Spent: {session.total_time_seconds}s

Decision History:
{json.dumps(session.decision_history, indent=2)}

Provide analysis in this JSON structure:
{{
    "strengths": ["<specific strength>", "..."],
    "weaknesses": ["<specific weakness>", "..."],
    "recommendations": ["<actionable recommendation>", "..."],
    "decision_patterns": {{
        "risk_tolerance": "<low/medium/high>",
        "decision_speed": "<slow/moderate/fast>",
        "learning_style": "<description>",
        "key_insight": "<one sentence>"
    }}
}}

Respond ONLY with valid JSON.
Language: {language.upper()}
"""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.4,
            max_tokens=2000
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            return json.loads(response_text)
        except json.JSONDecodeError:
            return {
                'strengths': ['Completed all phases'],
                'weaknesses': ['Consider different approaches'],
                'recommendations': ['Practice similar scenarios'],
                'decision_patterns': {'key_insight': 'Keep learning!'}
            }

    def generate_npc_response(
        self,
        persona: Dict[str, Any],
        conversation_history: List[Dict[str, str]],
        user_message: str,
        phase: SimulationPhase,
        session_state: Dict[str, Any],
        language: str = 'en'
    ) -> Dict[str, Any]:
        """
        Generate NPC response in conversation-based simulations.

        Uses DeepSeek v3.2 for consistent character behavior.

        Returns:
        {
            'response': str,
            'emotional_state': str,
            'relationship_change': int
        }
        """
        ai_config = phase.template.ai_config
        npc_base_prompt = ai_config.npc_base_prompt if ai_config else ""

        system_prompt = f"""
{npc_base_prompt}

You are {persona.get('name', 'an NPC')}.
Role: {persona.get('role', 'unknown')}
Personality: {', '.join(persona.get('personality_traits', []))}
Communication Style: {persona.get('communication_style', 'professional')}

Current emotional state: {session_state.get('npc_states', {}).get(persona['id'], {}).get('emotional_state', 'neutral')}

Stay in character. Respond naturally based on the conversation context and your emotional state.
Language: {language.upper()}
"""

        # Build conversation context
        history_text = "\n".join([
            f"{msg['role']}: {msg['content']}"
            for msg in conversation_history[-10:]  # Last 10 messages
        ])

        user_message_full = f"""
Conversation so far:
{history_text}

User: {user_message}

Respond in character. Then provide your updated emotional state.

JSON format:
{{
    "response": "<your response>",
    "emotional_state": "<happy/neutral/frustrated/angry>",
    "relationship_change": <-5 to +5>
}}
"""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message_full,
            temperature=0.8,  # Higher temp for varied NPC behavior
            max_tokens=500
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            return json.loads(response_text)
        except json.JSONDecodeError:
            return {
                'response': response_text,
                'emotional_state': 'neutral',
                'relationship_change': 0
            }


# Singleton instance
_simulation_ai_service = None


def get_simulation_ai_service() -> SimulationAIService:
    """Get or create singleton instance."""
    global _simulation_ai_service
    if _simulation_ai_service is None:
        _simulation_ai_service = SimulationAIService()
    return _simulation_ai_service
