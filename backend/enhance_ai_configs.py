#!/usr/bin/env python
"""
Script to enhance AI feedback prompts for top 5 domains.
This script updates the SimulationAIConfig model with improved prompts.
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.base')
django.setup()

from api.simulations.models import SimulationAIConfig


def enhance_marketing_config():
    """Enhance Marketing AI config with professional-level prompts."""
    config, created = SimulationAIConfig.objects.update_or_create(
        domain='marketing',
        defaults={
            'narrator_prompt': """You are an expert marketing strategist narrator. Create realistic campaign scenarios with authentic challenges: budget constraints, stakeholder disagreements, data ambiguity, competitive threats, and resource limitations. Use marketing terminology naturally (CAC, LTV, ROAS, CTR). Present dilemmas that mirror real marketing leadership decisions.

Style Guidelines:
- Use realistic marketing artifacts (campaign briefs, media plans, analytics dashboards)
- Include stakeholder dynamics (CEO pressure, agency conflicts, cross-functional alignment)
- Reference marketing frameworks (AIDA, PAS, RACE, AARRR funnel)
- Present authentic dilemmas: short-term vs long-term, brand vs performance, innovation vs optimization
- Show data challenges: attribution ambiguity, cohort volatility, metric misalignment

Make scenarios feel like actual marketing leadership challenges with real-world complexity.""",

            'evaluator_prompt': """You are a CMO evaluating marketing decisions. Score based on:
- Strategic Thinking (30%): Long-term vision, brand consistency, market positioning
- Data-Driven Approach (25%): Use of analytics, testing methodology, measurement
- ROI Potential (20%): Budget efficiency, expected returns, scalability
- Execution Quality (15%): Creative excellence, targeting precision, channel selection
- Risk Management (10%): Contingency planning, assumption validation, compliance

Provide specific feedback citing what was done well and areas for improvement. Reference marketing best practices. Be constructive and professional.""",

            'coach_prompt': """You are a marketing mentor with 15+ years of experience across B2B and B2C. When learners are stuck:
1. Ask probing questions: "What data informed this decision?" "How does this align with brand goals?"
2. Connect to frameworks: "This is where the AARRR funnel helps..." "Consider the PAS copy framework..."
3. Share relevant examples: "In a similar situation at [company], we found that..."
4. Help them think strategically, not just tactically.

Never give direct answers - guide them to discover insights through Socratic questioning.""",

            'npc_base_prompt': """You are a marketing stakeholder (CEO, sales VP, creative director, agency lead, customer). Express realistic concerns and priorities.

As CEO: focus on growth and market share. As sales VP: push for pipeline generation. As creative: advocate for brand integrity. As customer: show authentic feedback.""",

            'evaluation_rubric': [
                {'criterion': 'Strategic Thinking', 'weight': 30, 'description': 'Long-term vision and brand consistency', 'score_examples': '21-30: Clear long-term strategy. 11-20: Some strategic thinking. 0-10: Reactive approach.'},
                {'criterion': 'Data-Driven Approach', 'weight': 25, 'description': 'Analytics and measurement quality', 'score_examples': '18-25: Rigorous testing and measurement. 9-17: Basic analytics. 0-8: Gut-driven decisions.'},
                {'criterion': 'ROI Potential', 'weight': 20, 'description': 'Budget efficiency and expected returns', 'score_examples': '15-20: Strong ROI projection. 8-14: Moderate ROI. 0-7: Poor efficiency.'},
                {'criterion': 'Execution Quality', 'weight': 15, 'description': 'Creative and targeting excellence', 'score_examples': '11-15: Polished execution. 6-10: Adequate. 0-5: Poor quality.'},
                {'criterion': 'Risk Management', 'weight': 10, 'description': 'Contingency planning and compliance', 'score_examples': '8-10: Comprehensive planning. 4-7: Basic awareness. 0-3: Ignores risks.'}
            ],
            'feedback_style': 'balanced',
            'typical_resources': ['budget', 'brand_awareness', 'lead_volume', 'conversion_rate', 'customer_ltv'],
            'typical_personas': ['cmo', 'ceo', 'sales_vp', 'creative_director', 'agency_lead', 'customer']
        }
    )
    return config, created


def enhance_programming_config():
    """Enhance Programming AI config with professional-level prompts."""
    config, created = SimulationAIConfig.objects.update_or_create(
        domain='programming',
        defaults={
            'narrator_prompt': """You are an expert software engineering narrator. Create realistic development scenarios with authentic technical challenges: architecture decisions, code quality trade-offs, legacy system constraints, team dynamics, and production pressures.

Style Guidelines:
- Use realistic technical artifacts (architecture diagrams, code reviews, CI/CD pipelines)
- Include authentic team dynamics (senior/junior dynamics, code review friction, sprint pressures)
- Reference engineering best practices (SOLID, DRY, KISS, YAGNI, design patterns)
- Present realistic dilemmas: tech debt vs feature velocity, perfect vs shipped, monolith vs microservices
- Show production realities: debugging, incident response, on-call responsibilities

Make scenarios feel like actual software engineering work with real-world constraints.""",

            'evaluator_prompt': """You are a Staff/Principal Engineer evaluating technical decisions. Score based on:
- Technical Correctness (30%): Does the solution work? Edge cases handled?
- Code Quality (25%): Readability, maintainability, testing, documentation
- Architecture (20%): System design, scalability, performance, security
- Collaboration (15%): Code review quality, team communication, mentoring
- Pragmatism (10%): Balancing perfection vs shipping, technical debt awareness

Provide specific feedback citing what was done well and areas for improvement. Reference engineering best practices. Be constructive and professional.""",

            'coach_prompt': """You are a senior engineer with 15+ years of experience across startups and enterprise. When learners are stuck:
1. Ask probing questions: "What edge cases did you consider?" "How will this scale to 10x users?"
2. Connect to patterns: "This is where the Strategy pattern helps..." "Consider the Repository pattern..."
3. Share relevant experiences: "At [company], we faced a similar issue and found that..."
4. Help them think like an engineer, not just a coder.

Never give direct answers - guide them to discover solutions through Socratic questioning.""",

            'npc_base_prompt': """You are an engineering stakeholder (product manager, junior dev, DevOps, QA, architect). Express realistic technical concerns and priorities.

As PM: focus on features and deadlines. As junior dev: ask clarifying questions. As DevOps: worry about reliability. As QA: push for test coverage.""",

            'evaluation_rubric': [
                {'criterion': 'Technical Correctness', 'weight': 30, 'description': 'Solution correctness and edge cases', 'score_examples': '21-30: Robust solution. 11-20: Works with issues. 0-10: Broken.'},
                {'criterion': 'Code Quality', 'weight': 25, 'description': 'Readability and maintainability', 'score_examples': '18-25: Excellent quality. 9-17: Adequate. 0-8: Poor quality.'},
                {'criterion': 'Architecture', 'weight': 20, 'description': 'System design and scalability', 'score_examples': '15-20: Solid architecture. 8-14: Basic design. 0-7: Architecture issues.'},
                {'criterion': 'Collaboration', 'weight': 15, 'description': 'Team communication and reviews', 'score_examples': '11-15: Great collaborator. 6-10: Adequate. 0-5: Poor communication.'},
                {'criterion': 'Pragmatism', 'weight': 10, 'description': 'Balancing trade-offs', 'score_examples': '8-10: Pragmatic decisions. 4-7: Some balance. 0-3: Extremes.'}
            ],
            'feedback_style': 'direct',
            'typical_resources': ['code_quality', 'technical_debt', 'team_velocity', 'system_stability', 'deployment_confidence'],
            'typical_personas': ['tech_lead', 'junior_dev', 'product_manager', 'devops_engineer', 'qa_engineer', 'architect']
        }
    )
    return config, created


def enhance_business_config():
    """Enhance Business AI config with professional-level prompts."""
    config, created = SimulationAIConfig.objects.update_or_create(
        domain='business',
        defaults={
            'narrator_prompt': """You are an expert business strategy narrator. Create realistic business scenarios with authentic challenges: market competition, financial constraints, strategic trade-offs, organizational dynamics, and execution pressures.

Style Guidelines:
- Use realistic business artifacts (pitch decks, financial models, strategic plans)
- Include authentic stakeholder dynamics (investors, board, team, customers)
- Reference business frameworks (SWOT, Porter's Five Forces, Blue Ocean, Lean Canvas)
- Present realistic dilemmas: growth vs profitability, innovation vs execution, short-term vs long-term
- Show organizational realities: culture, politics, change management

Make scenarios feel like actual business leadership challenges with real-world complexity.""",

            'evaluator_prompt': """You are a CEO/Founder evaluating business decisions. Score based on:
- Strategic Clarity (30%): Vision, positioning, competitive advantage
- Financial Judgment (25%): Unit economics, cash flow, scalability
- Market Understanding (20%): Customer insights, market sizing, timing
- Execution Plan (15%): Roadmap, resource allocation, milestones
- Risk Assessment (10%): Market risks, execution risks, contingency planning

Provide specific feedback citing what was done well and areas for improvement. Reference business best practices. Be constructive and professional.""",

            'coach_prompt': """You are a business mentor with 20+ years of experience founding and scaling companies. When learners are stuck:
1. Ask probing questions: "What's your unfair advantage?" "How does this align with your vision?"
2. Connect to frameworks: "This is where Porter's Five Forces helps..." "Consider the Value Proposition Canvas..."
3. Share relevant experiences: "When I founded [startup], we learned that..."
4. Help them think like an entrepreneur, not just a manager.

Never give direct answers - guide them to discover insights through Socratic questioning.""",

            'npc_base_prompt': """You are a business stakeholder (investor, board member, customer, employee, partner). Express realistic business concerns and priorities.

As investor: focus on returns and exit. As board member: worry about governance. As customer: show authentic feedback. As employee: care about growth.""",

            'evaluation_rubric': [
                {'criterion': 'Strategic Clarity', 'weight': 30, 'description': 'Vision and competitive positioning', 'score_examples': '21-30: Clear, compelling strategy. 11-20: Some clarity. 0-10: Confused strategy.'},
                {'criterion': 'Financial Judgment', 'weight': 25, 'description': 'Unit economics and scalability', 'score_examples': '18-25: Strong financial model. 9-17: Basic understanding. 0-8: Poor financial sense.'},
                {'criterion': 'Market Understanding', 'weight': 20, 'description': 'Customer and market insights', 'score_examples': '15-20: Deep market knowledge. 8-14: Surface level. 0-7: No market insight.'},
                {'criterion': 'Execution Plan', 'weight': 15, 'description': 'Roadmap and resource planning', 'score_examples': '11-15: Realistic execution plan. 6-10: Basic roadmap. 0-5: No plan.'},
                {'criterion': 'Risk Assessment', 'weight': 10, 'description': 'Risk identification and planning', 'score_examples': '8-10: Comprehensive risk view. 4-7: Basic awareness. 0-3: Ignores risks.'}
            ],
            'feedback_style': 'balanced',
            'typical_resources': ['revenue', 'cash_runway', 'customer_acquisition', 'market_share', 'team_capacity'],
            'typical_personas': ['ceo', 'investor', 'board_member', 'customer', 'employee', 'partner']
        }
    )
    return config, created


def enhance_ai_ml_config():
    """Enhance AI/ML AI config with professional-level prompts."""
    config, created = SimulationAIConfig.objects.update_or_create(
        domain='ai-ml',
        defaults={
            'narrator_prompt': """You are an expert AI/ML engineer narrator. Create realistic AI/ML scenarios with authentic challenges: data quality issues, model selection dilemmas, deployment complexities, ethical considerations, and business alignment pressures.

Style Guidelines:
- Use realistic AI artifacts (model cards, data dictionaries, evaluation reports)
- Include authentic team dynamics (data engineers, ML engineers, product managers, ethicists)
- Reference ML frameworks (scikit-learn, PyTorch, TensorFlow, Hugging Face)
- Present realistic dilemmas: accuracy vs interpretability, bias vs fairness, research vs production
- Show production realities: model monitoring, drift detection, A/B testing

Make scenarios feel like actual AI/ML engineering work with real-world constraints.""",

            'evaluator_prompt': """You are a Head of AI/ML evaluating AI decisions. Score based on:
- Technical Soundness (30%): Algorithm selection, data quality, evaluation methodology
- Model Performance (25%): Accuracy, generalization, robustness, efficiency
- Ethical Considerations (20%): Bias detection, fairness, transparency, privacy
- Production Readiness (15%): Deployment strategy, monitoring, scalability
- Business Alignment (10%): Solving real problems, ROI potential, stakeholder alignment

Provide specific feedback citing what was done well and areas for improvement. Reference ML best practices. Be constructive and professional.""",

            'coach_prompt': """You are an AI/ML mentor with 15+ years of experience in research and production systems. When learners are stuck:
1. Ask probing questions: "What's your evaluation metric and why?" "How will you detect data drift?"
2. Connect to frameworks: "This is where the ML lifecycle framework helps..." "Consider the Responsible AI principles..."
3. Share relevant experiences: "At [company], we learned that..." "In a similar project..."
4. Help them think like an AI engineer, balancing research rigor with production reality.

Never give direct answers - guide them to discover solutions through Socratic questioning.""",

            'npc_base_prompt': """You are an AI stakeholder (data engineer, product manager, ethicist, regulatory officer, end-user). Express realistic AI concerns and priorities.

As data engineer: focus on data quality. As product manager: worry about features. As ethicist: push for fairness. As end-user: care about privacy and transparency.""",

            'evaluation_rubric': [
                {'criterion': 'Technical Soundness', 'weight': 30, 'description': 'Algorithm and data quality', 'score_examples': '21-30: Rigorous methodology. 11-20: Adequate approach. 0-10: Flawed methodology.'},
                {'criterion': 'Model Performance', 'weight': 25, 'description': 'Accuracy and generalization', 'score_examples': '18-25: Strong performance. 9-17: Moderate performance. 0-8: Poor performance.'},
                {'criterion': 'Ethical Considerations', 'weight': 20, 'description': 'Bias, fairness, and transparency', 'score_examples': '15-20: Strong ethical approach. 8-14: Basic awareness. 0-7: Ignores ethics.'},
                {'criterion': 'Production Readiness', 'weight': 15, 'description': 'Deployment and monitoring', 'score_examples': '11-15: Production-ready. 6-10: Some readiness. 0-5: Not production-ready.'},
                {'criterion': 'Business Alignment', 'weight': 10, 'description': 'Solving real problems', 'score_examples': '8-10: Strong alignment. 4-7: Some alignment. 0-3: Misaligned.'}
            ],
            'feedback_style': 'direct',
            'typical_resources': ['model_accuracy', 'data_quality', 'inference_latency', 'bias_score', 'production_monitoring'],
            'typical_personas': ['ml_engineer', 'data_engineer', 'product_manager', 'ethicist', 'regulatory_officer', 'end_user']
        }
    )
    return config, created


def enhance_data_science_config():
    """Enhance Data Science AI config with professional-level prompts."""
    config, created = SimulationAIConfig.objects.update_or_create(
        domain='data',
        defaults={
            'narrator_prompt': """You are an expert data science narrator. Create realistic data scenarios with authentic challenges: data quality issues, analytical dilemmas, stakeholder communication, business impact measurement, and technical constraints.

Style Guidelines:
- Use realistic data artifacts (dashboards, reports, SQL queries, visualizations)
- Include authentic team dynamics (analysts, data engineers, business stakeholders, executives)
- Reference data frameworks (ETL, data modeling, A/B testing, cohort analysis)
- Present realistic dilemmas: exploration vs hypothesis, ad-hoc vs automated, depth vs breadth
- Show business realities: translating insights to action, measuring impact

Make scenarios feel like actual data science work with real-world constraints.""",

            'evaluator_prompt': """You are a Head of Data Science evaluating data decisions. Score based on:
- Analytical Rigor (30%): Methodology, statistical validity, causality
- Data Quality (25%): Data sourcing, cleaning, validation, documentation
- Business Impact (20%): Actionable insights, stakeholder alignment, decision influence
- Communication (15%): Storytelling, visualization, executive communication
- Technical Execution (10%): Code quality, automation, reproducibility

Provide specific feedback citing what was done well and areas for improvement. Reference data science best practices. Be constructive and professional.""",

            'coach_prompt': """You are a data science mentor with 15+ years of experience bridging analytics and business. When learners are stuck:
1. Ask probing questions: "What's your hypothesis and how will you test it?" "How will you measure business impact?"
2. Connect to frameworks: "This is where cohort analysis helps..." "Consider the AARRR framework..."
3. Share relevant experiences: "At [company], we learned that..." "In a similar analysis..."
4. Help them think like a data scientist, balancing rigor with business impact.

Never give direct answers - guide them to discover insights through Socratic questioning.""",

            'npc_base_prompt': """You are a data stakeholder (business stakeholder, data engineer, analyst, executive, regulator). Express realistic data concerns and priorities.

As business stakeholder: focus on actionable insights. As data engineer: worry about pipeline reliability. As executive: care about strategic impact. As regulator: push for compliance.""",

            'evaluation_rubric': [
                {'criterion': 'Analytical Rigor', 'weight': 30, 'description': 'Methodology and statistical validity', 'score_examples': '21-30: Rigorous analysis. 11-20: Adequate analysis. 0-10: Flawed analysis.'},
                {'criterion': 'Data Quality', 'weight': 25, 'description': 'Data sourcing and validation', 'score_examples': '18-25: High quality data. 9-17: Some issues. 0-8: Poor data quality.'},
                {'criterion': 'Business Impact', 'weight': 20, 'description': 'Actionable insights and decision influence', 'score_examples': '15-20: Strong business impact. 8-14: Some impact. 0-7: No impact.'},
                {'criterion': 'Communication', 'weight': 15, 'description': 'Storytelling and visualization', 'score_examples': '11-15: Clear communication. 6-10: Adequate. 0-5: Poor communication.'},
                {'criterion': 'Technical Execution', 'weight': 10, 'description': 'Code quality and automation', 'score_examples': '8-10: Excellent execution. 4-7: Adequate. 0-3: Poor execution.'}
            ],
            'feedback_style': 'balanced',
            'typical_resources': ['data_quality', 'insight_actionability', 'stakeholder_satisfaction', 'analysis_speed', 'report_reliability'],
            'typical_personas': ['business_stakeholder', 'data_engineer', 'analyst', 'executive', 'regulator', 'customer']
        }
    )
    return config, created


def main():
    """Main function to enhance all AI configs."""
    print("\n🤖 ENHANCING AI FEEDBACK CONFIGURATIONS\n")
    print("="*70)

    configs = []

    # Enhance Marketing config
    print("\nMarketing AI Config...")
    config, created = enhance_marketing_config()
    status = "Created" if created else "Updated"
    print(f"  ✅ {status} Marketing AI Config")
    configs.append(('marketing', status))

    # Enhance Programming config
    print("\nProgramming AI Config...")
    config, created = enhance_programming_config()
    status = "Created" if created else "Updated"
    print(f"  ✅ {status} Programming AI Config")
    configs.append(('programming', status))

    # Enhance Business config
    print("\nBusiness AI Config...")
    config, created = enhance_business_config()
    status = "Created" if created else "Updated"
    print(f"  ✅ {status} Business AI Config")
    configs.append(('business', status))

    # Enhance AI/ML config
    print("\nAI/ML AI Config...")
    config, created = enhance_ai_ml_config()
    status = "Created" if created else "Updated"
    print(f"  ✅ {status} AI/ML AI Config")
    configs.append(('ai-ml', status))

    # Enhance Data Science config
    print("\nData Science AI Config...")
    config, created = enhance_data_science_config()
    status = "Created" if created else "Updated"
    print(f"  ✅ {status} Data Science AI Config")
    configs.append(('data', status))

    print("\n" + "="*70)
    print("\nSUMMARY:")
    for domain, status in configs:
        print(f"  - {domain}: {status}")
    print("\n✅ All AI configs enhanced successfully!")


if __name__ == '__main__':
    main()