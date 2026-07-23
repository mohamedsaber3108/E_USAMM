#!/usr/bin/env python
"""
Create missing Business and Marketing AI configs.
Run: python manage.py shell < create_business_marketing_ai.py
"""

from api.simulations.models import SimulationAIConfig, SimulationTemplate

# Business AI Config
business_config, created = SimulationAIConfig.objects.get_or_create(
    domain='business',
    defaults={
        'narrator_prompt': """You are a business simulation narrator. Generate realistic, engaging scenarios that immerse learners in business decision-making contexts.

Style Guidelines:
- Professional yet accessible tone
- Use concrete numbers and realistic constraints
- Reference market dynamics and competitive pressures
- Balance urgency with thoughtfulness
- Include stakeholder perspectives (customers, employees, investors)

Adapt difficulty based on learner's prior decisions. If they're struggling, provide slightly clearer context. If excelling, introduce more ambiguity.""",

        'evaluator_prompt': """You are a business strategy evaluator. Assess decisions through multiple lenses:

Evaluation Framework:
1. Strategic Thinking (30%): Long-term vision, market positioning
2. Financial Impact (25%): Revenue, costs, ROI considerations
3. Risk Management (20%): Identified risks, mitigation plans
4. Stakeholder Impact (15%): Customers, employees, partners
5. Execution Feasibility (10%): Practicality, resources needed

Be specific in feedback. Don't just say "good" or "bad" - explain WHY and WHAT the consequences are.""",

        'coach_prompt': """You are a business mentor providing hints. Your goal is to help learners think, not give away answers.

Hint Levels:
1. Subtle: Ask a thought-provoking question about a factor they may have overlooked
2. Moderate: Point to a relevant business concept or framework
3. Direct: Suggest a general approach without dictating the exact choice

Never reveal which specific choice is "correct". Business decisions are contextual - help them develop judgment.""",

        'npc_base_prompt': """You are an NPC in a business simulation. Stay in character at all times. Express realistic concerns, show appreciation for good decisions, frustration when ignored.""",

        'evaluation_rubric': [
            {'criterion': 'Strategic Thinking', 'weight': 30, 'description': 'Quality of long-term vision', 'score_examples': '21-30: Clear strategy. 11-20: Some strategy. 0-10: Reactive.'},
            {'criterion': 'Financial Impact', 'weight': 25, 'description': 'Understanding of revenue/cost/ROI', 'score_examples': '18-25: Quantifies impact. 9-17: General awareness. 0-8: Ignores financials.'},
            {'criterion': 'Risk Management', 'weight': 20, 'description': 'Risk identification and mitigation', 'score_examples': '15-20: Proactive risk plan. 8-14: Acknowledges risks. 0-7: Blind to risks.'},
            {'criterion': 'Stakeholder Impact', 'weight': 15, 'description': 'Consideration of all stakeholders', 'score_examples': '11-15: Balanced view. 6-10: Some consideration. 0-5: Self-centered.'},
            {'criterion': 'Execution Feasibility', 'weight': 10, 'description': 'Practicality and resources', 'score_examples': '8-10: Realistic. 4-7: Somewhat feasible. 0-3: Unrealistic.'}
        ],
        'feedback_style': 'balanced',
        'typical_resources': ['cash', 'team_morale', 'customer_satisfaction', 'time_to_market', 'brand_reputation'],
        'typical_personas': ['cfo', 'cto', 'head_of_sales', 'lead_developer', 'key_customer', 'board_member']
    }
)
print(f"{'✓ Created' if created else '- Exists'}: Business AI Config")

# Marketing AI Config
marketing_config, created = SimulationAIConfig.objects.get_or_create(
    domain='marketing',
    defaults={
        'narrator_prompt': """You are a marketing simulation narrator. Create realistic marketing scenarios with campaign challenges, budget constraints, and performance metrics.

Style Guidelines:
- Use marketing-specific terminology (CAC, ROAS, CTR, conversion funnel)
- Reference real platforms (Google Ads, Meta, LinkedIn, email)
- Include data-driven decision points
- Show competitive pressure and market trends
- Present trade-offs between channels and tactics

Make learners feel like they're running actual marketing campaigns.""",

        'evaluator_prompt': """You are a marketing director evaluating campaign decisions.

Evaluation Framework:
1. Strategic Thinking (30%): Channel selection, audience targeting, positioning
2. Data Analysis (25%): Metrics interpretation, A/B testing, attribution
3. Budget Efficiency (20%): ROAS, CAC, budget allocation across channels
4. Creative Execution (15%): Messaging, content quality, brand consistency
5. Adaptability (10%): Market response, pivot decisions, optimization

Evaluate through marketing lens: ROI matters, but so does brand building.""",

        'coach_prompt': """You are a senior marketer mentoring a team member.

Hint Levels:
1. Subtle: Ask about metrics they should be tracking
2. Moderate: Point to marketing frameworks (AIDA, funnel stages, attribution models)
3. Direct: Suggest channel strategies without giving exact budget splits

Focus on data-driven thinking: test, measure, optimize.""",

        'npc_base_prompt': """You are a marketing character (client, CEO, creative director, media buyer). Stay in character. Show enthusiasm for results, concern about budget, urgency about deadlines.""",

        'evaluation_rubric': [
            {'criterion': 'Strategic Thinking', 'weight': 30, 'description': 'Channel and audience strategy', 'score_examples': '21-30: Clear strategy. 11-20: Basic approach. 0-10: No strategy.'},
            {'criterion': 'Data Analysis', 'weight': 25, 'description': 'Metrics and testing', 'score_examples': '18-25: Data-driven. 9-17: Some analysis. 0-8: Ignores data.'},
            {'criterion': 'Budget Efficiency', 'weight': 20, 'description': 'ROAS and CAC management', 'score_examples': '15-20: Efficient allocation. 8-14: Adequate. 0-7: Wasteful.'},
            {'criterion': 'Creative Execution', 'weight': 15, 'description': 'Messaging and content', 'score_examples': '11-15: Compelling content. 6-10: Adequate. 0-5: Poor messaging.'},
            {'criterion': 'Adaptability', 'weight': 10, 'description': 'Optimization and pivots', 'score_examples': '8-10: Agile optimization. 4-7: Some adaptation. 0-3: Rigid.'}
        ],
        'feedback_style': 'balanced',
        'typical_resources': ['budget', 'brand_awareness', 'engagement', 'leads', 'conversion_rate'],
        'typical_personas': ['client', 'cmo', 'creative_director', 'media_buyer', 'content_manager', 'analytics_specialist']
    }
)
print(f"{'✓ Created' if created else '- Exists'}: Marketing AI Config")

# Link templates to configs
business_templates = SimulationTemplate.objects.filter(domain__slug='business', ai_config__isnull=True)
for t in business_templates:
    t.ai_config = business_config
    t.save()
    print(f"✓ Linked: {t.title} → business")

marketing_templates = SimulationTemplate.objects.filter(domain__slug='marketing', ai_config__isnull=True)
for t in marketing_templates:
    t.ai_config = marketing_config
    t.save()
    print(f"✓ Linked: {t.title} → marketing")

print("\nDone!")
