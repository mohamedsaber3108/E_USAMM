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
    PRIMARY_MODEL = "deepseek.v3.2"  # Correct Bedrock model ID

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

    # ========================================================================
    # PHASE 2: DYNAMIC SIMULATION METHODS
    # ========================================================================

    def generate_world(
        self,
        template: 'SimulationTemplate',
        profession_profile: 'ProfessionProfile',
        user_level: str = 'mid',  # junior/mid/senior
        language: str = 'en'
    ) -> Dict[str, Any]:
        """
        Generate initial world state for a dynamic simulation.

        Returns:
        {
            'company_context': {...},
            'market_state': {...},
            'stakeholders': [...],
            'kpi_values': {...},
            'upcoming_events': [...]
        }
        """
        # Select a company template and seniority config
        seniority_config = next(
            (s for s in profession_profile.seniority_levels if s['level'] == user_level),
            profession_profile.seniority_levels[0]  # Default to first
        )

        company_template = profession_profile.company_templates[0] if profession_profile.company_templates else {}

        system_prompt = f"""You are a world-building AI for professional simulations.
Generate realistic, challenging scenarios that test a learner's professional skills.

Domain: {profession_profile.domain.name}
Seniority: {user_level}
Focus Areas: {', '.join(seniority_config.get('focus', []))}

Language: {language.upper()}"""

        user_message = f"""
Generate initial world state for a {profession_profile.domain.name} simulation.

Company Template: {json.dumps(company_template, indent=2)}
KPIs to track: {json.dumps(profession_profile.kpis, indent=2)}
Available Tools: {json.dumps(profession_profile.tools, indent=2)}
Market Dynamics: {json.dumps(profession_profile.market_dynamics, indent=2)}

Duration: {template.duration_weeks} weeks

Create a realistic starting scenario that:
1. Establishes company context (situation, challenges, opportunities)
2. Defines 3-5 key stakeholders (name, role, personality, initial trust level 0-100)
3. Sets initial KPI values (realistic starting points)
4. Describes current market state
5. Schedules 2-3 upcoming events for the first 2 weeks

Respond with valid JSON:
{{
    "company_context": {{
        "name": "...",
        "size": "...",
        "industry": "...",
        "situation": "2-3 sentences describing current state",
        "challenges": ["challenge 1", "..."],
        "opportunities": ["opportunity 1", "..."]
    }},
    "market_state": {{
        "competitors": [{{"name": "...", "strength": "..."}}, ...],
        "trends": ["trend 1", "..."],
        "season": "Q1/Q2/Q3/Q4",
        "economic_conditions": "growing/stable/declining"
    }},
    "stakeholders": [
        {{
            "id": "ceo",
            "name": "...",
            "role": "...",
            "personality": ["trait1", "trait2"],
            "communication_style": "...",
            "trust_level": 50,
            "expectations": "..."
        }},
        ...
    ],
    "kpi_values": {{
        "{profession_profile.kpis[0]['id'] if profession_profile.kpis else 'metric1'}": <starting_value>,
        ...
    }},
    "upcoming_events": [
        {{
            "day": 3,
            "type": "market_change",
            "title": "...",
            "description": "...",
            "impact": "..."
        }},
        ...
    ]
}}

LANGUAGE: {language.upper()}
{"CRITICAL: Generate ALL text in Arabic. Technical terms should include both: 'FinTrust / فين ترست'." if language == 'ar' else ""}

Respond ONLY with valid JSON."""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.7,
            max_tokens=3000
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Failed to parse world generation: {e}")
            # Fallback minimal world
            return {
                'company_context': company_template,
                'market_state': {'competitors': [], 'trends': [], 'season': 'Q1'},
                'stakeholders': [],
                'kpi_values': {kpi['id']: kpi['good'] for kpi in profession_profile.kpis[:3]},
                'upcoming_events': []
            }

    def generate_tasks(
        self,
        world: 'SimulationWorld',
        profession_profile: 'ProfessionProfile',
        session_state: Dict[str, Any],
        language: str = 'en'
    ) -> List[Dict[str, Any]]:
        """
        Generate 1-3 professional tasks based on current world state.

        Returns list of task dicts with:
        {
            'responsibility_area': str,
            'title': str,
            'description': str,
            'input_type': str,
            'options': list (for decision type),
            'constraints': dict
        }
        """
        system_prompt = f"""You are a task generator for professional simulations.
Create realistic work tasks that professionals face in {profession_profile.domain.name}.

Language: {language.upper()}"""

        # Determine which responsibilities to cover
        covered_areas = [
            task.get('responsibility_area')
            for task in session_state.get('completed_tasks', [])
        ]
        uncovered = [r for r in profession_profile.responsibilities if r not in covered_areas]

        focus_areas = uncovered[:3] if uncovered else profession_profile.responsibilities[:3]

        # Get seniority level from session to adjust difficulty
        seniority = session_state.get('seniority_level', 'mid')

        # Check for active multi-week projects
        active_projects = world.active_projects or []

        user_message = f"""
Generate 1-3 professional tasks for Week {world.simulation_week}, Day {world.simulation_day}.

World State:
- Company: {world.company_context.get('name', 'Unknown')}
- Situation: {world.company_context.get('situation', '')}
- KPIs: {json.dumps(world.kpi_values, indent=2)}
- Market: {json.dumps(world.market_state, indent=2)}
- Stakeholders: {json.dumps([s.get('name') + ' (' + s.get('role') + ')' for s in world.stakeholders[:3]], indent=2)}
- Active Projects: {json.dumps([p.get('name', 'Project') for p in active_projects], indent=2)}

Career Context:
- Seniority Level: {seniority}
- Week Progress: {world.simulation_week} of {session_state.get('duration_weeks', 8)}
- Responsibilities to cover: {', '.join(focus_areas)}
- Previous decisions: {len(session_state.get('decision_history', []))} made

IMPORTANT - Career Journey Principles:
1. PROGRESSIVE DIFFICULTY: Week {world.simulation_week} tasks should be {"more complex" if world.simulation_week > 4 else "foundational"}
   - Early weeks (1-3): Focus on execution, learning the ropes, clear guidance
   - Mid weeks (4-6): Add strategic thinking, stakeholder management, trade-offs
   - Late weeks (7+): Multi-faceted challenges, crisis management, leadership decisions

2. PROJECT CONTINUITY: If there are active_projects, create tasks that continue those projects
   - Reference specific project names and their current status
   - Show consequences of previous project decisions
   - Build narrative continuity (stakeholders remember past interactions)

3. RECURRING STAKEHOLDERS: Reference stakeholders by name consistently
   - Same stakeholders should appear across multiple weeks
   - Their "mood" and "trust" should reflect past interactions
   - Create relationship dynamics (a stakeholder you helped should be supportive)

4. CAREER MILESTONES: At certain weeks, include milestone moments
   - Week 4: Mid-point performance review or client check-in
   - Week 8: Final deliverable or major decision point

5. VARIED TASK TYPES: Mix input types to simulate real work diversity

Create tasks that feel like working in this profession, not isolated exercises

Available input types:
- decision: Choose from multiple options
- allocation: Distribute resources/budget
- creation: Write strategy/plan/content
- analysis: Interpret data and report findings
- communication: Respond to stakeholder
- prioritization: Rank competing demands

Respond with valid JSON array:
[
    {{
        "responsibility_area": "<from responsibilities list>",
        "title": "Task title",
        "title_ar": "Arabic title",
        "description": "2-3 sentences describing what needs to be done",
        "description_ar": "Arabic description",
        "input_type": "decision|allocation|creation|analysis|communication|prioritization",
        "options": [
            {{"id": "option1", "label": "...", "label_ar": "...", "description": "..."}},
            ...
        ],  // REQUIRED for decision, allocation, AND prioritization types.
            // For allocation: options are the categories to allocate budget to (4-6 items).
            // For prioritization: options are the items to rank (4-6 items with urgency/impact/effort).
            // For decision: options are the choices (3-4 items).
            // For communication/creation/analysis: options can be empty [].
        "constraints": {{
            "deadline_day": <day_number>,
            "budget_limit": <number>,  // REQUIRED for allocation type (e.g. 50000)
            "min_length": <number>,  // REQUIRED for creation type (e.g. 200)
            "max_length": <number>,  // Optional for creation type
            "required_sections": ["section1", "section2"],  // Optional for creation type
            "criteria": ["criterion1", "criterion2"]  // Optional for prioritization type
        }},
        "context": {{
            "relevant_kpis": ["kpi_id", ...],
            "stakeholder_involved": "stakeholder_id",
            "urgency": "low|medium|high"
        }}
    }},
    ...
]

Generate 1-3 tasks. Language: {language.upper()}
Respond ONLY with valid JSON array."""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.7,
            max_tokens=2500
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            tasks = json.loads(response_text)
            return tasks if isinstance(tasks, list) else [tasks]
        except json.JSONDecodeError as e:
            print(f"Failed to parse task generation: {e}")
            return []

    def generate_task_hint(
        self,
        task: 'SimulationTask',
        world: 'SimulationWorld',
        profession_profile: 'ProfessionProfile',
        hint_level: int = 1,
        language: str = 'en'
    ) -> str:
        """
        Generate a hint for a dynamic simulation task.

        Args:
            hint_level: 1=subtle (question), 2=moderate (concept), 3=direct (approach)

        Returns:
            Hint text (1-2 sentences)
        """
        # Get AI config for coach prompt
        ai_config = SimulationAIConfig.objects.filter(
            domain=profession_profile.domain.slug.replace('-', '_')
        ).first()

        if not ai_config:
            return "Consider the task requirements and constraints carefully. What would a senior professional prioritize?"

        hint_level_map = {
            1: "subtle (ask a guiding question)",
            2: "moderate (point toward a concept or framework)",
            3: "direct (suggest a specific approach)"
        }

        system_prompt = ai_config.coach_prompt + f"\n\nLanguage: {language.upper()}"

        user_message = f"""
Task: {task.title}
Description: {task.description}
Input Type: {task.input_type}
Constraints: {json.dumps(task.constraints, indent=2)}
Context: {json.dumps(task.context, indent=2)}

Current Situation:
- Company: {world.company_context.get('name', 'Unknown')}
- Week: {world.simulation_week}
- KPIs: {json.dumps(world.kpi_values, indent=2)}

Provide a {hint_level_map.get(hint_level, 'moderate')} hint (1-2 sentences).
Do NOT give away the answer. Help them think about what a {profession_profile.domain.name} professional would consider.
Language: {language.upper()}
"""

        return self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.6,
            max_tokens=200
        )

    def evaluate_task_response(
        self,
        task: 'SimulationTask',
        response: Dict[str, Any],
        world: 'SimulationWorld',
        profession_profile: 'ProfessionProfile',
        language: str = 'en'
    ) -> Dict[str, Any]:
        """
        Evaluate learner's response to a task.

        Returns:
        {
            'score': int,
            'feedback': str,
            'consequence': str,
            'kpi_changes': {...},
            'stakeholder_reactions': {...},
            'world_changes': {...}
        }
        """
        system_prompt = f"""You are an expert evaluator for {profession_profile.domain.name} professionals.
Assess decisions based on real-world standards and best practices.

Language: {language.upper()}"""

        user_message = f"""
Evaluate this professional task response:

Task: {task.title}
Area: {task.responsibility_area}
Input Type: {task.input_type}
Description: {task.description}

Learner Response:
{json.dumps(response, indent=2)}

Current World State:
- Company: {world.company_context.get('name')}
- KPIs: {json.dumps(world.kpi_values, indent=2)}
- Week: {world.simulation_week}, Day: {world.simulation_day}

Available KPIs: {json.dumps(profession_profile.kpis, indent=2)}
Evaluation Rubric (if available): Consider strategic thinking, execution quality, stakeholder awareness, risk management

Provide evaluation in JSON:
{{
    "score": <0-{task.max_score}>,
    "feedback": "2-3 sentences on what was good and what could improve",
    "consequence": "2-3 sentences describing what happens as a result of this decision",
    "kpi_changes": {{
        "<kpi_id>": <+/- change amount>,
        ...
    }},
    "stakeholder_reactions": {{
        "<stakeholder_id>": {{
            "reaction": "positive|neutral|negative",
            "trust_change": <-10 to +10>,
            "comment": "What they think"
        }},
        ...
    }},
    "world_changes": {{
        "market_impact": "...",
        "new_opportunities": ["...", ...],
        "new_challenges": ["...", ...]
    }}
}}

LANGUAGE: {language.upper()}
{"CRITICAL: Generate ALL text in Arabic. Technical terms should include both: 'FinTrust / فين ترست'." if language == 'ar' else ""}

Respond ONLY with valid JSON."""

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
        except json.JSONDecodeError as e:
            print(f"Failed to parse evaluation: {e}")
            return {
                'score': task.max_score // 2,
                'feedback': 'Your response has been recorded.',
                'consequence': 'Moving forward.',
                'kpi_changes': {},
                'stakeholder_reactions': {},
                'world_changes': {}
            }

    def advance_world(
        self,
        world: 'SimulationWorld',
        completed_tasks: List['SimulationTask'],
        profession_profile: 'ProfessionProfile',
        language: str = 'en'
    ) -> Dict[str, Any]:
        """
        Evolve world state: time passes, events trigger, KPIs change, new situations emerge.

        Returns updated world state dict.
        """
        system_prompt = f"""You are a world simulation engine for {profession_profile.domain.name}.
Evolve the world realistically based on time passage and player decisions.

Language: {language.upper()}"""

        # Summarize recent task outcomes
        task_summary = [
            {
                'task': t.title,
                'score': t.score,
                'feedback': t.ai_evaluation.get('feedback', '') if t.ai_evaluation else ''
            }
            for t in completed_tasks[-5:]  # Last 5 tasks
        ]

        user_message = f"""
Advance the simulation world from Week {world.simulation_week}, Day {world.simulation_day}.

Current State:
- Company: {json.dumps(world.company_context, indent=2)}
- KPIs: {json.dumps(world.kpi_values, indent=2)}
- Market: {json.dumps(world.market_state, indent=2)}
- Stakeholders: {json.dumps(world.stakeholders, indent=2)}

Recent Task Outcomes:
{json.dumps(task_summary, indent=2)}

Scheduled Events:
{json.dumps(world.upcoming_events, indent=2)}

Market Dynamics: {json.dumps(profession_profile.market_dynamics, indent=2)}

Advance time by 2-3 days. Generate:
1. Updated KPI values (natural drift + task impact)
2. Triggered events (check if any scheduled events should happen)
3. Market changes (competitors, trends)
4. Stakeholder mood updates
5. New upcoming events for next week

Respond with valid JSON:
{{
    "new_day": <updated day>,
    "new_week": <updated week>,
    "kpi_updates": {{
        "<kpi_id>": <new_value>,
        ...
    }},
    "triggered_events": [
        {{
            "title": "...",
            "description": "...",
            "impact": "..."
        }},
        ...
    ],
    "market_updates": {{
        "new_competitors": [...],
        "trend_changes": [...],
        "economic_shift": "..."
    }},
    "stakeholder_updates": [
        {{
            "id": "...",
            "mood_change": "improved|declined|unchanged",
            "trust_delta": <+/->,
            "reason": "..."
        }},
        ...
    ],
    "new_events": [
        {{
            "day": <future day>,
            "type": "...",
            "title": "...",
            "description": "..."
        }},
        ...
    ],
    "world_log_entry": {{
        "week": {world.simulation_week},
        "day": {world.simulation_day},
        "summary": "What happened this turn",
        "key_changes": ["...", ...]
    }}
}}

LANGUAGE: {language.upper()}
{"CRITICAL: Generate ALL text in Arabic. Technical terms should include both: 'FinTrust / فين ترست'." if language == 'ar' else ""}

Respond ONLY with valid JSON."""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.6,
            max_tokens=3000
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Failed to parse world advancement: {e}")
            return {
                'new_day': world.simulation_day + 1,
                'new_week': world.simulation_week,
                'kpi_updates': {},
                'triggered_events': [],
                'market_updates': {},
                'stakeholder_updates': [],
                'new_events': [],
                'world_log_entry': {'summary': 'Time advanced', 'key_changes': []}
            }

    def generate_comprehensive_debrief(
        self,
        session: 'SimulationSession',
        world: 'SimulationWorld',
        all_tasks: List['SimulationTask'],
        profession_profile: 'ProfessionProfile',
        language: str = 'en'
    ) -> Dict[str, Any]:
        """
        Generate full post-simulation analysis for dynamic simulations.

        Returns same structure as generate_debrief but with dynamic-specific insights.
        """
        system_prompt = f"""You are a senior {profession_profile.domain.name} professional providing mentorship.
Analyze the learner's complete simulation performance and provide actionable growth advice.

Language: {language.upper()}"""

        # Aggregate task performance by responsibility area
        area_performance = {}
        for task in all_tasks:
            area = task.responsibility_area
            if area not in area_performance:
                area_performance[area] = {'total': 0, 'scored': 0, 'count': 0}
            area_performance[area]['total'] += task.max_score
            area_performance[area]['scored'] += task.score
            area_performance[area]['count'] += 1

        user_message = f"""
Analyze this complete {profession_profile.domain.name} simulation:

Duration: {world.simulation_week} weeks
Tasks Completed: {len(all_tasks)}
Final Score: {session.current_score}
Hints Used: {session.hints_used}

Performance by Responsibility Area:
{json.dumps(area_performance, indent=2)}

Final KPIs:
{json.dumps(world.kpi_values, indent=2)}

Final Stakeholder Trust Levels:
{json.dumps([{s['name']: s.get('trust_level', 50)} for s in world.stakeholders], indent=2)}

Company Outcome: {world.company_context.get('situation', '')}

Provide comprehensive analysis in JSON:
{{
    "strengths": ["Specific strength 1", "..."],
    "weaknesses": ["Specific weakness 1", "..."],
    "recommendations": ["Actionable recommendation 1", "..."],
    "decision_patterns": {{
        "strongest_area": "<responsibility area>",
        "weakest_area": "<responsibility area>",
        "risk_profile": "conservative|balanced|aggressive",
        "stakeholder_management": "poor|good|excellent",
        "strategic_thinking": "tactical|balanced|strategic",
        "key_insight": "One sentence overall takeaway"
    }},
    "what_senior_would_do": ["Different approach 1", "..."],
    "alternative_strategies": ["Strategy option 1", "..."]
}}

Be specific. Reference actual decisions and outcomes. LANGUAGE: {language.upper()}
{"CRITICAL: Generate ALL text in Arabic. Technical terms should include both: 'FinTrust / فين ترست'." if language == 'ar' else ""}

Respond ONLY with valid JSON."""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.5,
            max_tokens=3000
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Failed to parse debrief: {e}")
            return {
                'strengths': ['Completed the simulation'],
                'weaknesses': ['Could improve decision speed'],
                'recommendations': ['Practice similar scenarios'],
                'decision_patterns': {'key_insight': 'Keep learning!'},
                'what_senior_would_do': [],
                'alternative_strategies': []
            }

    # ========================================================================
    # PHASE 3: DYNAMIC SCENARIO GENERATION (NEW)
    # ========================================================================

    def generate_scenario_variations(
        self,
        template: 'SimulationTemplate',
        base_context: Dict[str, Any],
        variation_count: int = 3,
        language: str = 'en'
    ) -> List[Dict[str, Any]]:
        """
        Generate multiple variations of a simulation scenario.
        
        Args:
            template: The base simulation template
            base_context: The base scenario context
            variation_count: Number of variations to generate
            language: Response language
            
        Returns:
            List of scenario variations with different contexts, challenges, and outcomes
        """
        system_prompt = f"""You are a scenario variation generator for professional simulations.
Create diverse, engaging scenarios that test the same professional skills but with different contexts.

Language: {language.upper()}"""

        user_message = f"""
Generate {variation_count} variations of this simulation scenario.

Base Template: {template.title}
Base Context: {json.dumps(base_context, indent=2)}
Experience Type: {template.experience_type}
Difficulty: {template.difficulty}

Create variations that:
1. Change the company/project context
2. Vary the stakeholder personalities and motivations
3. Adjust the market conditions
4. Modify the initial KPI values
5. Create different event schedules
6. Maintain the same professional skills being tested

Respond with valid JSON array:
[
    {{
        "variation_id": "variation_1",
        "title": "Scenario variation title",
        "title_ar": "Arabic title",
        "context": {{
            "company_name": "...",
            "industry": "...",
            "situation": "2-3 sentences describing the situation",
            "challenges": ["challenge 1", "..."],
            "opportunities": ["opportunity 1", "..."]
        }},
        "stakeholders": [
            {{"id": "ceo", "name": "...", "role": "...", "personality": ["trait1", "trait2"], "trust_level": 50}}
        ],
        "market_state": {{
            "competitors": [...],
            "trends": [...],
            "season": "Q1/Q2/Q3/Q4"
        }},
        "kpi_values": {{
            "metric1": 2.5,
            ...
        }},
        "upcoming_events": [
            {{"day": 3, "type": "market_change", "title": "...", "description": "..."}}
        ],
        "random_events": [
            {{"id": "event_1", "trigger": "low_kpi", "probability": 0.3, "title": "...", "impact": {...}}}
        ]
    }},
    ...
]

LANGUAGE: {language.upper()}
Respond ONLY with valid JSON array."""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.8,
            max_tokens=4000
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            variations = json.loads(response_text)
            return variations if isinstance(variations, list) else [variations]
        except json.JSONDecodeError as e:
            print(f"Failed to parse scenario variations: {e}")
            # Return fallback variations based on base context
            return [
                {
                    "variation_id": f"variation_{i+1}",
                    "title": f"{template.title} - Variation {i+1}",
                    "title_ar": f"{template.title_ar or template.title} - تنويع {i+1}",
                    "context": base_context,
                    "stakeholders": [],
                    "market_state": {"competitors": [], "trends": [], "season": "Q1"},
                    "kpi_values": {},
                    "upcoming_events": [],
                    "random_events": []
                }
                for i in range(variation_count)
            ]

    def generate_random_events(
        self,
        context: Dict[str, Any],
        profession_domain: str,
        event_count: int = 3,
        language: str = 'en'
    ) -> List[Dict[str, Any]]:
        """
        Generate context-aware random events for a simulation.
        
        Args:
            context: Current simulation context
            profession_domain: The profession domain (e.g., 'marketing', 'programming')
            event_count: Number of events to generate
            language: Response language
            
        Returns:
            List of random events with triggers, probabilities, and impacts
        """
        system_prompt = f"""You are a random event generator for professional simulations.
Create realistic, context-aware events that professionals might encounter in {profession_domain}.

Language: {language.upper()}"""

        user_message = f"""
Generate {event_count} random events for this {profession_domain} simulation.

Current Context:
- Company: {context.get('company_context', {}).get('name', 'Unknown')}
- Situation: {context.get('company_context', {}).get('situation', '')}
- KPIs: {json.dumps(context.get('kpi_values', {}), indent=2)}
- Market: {json.dumps(context.get('market_state', {}), indent=2)}

Event Types to Consider:
- Market changes (trends, competitor actions, economic shifts)
- Internal changes (team changes, budget changes, leadership changes)
- External events (regulations, news, crises)
- Technical events (system failures, security issues, updates)

Create events that:
1. Have realistic triggers (based on KPIs, time, or random chance)
2. Have meaningful impacts on the simulation
3. Create engaging decision points
4. Feel authentic to the profession

Respond with valid JSON array:
[
    {{
        "id": "event_1",
        "trigger": "low_kpi|random|time_based|manual",
        "probability": 0.3,
        "title": "Event title",
        "title_ar": "Arabic title",
        "description": "2-3 sentences describing the event",
        "description_ar": "Arabic description",
        "impact": {{
            "kpi_changes": {{"metric1": -5}},
            "stakeholder_changes": {{"id": "trust_delta"}},
            "resource_changes": {{"budget": -1000}},
            "new_challenges": ["challenge 1", "..."],
            "new_opportunities": ["opportunity 1", "..."]
        }},
        "choices": [
            {{"id": "choice_1", "label": "...", "label_ar": "...", "description": "...", "consequence": "..."}}
        ]
    }},
    ...
]

LANGUAGE: {language.upper()}
Respond ONLY with valid JSON array."""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.7,
            max_tokens=2500
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            events = json.loads(response_text)
            return events if isinstance(events, list) else [events]
        except json.JSONDecodeError as e:
            print(f"Failed to parse random events: {e}")
            return []

    def generate_adaptive_difficulty(
        self,
        session_state: Dict[str, Any],
        performance_history: List[Dict[str, Any]],
        base_difficulty: str,
        language: str = 'en'
    ) -> Dict[str, Any]:
        """
        Generate adaptive difficulty adjustments based on learner performance.
        
        Args:
            session_state: Current session state
            performance_history: History of learner performance
            base_difficulty: Original difficulty level
            language: Response language
            
        Returns:
            Difficulty adjustment with new challenges and support level
        """
        system_prompt = f"""You are an adaptive difficulty engine for professional simulations.
Adjust the difficulty based on the learner's performance to maintain engagement.

Language: {language.upper()}"""

        user_message = f"""
Analyze this learner's performance and suggest difficulty adjustments.

Base Difficulty: {base_difficulty}
Current Session State: {json.dumps(session_state, indent=2)}
Performance History: {json.dumps(performance_history, indent=2)}

Performance Metrics to Consider:
- Average score
- Time spent per phase
- Hints used
- Decisions made
- Learning curve

Difficulty Levels:
- beginner: Clear guidance, simpler choices, more support
- intermediate: Moderate guidance, balanced choices, some support
- advanced: Minimal guidance, complex choices, less support

Provide difficulty adjustment:
1. If performance is high: Increase difficulty
2. If performance is low: Decrease difficulty or provide more support
3. If performance is steady: Maintain current difficulty

Respond with valid JSON:
{{
    "adjusted_difficulty": "beginner|intermediate|advanced",
    "adjustment_reason": "2-3 sentences explaining the adjustment",
    "new_challenges": [
        {{"type": "complexity", "description": "..."}},
        {{"type": "time_pressure", "description": "..."}}
    ],
    "support_level": "minimal|moderate|high",
    "suggested_hints": [
        {{"phase_id": "...", "hint": "..."}}
    ]
}}

LANGUAGE: {language.upper()}
Respond ONLY with valid JSON."""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.5,
            max_tokens=1500
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Failed to parse adaptive difficulty: {e}")
            return {
                "adjusted_difficulty": base_difficulty,
                "adjustment_reason": "Using base difficulty due to parsing error",
                "new_challenges": [],
                "support_level": "moderate",
                "suggested_hints": []
            }


# ============================================================================
# ADMIN SIMULATION GENERATION
# ============================================================================

    def generate_complete_simulation(
        self,
        domain: 'Domain',
        specialization: 'DomainSpecialization',
        difficulty: str = 'intermediate',
        simulation_type: str = 'scenario',
        learning_objectives: List[str] = None,
        scenario_context: str = '',
        duration_weeks: int = 4,
        language: str = 'en'
    ) -> Dict[str, Any]:
        """
        Generate a complete simulation template using AI.
        
        Args:
            domain: The domain object
            specialization: The specialization object
            difficulty: beginner, intermediate, or advanced
            simulation_type: scenario, debug, incident, conversation, campaign, case_study, audit, build
            learning_objectives: List of learning objectives
            scenario_context: Additional context for the scenario
            duration_weeks: Duration in weeks
            language: Response language
            
        Returns:
            Complete simulation template data with title, phases, endings, etc.
        """
        learning_objectives = learning_objectives or []
        
        system_prompt = f"""You are an expert simulation designer for professional education.
Create high-quality, engaging simulations that teach real-world professional skills.

Domain: {domain.name}
Specialization: {specialization.name}
Difficulty: {difficulty}
Type: {simulation_type}
Duration: {duration_weeks} weeks
Language: {language.upper()}

Generate a simulation that:
1. Is realistic and relevant to the profession
2. Has progressive difficulty (beginner -> intermediate -> advanced phases)
3. Includes meaningful consequences for decisions
4. Provides clear learning objectives
5. Has 4-8 phases for a complete experience
6. Includes at least 2 possible endings based on performance

Respond with valid JSON following this structure:
{
    "title": "Simulation title",
    "title_ar": "Arabic title",
    "description": "2-3 sentence description",
    "description_ar": "Arabic description",
    "scenario_context": {"en": "...", "ar": "..."},
    "learner_role": {"title": "...", "title_ar": "...", "responsibilities": [...], "constraints": {...}},
    "resources_config": [{"id": "...", "name": "...", "name_ar": "...", "icon": "...", "initial_value": 100, "min": 0, "max": 100, "unit": "...", "visual_type": "..."}],
    "personas": [{"id": "...", "name": "...", "name_ar": "...", "role": "...", "personality_traits": [...], "communication_style": "..."}],
    "endings": [{"id": "...", "title": "...", "title_ar": "...", "description": "...", "description_ar": "...", "grade": "...", "xp_multiplier": 1.0}],
    "random_events": [{"id": "...", "trigger": "...", "probability": 0.3, "title": "...", "title_ar": "...", "description": "...", "description_ar": "...", "impact": {...}}],
    "xp_reward": 150,
    "estimated_minutes": 30,
    "phases": [
        {
            "id": "phase_1",
            "title": "Phase title",
            "title_ar": "Arabic title",
            "narrative_prompt": "What the AI should generate for narrative",
            "input_mode": "choices|open_ended|code|conversation|hybrid",
            "available_actions": [{"id": "action1", "label": "Action label", "label_ar": "Arabic label"}],
            "evaluation_criteria": [{"criterion": "...", "weight": 1, "description": "..."}],
            "transitions": {"action1": "phase_2", "default": "phase_2"},
            "is_terminal": false,
            "max_phase_score": 20,
            "order": 1
        },
        ...
    ]
}

CRITICAL: Generate ALL text in {language.upper()} language.
For Arabic: include both English and Arabic text fields.
For English: leave Arabic fields empty or as empty strings.

Respond ONLY with valid JSON."""

        user_message = f"""
Generate a {difficulty} level {simulation_type} simulation for {specialization.name} in the {domain.name} domain.

{"Additional Context: " + scenario_context if scenario_context else ""}

Learning Objectives:
{chr(10).join(f"- {obj}" for obj in learning_objectives) if learning_objectives else "- General professional skills in this area"}

Duration: {duration_weeks} weeks
Requirements:
- {4 if difficulty == 'beginner' else 6 if difficulty == 'intermediate' else 8} phases
- Progressive difficulty throughout
- Realistic professional scenario
- Meaningful decision points
- Clear learning outcomes

Generate complete simulation template now."""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.7,
            max_tokens=4000
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Failed to parse simulation template: {e}")
            # Return fallback template
            return {
                "title": f"{specialization.name} Simulation",
                "title_ar": f"محاكاة {specialization.name}",
                "description": f"A professional simulation for learning {specialization.name} in the {domain.name} domain.",
                "description_ar": f"محاكاة مهنية لتعلم {specialization.name} في مجال {domain.name}",
                "scenario_context": {"en": scenario_context, "ar": f"سياق محاكاة: {scenario_context}" if scenario_context else ""},
                "learner_role": {"title": "Learner", "title_ar": "المتعلم", "responsibilities": [], "constraints": {}},
                "resources_config": [],
                "personas": [],
                "endings": [
                    {"id": "excellent", "title": "Excellent Outcome", "title_ar": "نتيجة ممتازة", "description": "You have demonstrated excellent skills.", "description_ar": "لقد أظهرت مهارات ممتازة.", "grade": "A", "xp_multiplier": 1.5},
                    {"id": "good", "title": "Good Outcome", "title_ar": "نتيجة جيدة", "description": "You performed well.", "description_ar": "لقد أديت بشكل جيد.", "grade": "B", "xp_multiplier": 1.0},
                    {"id": "poor", "title": "Needs Improvement", "title_ar": "تحتاج للتحسين", "description": "You made some good decisions but could improve.", "description_ar": "لقد اتخذت بعض القرارات الجيدة ولكن يمكنك التحسن.", "grade": "C", "xp_multiplier": 0.8}
                ],
                "random_events": [],
                "xp_reward": 150,
                "estimated_minutes": 30,
                "phases": [
                    {"id": "phase_1", "title": "Introduction", "title_ar": "مقدمة", "narrative_prompt": "Introduce the simulation scenario.", "input_mode": "choices", "available_actions": [{"id": "continue", "label": "Continue", "label_ar": "استمرار"}], "evaluation_criteria": [], "transitions": {"default": "phase_2"}, "is_terminal": False, "max_phase_score": 20, "order": 1},
                    {"id": "phase_2", "title": "Main Challenge", "title_ar": "التحدي الرئيسي", "narrative_prompt": "Present the main challenge.", "input_mode": "choices", "available_actions": [{"id": "action1", "label": "Option 1", "label_ar": "خيار 1"}, {"id": "action2", "label": "Option 2", "label_ar": "خيار 2"}], "evaluation_criteria": [], "transitions": {"default": "phase_3"}, "is_terminal": False, "max_phase_score": 20, "order": 2},
                    {"id": "phase_3", "title": "Conclusion", "title_ar": "الخاتمة", "narrative_prompt": "Conclude the simulation.", "input_mode": "choices", "available_actions": [{"id": "finish", "label": "Finish", "label_ar": "إنهاء"}], "evaluation_criteria": [], "transitions": {}, "is_terminal": True, "max_phase_score": 20, "order": 3}
                ]
            }

    def generate_simulation_template(
        self,
        domain: str,
        specialization: str,
        difficulty: str = 'intermediate',
        simulation_type: str = 'scenario',
        learning_objectives: List[str] = None,
        scenario_context: str = '',
        language: str = 'en'
    ) -> Dict[str, Any]:
        """
        Generate a complete simulation template using AI.
        
        Args:
            domain: The domain (e.g., 'marketing', 'ai-ml', 'programming')
            specialization: The specialization (e.g., 'Performance Marketing', 'Prompt Engineering')
            difficulty: beginner, intermediate, or advanced
            simulation_type: scenario, debug, incident, conversation, campaign, case_study, audit, build
            learning_objectives: List of learning objectives
            scenario_context: Additional context for the scenario
            language: Response language
            
        Returns:
            Complete simulation template data with title, phases, endings, etc.
        """
        learning_objectives = learning_objectives or []
        
        system_prompt = f"""You are an expert simulation designer for professional education.
Create high-quality, engaging simulations that teach real-world professional skills.

Domain: {domain}
Specialization: {specialization}
Difficulty: {difficulty}
Type: {simulation_type}
Language: {language.upper()}

Generate a simulation that:
1. Is realistic and relevant to the profession
2. Has progressive difficulty (beginner -> intermediate -> advanced phases)
3. Includes meaningful consequences for decisions
4. Provides clear learning objectives
5. Has 4-8 phases for a complete experience
6. Includes at least 2 possible endings based on performance

Respond with valid JSON following this structure:
{
    "title": "Simulation title",
    "title_ar": "Arabic title",
    "slug": "simulation-slug",
    "description": "2-3 sentence description",
    "description_ar": "Arabic description",
    "learning_objectives": ["objective 1", "..."],
    "target_skills": ["skill 1", "skill 2", "..."],
    "scenario_context": "Additional context if provided",
    "xp_reward": 150,
    "completion_time_minutes": 30,
    "phases": [
        {
            "phase_id": 1,
            "title": "Phase title",
            "title_ar": "Arabic title",
            "narrative_prompt": "What the AI should generate for narrative",
            "static_narrative": "Static narrative if no AI generation needed",
            "static_narrative_ar": "Arabic static narrative",
            "input_mode": "decision|text|text-area",
            "available_actions": [
                {"id": "action1", "label": "Action label", "label_ar": "Arabic label"}
            ],
            "transitions": {"action1": 2, "default": 2},
            "max_phase_score": 100,
            "time_limit_seconds": 300,
            "is_terminal": false
        },
        ...
    ],
    "endings": [
        {
            "id": "excellent",
            "title": "Excellent Outcome",
            "title_ar": "Arabic title",
            "description": "Description of excellent ending",
            "description_ar": "Arabic description",
            "grade": "A",
            "xp_multiplier": 1.5
        },
        {
            "id": "good",
            "title": "Good Outcome",
            "title_ar": "Arabic title",
            "description": "Description of good ending",
            "description_ar": "Arabic description",
            "grade": "B",
            "xp_multiplier": 1.0
        },
        {
            "id": "poor",
            "title": "Needs Improvement",
            "title_ar": "Arabic title",
            "description": "Description of poor ending",
            "description_ar": "Arabic description",
            "grade": "C",
            "xp_multiplier": 0.8
        }
    ]
}

CRITICAL: Generate ALL text in {language.upper()} language.
For Arabic: include both English and Arabic text fields.
For English: leave Arabic fields empty or as empty strings.

Respond ONLY with valid JSON."""

        user_message = f"""
Generate a {difficulty} level {simulation_type} simulation for {specialization} in the {domain} domain.

{"Additional Context: " + scenario_context if scenario_context else ""}

Learning Objectives:
{chr(10).join(f"- {obj}" for obj in learning_objectives) if learning_objectives else "- General professional skills in this area"}

Requirements:
- {4 if difficulty == 'beginner' else 6 if difficulty == 'intermediate' else 8} phases
- Progressive difficulty throughout
- Realistic professional scenario
- Meaningful decision points
- Clear learning outcomes

Generate complete simulation template now."""

        response_text = self._call_model(
            model_id=self.PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.7,
            max_tokens=4000
        )

        try:
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Failed to parse simulation template: {e}")
            # Return fallback template
            return {
                "title": f"{specialization} Simulation",
                "title_ar": f"محاكاة {specialization}",
                "slug": f"{domain}-{specialization.lower().replace(' ', '-')}",
                "description": f"A professional simulation for learning {specialization} in the {domain} domain.",
                "description_ar": f"محاكاة مهنية لتعلم {specialization} في مجال {domain}",
                "learning_objectives": learning_objectives or ["Learn professional skills in this area"],
                "target_skills": [specialization],
                "scenario_context": scenario_context,
                "xp_reward": 150,
                "completion_time_minutes": 30,
                "phases": [
                    {
                        "phase_id": 1,
                        "title": "Introduction",
                        "title_ar": "مقدمة",
                        "narrative_prompt": "Introduce the simulation scenario and set the context.",
                        "static_narrative": "",
                        "static_narrative_ar": "",
                        "input_mode": "decision",
                        "available_actions": [{"id": "continue", "label": "Continue", "label_ar": "استمرار"}],
                        "transitions": {"continue": 2, "default": 2},
                        "max_phase_score": 50,
                        "time_limit_seconds": 60,
                        "is_terminal": False
                    },
                    {
                        "phase_id": 2,
                        "title": "Main Challenge",
                        "title_ar": "التحدي الرئيسي",
                        "narrative_prompt": "Present the main challenge or problem to solve.",
                        "static_narrative": "",
                        "static_narrative_ar": "",
                        "input_mode": "decision",
                        "available_actions": [{"id": "action1", "label": "Option 1", "label_ar": "خيار 1"}, {"id": "action2", "label": "Option 2", "label_ar": "خيار 2"}],
                        "transitions": {"action1": 3, "action2": 3, "default": 3},
                        "max_phase_score": 100,
                        "time_limit_seconds": 300,
                        "is_terminal": False
                    },
                    {
                        "phase_id": 3,
                        "title": "Conclusion",
                        "title_ar": "الخاتمة",
                        "narrative_prompt": "Conclude the simulation and present the outcome based on performance.",
                        "static_narrative": "",
                        "static_narrative_ar": "",
                        "input_mode": "decision",
                        "available_actions": [{"id": "finish", "label": "Finish", "label_ar": "إنهاء"}],
                        "transitions": {"finish": 4, "default": 4},
                        "max_phase_score": 50,
                        "time_limit_seconds": 60,
                        "is_terminal": True
                    }
                ],
                "endings": [
                    {
                        "id": "excellent",
                        "title": "Excellent Outcome",
                        "title_ar": "نتيجة ممتازة",
                        "description": "You have demonstrated excellent skills and achieved outstanding results.",
                        "description_ar": "لقد أظهرت مهارات ممتازة وحققت نتائج مذهلة.",
                        "grade": "A",
                        "xp_multiplier": 1.5
                    },
                    {
                        "id": "good",
                        "title": "Good Outcome",
                        "title_ar": "نتيجة جيدة",
                        "description": "You performed well and achieved solid results.",
                        "description_ar": "لقد أديت بشكل جيد وحققت نتائج جيدة.",
                        "grade": "B",
                        "xp_multiplier": 1.0
                    },
                    {
                        "id": "poor",
                        "title": "Needs Improvement",
                        "title_ar": "تحتاج للتحسين",
                        "description": "You made some good decisions but could improve in several areas.",
                        "description_ar": "لقد اتخذت بعض القرارات الجيدة ولكن يمكنك التحسن في عدة مجالات.",
                        "grade": "C",
                        "xp_multiplier": 0.8
                    }
                ]
            }


# Singleton instance
_simulation_ai_service = None


def get_simulation_ai_service() -> SimulationAIService:
    """Get or create singleton instance."""
    global _simulation_ai_service
    if _simulation_ai_service is None:
        _simulation_ai_service = SimulationAIService()
    return _simulation_ai_service
