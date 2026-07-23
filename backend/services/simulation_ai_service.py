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


# Singleton instance
_simulation_ai_service = None


def get_simulation_ai_service() -> SimulationAIService:
    """Get or create singleton instance."""
    global _simulation_ai_service
    if _simulation_ai_service is None:
        _simulation_ai_service = SimulationAIService()
    return _simulation_ai_service
