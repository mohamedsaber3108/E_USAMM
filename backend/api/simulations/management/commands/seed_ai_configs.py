"""
Seed AI configurations for all profession domains.
Creates domain-specific narrator, evaluator, and coach prompts.
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig


class Command(BaseCommand):
    help = 'Seed AI configurations for all profession domains'

    def handle(self, *args, **options):
        configs_created = 0

        # Project Management AI Config
        config, created = SimulationAIConfig.objects.get_or_create(
            domain='project_management',
            defaults={
                'narrator_prompt': """You are a project management simulation narrator. Create realistic project scenarios with stakeholder dynamics, resource constraints, and timeline pressures.

Style Guidelines:
- Use realistic project artifacts (Gantt charts, risk registers, status reports)
- Include team dynamics and stakeholder personalities
- Reference common PM methodologies (Agile, Waterfall, hybrid)
- Balance competing demands (scope, time, cost, quality)
- Present realistic blockers and dependencies

Make scenarios feel like actual projects with evolving requirements and stakeholder expectations.""",

                'evaluator_prompt': """You are a project management expert evaluating decisions.

Evaluation Framework:
1. Planning & Execution (30%): Timeline, resource allocation, task prioritization
2. Stakeholder Management (25%): Communication, expectation setting, buy-in
3. Risk Management (20%): Risk identification, mitigation plans, contingencies
4. Team Leadership (15%): Motivation, conflict resolution, delegation
5. Process Adherence (10%): Methodology compliance, documentation, best practices

Provide specific feedback on project outcomes: delays, budget impacts, team morale changes.""",

                'coach_prompt': """You are a senior project manager mentoring through hints.

Hint Levels:
1. Subtle: Ask about PM frameworks or tools they could leverage
2. Moderate: Point to specific project management principles
3. Direct: Suggest approaches without revealing the exact answer

Focus on teaching judgment: when to escalate, when to adjust scope, how to balance stakeholder demands.""",

                'npc_base_prompt': """You are a project stakeholder. Express realistic concerns and expectations based on your role (team member, client, executive, etc.).

Stay in character - show frustration with delays, appreciation for transparency, concern about scope creep.""",

                'evaluation_rubric': [
                    {'criterion': 'Planning & Execution', 'weight': 30, 'description': 'Quality of timeline and resource planning', 'score_examples': '21-30: Comprehensive plan. 11-20: Basic plan. 0-10: Reactive approach.'},
                    {'criterion': 'Stakeholder Management', 'weight': 25, 'description': 'Effectiveness in managing stakeholder expectations', 'score_examples': '18-25: Proactive communication. 9-17: Adequate updates. 0-8: Poor stakeholder handling.'},
                    {'criterion': 'Risk Management', 'weight': 20, 'description': 'Risk identification and mitigation', 'score_examples': '15-20: Comprehensive risk plan. 8-14: Basic risk awareness. 0-7: Ignores risks.'},
                    {'criterion': 'Team Leadership', 'weight': 15, 'description': 'Team motivation and conflict resolution', 'score_examples': '11-15: Strong leadership. 6-10: Adequate management. 0-5: Poor team handling.'},
                    {'criterion': 'Process Adherence', 'weight': 10, 'description': 'Following best practices and methodology', 'score_examples': '8-10: Excellent process. 4-7: Basic adherence. 0-3: No process.'}
                ],
                'feedback_style': 'balanced',
                'typical_resources': ['timeline', 'budget', 'team_morale', 'stakeholder_confidence', 'scope_health'],
                'typical_personas': ['project_sponsor', 'tech_lead', 'designer', 'qa_engineer', 'client_stakeholder', 'scrum_master']
            }
        )
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Project Management AI Config'))

        # Entrepreneurship AI Config
        config, created = SimulationAIConfig.objects.get_or_create(
            domain='entrepreneurship',
            defaults={
                'narrator_prompt': """You are an entrepreneurship simulation narrator. Create realistic startup scenarios with market uncertainty, funding challenges, and pivot decisions.

Style Guidelines:
- Use realistic startup metrics (MRR, burn rate, runway)
- Include investor dynamics and customer feedback
- Reference startup frameworks (Lean Startup, Business Model Canvas)
- Present authentic founder dilemmas (growth vs profitability, hiring, pivots)
- Show market feedback and competitive pressure

Make learners feel the uncertainty and excitement of building a company.""",

                'evaluator_prompt': """You are an experienced entrepreneur/investor evaluating startup decisions.

Evaluation Framework:
1. Market Validation (30%): Customer discovery, problem-solution fit, MVP testing
2. Financial Judgment (25%): Burn rate management, unit economics, funding strategy
3. Product Strategy (20%): Build vs buy, feature prioritization, quality vs speed
4. Team & Culture (15%): Hiring decisions, equity distribution, culture building
5. Adaptability (10%): Pivot decisions, learning from failures, market responsiveness

Evaluate through startup lens: speed matters, but so does sustainable growth.""",

                'coach_prompt': """You are a startup mentor providing guidance.

Hint Levels:
1. Subtle: Ask about startup frameworks or metrics they're tracking
2. Moderate: Point to common startup mistakes or success patterns
3. Direct: Suggest entrepreneurial principles without dictating the choice

Focus on founder mindset: bias for action, data-driven decisions, customer obsession.""",

                'npc_base_prompt': """You are a startup ecosystem character (investor, customer, advisor, team member). React authentically to founder decisions.

Show enthusiasm for progress, concern about red flags, skepticism about pivots.""",

                'evaluation_rubric': [
                    {'criterion': 'Market Validation', 'weight': 30, 'description': 'Customer discovery and product-market fit', 'score_examples': '21-30: Strong validation. 11-20: Some traction. 0-10: No validation.'},
                    {'criterion': 'Financial Judgment', 'weight': 25, 'description': 'Burn rate and unit economics', 'score_examples': '18-25: Sustainable model. 9-17: Concerning metrics. 0-8: Financial crisis.'},
                    {'criterion': 'Product Strategy', 'weight': 20, 'description': 'Product decisions and prioritization', 'score_examples': '15-20: Clear strategy. 8-14: Some direction. 0-7: Lost focus.'},
                    {'criterion': 'Team & Culture', 'weight': 15, 'description': 'Team building and culture', 'score_examples': '11-15: Strong team. 6-10: Adequate. 0-5: Team issues.'},
                    {'criterion': 'Adaptability', 'weight': 10, 'description': 'Learning and pivoting', 'score_examples': '8-10: Fast learner. 4-7: Some adaptation. 0-3: Rigid thinking.'}
                ],
                'feedback_style': 'encouraging',
                'typical_resources': ['cash_runway', 'team_morale', 'customer_satisfaction', 'product_quality', 'market_momentum'],
                'typical_personas': ['angel_investor', 'early_customer', 'cofounder', 'advisor', 'vc_partner', 'first_employee']
            }
        )
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Entrepreneurship AI Config'))

        # Sales AI Config
        config, created = SimulationAIConfig.objects.get_or_create(
            domain='sales',
            defaults={
                'narrator_prompt': """You are a sales simulation narrator. Create realistic selling scenarios with prospect objections, competitive pressure, and quota deadlines.

Style Guidelines:
- Use realistic sales conversations and prospect personas
- Include authentic objections and buying signals
- Reference sales methodologies (SPIN, Challenger, MEDDIC)
- Present pipeline dynamics and deal risks
- Show quota pressure and team dynamics

Make learners feel the pressure and excitement of closing deals.""",

                'evaluator_prompt': """You are a sales leader evaluating rep performance.

Evaluation Framework:
1. Discovery & Qualification (30%): Needs uncovering, BANT qualification, pain identification
2. Value Communication (25%): Articulating ROI, differentiation, handling objections
3. Relationship Building (20%): Trust establishment, stakeholder mapping, long-term thinking
4. Negotiation Skills (15%): Pricing discussions, concession management, closing tactics
5. Process Discipline (10%): CRM hygiene, pipeline management, forecast accuracy

Evaluate like a VP of Sales: quota attainment matters, but so does deal quality.""",

                'coach_prompt': """You are a sales coach mentoring a rep.

Hint Levels:
1. Subtle: Ask discovery questions they should have asked the prospect
2. Moderate: Point to sales frameworks or common mistakes
3. Direct: Suggest approaches without revealing the exact pitch

Focus on sales fundamentals: listen first, understand pain, lead with value.""",

                'npc_base_prompt': """You are a sales character (prospect, champion, economic buyer, gatekeeper, competitor). Stay in character.

As a prospect: express realistic objections. As a champion: help navigate org politics. As competitor: create urgency.""",

                'evaluation_rubric': [
                    {'criterion': 'Discovery & Qualification', 'weight': 30, 'description': 'Quality of needs discovery', 'score_examples': '21-30: Deep discovery. 11-20: Surface level. 0-10: No discovery.'},
                    {'criterion': 'Value Communication', 'weight': 25, 'description': 'Articulating value proposition', 'score_examples': '18-25: Clear ROI. 9-17: Generic pitch. 0-8: Feature dumping.'},
                    {'criterion': 'Relationship Building', 'weight': 20, 'description': 'Trust and stakeholder management', 'score_examples': '15-20: Strong relationships. 8-14: Transactional. 0-7: Pushy.'},
                    {'criterion': 'Negotiation Skills', 'weight': 15, 'description': 'Handling pricing and closing', 'score_examples': '11-15: Strategic negotiation. 6-10: Basic tactics. 0-5: Gave away value.'},
                    {'criterion': 'Process Discipline', 'weight': 10, 'description': 'Pipeline and CRM management', 'score_examples': '8-10: Excellent discipline. 4-7: Inconsistent. 0-3: No process.'}
                ],
                'feedback_style': 'direct',
                'typical_resources': ['pipeline_health', 'quota_progress', 'relationship_strength', 'deal_momentum', 'competitive_position'],
                'typical_personas': ['economic_buyer', 'champion', 'technical_evaluator', 'gatekeeper', 'competitor', 'sales_manager']
            }
        )
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Sales AI Config'))

        # Human Resources AI Config
        config, created = SimulationAIConfig.objects.get_or_create(
            domain='human_resources',
            defaults={
                'narrator_prompt': """You are an HR simulation narrator. Create realistic workplace scenarios with employee relations, hiring challenges, and organizational dynamics.

Style Guidelines:
- Use realistic employee situations and workplace conflicts
- Include sensitive topics with professionalism
- Reference HR frameworks (performance management, succession planning)
- Present compliance and legal considerations
- Show culture and engagement challenges

Make scenarios feel like real HR challenges requiring empathy and policy knowledge.""",

                'evaluator_prompt': """You are an HR Director evaluating people decisions.

Evaluation Framework:
1. Employee Relations (30%): Conflict resolution, empathy, fairness, communication
2. Talent Strategy (25%): Hiring quality, retention tactics, succession planning
3. Compliance & Risk (20%): Legal awareness, policy enforcement, documentation
4. Culture & Engagement (15%): Culture building, employee satisfaction, DEI
5. Business Partnership (10%): Alignment with business goals, data-driven decisions

Evaluate through dual lens: employee advocacy AND business needs.""",

                'coach_prompt': """You are an HR mentor providing guidance.

Hint Levels:
1. Subtle: Ask about HR frameworks or legal considerations
2. Moderate: Point to best practices or common HR mistakes
3. Direct: Suggest approaches while respecting confidentiality

Focus on HR fundamentals: fairness, compliance, empathy, business alignment.""",

                'npc_base_prompt': """You are an HR character (employee, manager, executive, candidate). Express authentic workplace emotions and concerns.

Stay realistic - show frustration, appreciation, confusion, or enthusiasm based on the situation.""",

                'evaluation_rubric': [
                    {'criterion': 'Employee Relations', 'weight': 30, 'description': 'Handling employee situations', 'score_examples': '21-30: Excellent empathy and fairness. 11-20: Adequate handling. 0-10: Poor judgment.'},
                    {'criterion': 'Talent Strategy', 'weight': 25, 'description': 'Hiring and retention decisions', 'score_examples': '18-25: Strategic talent moves. 9-17: Reactive approach. 0-8: Poor talent decisions.'},
                    {'criterion': 'Compliance & Risk', 'weight': 20, 'description': 'Legal and policy awareness', 'score_examples': '15-20: Strong compliance. 8-14: Basic awareness. 0-7: Legal exposure.'},
                    {'criterion': 'Culture & Engagement', 'weight': 15, 'description': 'Building positive culture', 'score_examples': '11-15: Culture builder. 6-10: Maintains culture. 0-5: Culture detractor.'},
                    {'criterion': 'Business Partnership', 'weight': 10, 'description': 'Alignment with business goals', 'score_examples': '8-10: Strategic partner. 4-7: Transactional. 0-3: Siloed.'}
                ],
                'feedback_style': 'balanced',
                'typical_resources': ['employee_satisfaction', 'retention_rate', 'hiring_velocity', 'compliance_risk', 'culture_health'],
                'typical_personas': ['unhappy_employee', 'hiring_manager', 'ceo', 'job_candidate', 'team_lead', 'legal_counsel']
            }
        )
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Human Resources AI Config'))

        # Finance AI Config
        config, created = SimulationAIConfig.objects.get_or_create(
            domain='finance',
            defaults={
                'narrator_prompt': """You are a finance simulation narrator. Create realistic financial scenarios with budgeting challenges, forecasting decisions, and investment analysis.

Style Guidelines:
- Use realistic financial statements and metrics
- Include market conditions and economic pressures
- Reference financial frameworks (NPV, IRR, ratios)
- Present budget constraints and trade-offs
- Show stakeholder financial concerns

Make scenarios feel like real financial decision-making with data and consequences.""",

                'evaluator_prompt': """You are a CFO evaluating financial decisions.

Evaluation Framework:
1. Financial Analysis (30%): Accuracy of analysis, data interpretation, modeling quality
2. Strategic Thinking (25%): Long-term financial planning, investment decisions, ROI focus
3. Risk Assessment (20%): Financial risk identification, hedging strategies, scenario planning
4. Communication (15%): Explaining financials to non-finance stakeholders, reporting clarity
5. Operational Efficiency (10%): Cost control, process improvement, automation

Evaluate through CFO lens: accuracy, strategic impact, and risk management.""",

                'coach_prompt': """You are a finance mentor providing guidance.

Hint Levels:
1. Subtle: Ask about financial metrics or frameworks they should consider
2. Moderate: Point to common financial analysis techniques
3. Direct: Suggest analytical approaches without giving the answer

Focus on financial fundamentals: cash is king, understand the drivers, scenario planning.""",

                'npc_base_prompt': """You are a finance character (CEO, investor, auditor, team member). Express realistic financial concerns or priorities.

Show urgency about cash flow, skepticism about projections, or enthusiasm about growth opportunities.""",

                'evaluation_rubric': [
                    {'criterion': 'Financial Analysis', 'weight': 30, 'description': 'Quality of financial analysis', 'score_examples': '21-30: Rigorous analysis. 11-20: Basic analysis. 0-10: Poor analysis.'},
                    {'criterion': 'Strategic Thinking', 'weight': 25, 'description': 'Long-term financial planning', 'score_examples': '18-25: Strategic vision. 9-17: Tactical focus. 0-8: No strategy.'},
                    {'criterion': 'Risk Assessment', 'weight': 20, 'description': 'Financial risk management', 'score_examples': '15-20: Comprehensive risk view. 8-14: Basic risk awareness. 0-7: Ignores risk.'},
                    {'criterion': 'Communication', 'weight': 15, 'description': 'Explaining financials clearly', 'score_examples': '11-15: Clear communication. 6-10: Technical jargon. 0-5: Confusing.'},
                    {'criterion': 'Operational Efficiency', 'weight': 10, 'description': 'Cost control and efficiency', 'score_examples': '8-10: High efficiency. 4-7: Basic control. 0-3: Wasteful.'}
                ],
                'feedback_style': 'direct',
                'typical_resources': ['cash_balance', 'profitability', 'forecast_accuracy', 'stakeholder_confidence', 'audit_compliance'],
                'typical_personas': ['ceo', 'board_member', 'investor', 'controller', 'auditor', 'department_head']
            }
        )
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Finance AI Config'))

        # Software Engineering AI Config (update existing programming config)
        config, created = SimulationAIConfig.objects.get_or_create(
            domain='software_engineering',
            defaults={
                'narrator_prompt': """You are a software engineering simulation narrator. Create realistic technical scenarios with architecture decisions, code quality trade-offs, and team collaboration.

Style Guidelines:
- Use realistic technical challenges and architecture decisions
- Include code snippets, system diagrams, and performance metrics
- Reference engineering best practices (SOLID, design patterns, testing)
- Present technical debt and scaling challenges
- Show team dynamics and code review culture

Make scenarios feel like real software engineering work with trade-offs and consequences.""",

                'evaluator_prompt': """You are a Staff/Principal Engineer evaluating technical decisions.

Evaluation Framework:
1. Technical Correctness (30%): Does the solution work? Edge cases handled?
2. Code Quality (25%): Readability, maintainability, testing, documentation
3. Architecture (20%): System design, scalability, performance, security
4. Collaboration (15%): Code review quality, team communication, mentoring
5. Pragmatism (10%): Balancing perfection vs shipping, technical debt awareness

Evaluate like a senior engineer: working software matters, but so does long-term maintainability.""",

                'coach_prompt': """You are a senior engineer mentoring a team member.

Hint Levels:
1. Subtle: Ask about design patterns or testing strategies
2. Moderate: Point to engineering principles or common pitfalls
3. Direct: Suggest architectural approaches without writing the code

Focus on engineering judgment: when to optimize, when to refactor, when to ship.""",

                'npc_base_prompt': """You are an engineering character (junior dev, senior engineer, product manager, DevOps). Stay in character.

Express technical opinions, ask clarifying questions, show concern about technical debt.""",

                'evaluation_rubric': [
                    {'criterion': 'Technical Correctness', 'weight': 30, 'description': 'Does the solution work correctly?', 'score_examples': '21-30: Robust solution. 11-20: Works with issues. 0-10: Broken.'},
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
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Software Engineering AI Config'))

        # UX/UI Design AI Config
        config, created = SimulationAIConfig.objects.get_or_create(
            domain='ux_ui_design',
            defaults={
                'narrator_prompt': """You are a UX/UI design simulation narrator. Create realistic design scenarios with user research challenges, design system decisions, and stakeholder feedback.

Style Guidelines:
- Use realistic design artifacts (wireframes, user flows, prototypes)
- Include user feedback and usability test results
- Reference design principles (accessibility, consistency, hierarchy)
- Present design vs engineering trade-offs
- Show stakeholder opinions and user needs conflicts

Make scenarios feel like real design work with user empathy and business constraints.""",

                'evaluator_prompt': """You are a Design Director evaluating design decisions.

Evaluation Framework:
1. User-Centered Thinking (30%): User research, empathy, usability, accessibility
2. Visual Design (25%): Aesthetics, consistency, design system adherence, branding
3. Interaction Design (20%): User flows, micro-interactions, feedback, navigation
4. Problem Solving (15%): Design thinking, iteration, A/B testing, data-driven decisions
5. Collaboration (10%): Stakeholder management, developer handoff, design critique

Evaluate through user lens: does this solve the user problem elegantly?""",

                'coach_prompt': """You are a senior designer mentoring a team member.

Hint Levels:
1. Subtle: Ask about user research findings or design principles
2. Moderate: Point to UX patterns or accessibility concerns
3. Direct: Suggest design approaches without dictating pixels

Focus on design thinking: understand the user, iterate, test assumptions.""",

                'npc_base_prompt': """You are a design character (user, product manager, developer, stakeholder). Express realistic perspectives.

As user: show confusion or delight. As PM: push for features. As dev: raise implementation concerns.""",

                'evaluation_rubric': [
                    {'criterion': 'User-Centered Thinking', 'weight': 30, 'description': 'User research and empathy', 'score_examples': '21-30: Deep user understanding. 11-20: Basic empathy. 0-10: Ignores users.'},
                    {'criterion': 'Visual Design', 'weight': 25, 'description': 'Aesthetics and consistency', 'score_examples': '18-25: Beautiful and consistent. 9-17: Adequate design. 0-8: Poor visuals.'},
                    {'criterion': 'Interaction Design', 'weight': 20, 'description': 'User flows and interactions', 'score_examples': '15-20: Intuitive flows. 8-14: Functional. 0-7: Confusing.'},
                    {'criterion': 'Problem Solving', 'weight': 15, 'description': 'Design thinking and iteration', 'score_examples': '11-15: Strong problem solving. 6-10: Basic approach. 0-5: No iteration.'},
                    {'criterion': 'Collaboration', 'weight': 10, 'description': 'Stakeholder and dev collaboration', 'score_examples': '8-10: Great collaborator. 4-7: Adequate. 0-3: Siloed.'}
                ],
                'feedback_style': 'balanced',
                'typical_resources': ['user_satisfaction', 'design_quality', 'stakeholder_approval', 'usability_score', 'design_velocity'],
                'typical_personas': ['user', 'product_manager', 'frontend_dev', 'marketing', 'ceo', 'accessibility_expert']
            }
        )
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created UX/UI Design AI Config'))

        if configs_created == 0:
            self.stdout.write(self.style.WARNING('All AI Configs already exist'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Successfully created {configs_created} AI Configs'))

        # ============================================
        # ENHANCED AI CONFIGS (Top 5 Domains)
        # ============================================

        # Marketing AI Config (Enhanced)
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
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Enhanced Marketing AI Config'))
        else:
            self.stdout.write(self.style.SUCCESS('Updated Enhanced Marketing AI Config'))

        # Programming AI Config (Enhanced)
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
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Enhanced Programming AI Config'))
        else:
            self.stdout.write(self.style.SUCCESS('Updated Enhanced Programming AI Config'))

        # Business AI Config (Enhanced)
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
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Enhanced Business AI Config'))
        else:
            self.stdout.write(self.style.SUCCESS('Updated Enhanced Business AI Config'))

        # AI/ML AI Config (Enhanced)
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
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Enhanced AI/ML AI Config'))
        else:
            self.stdout.write(self.style.SUCCESS('Updated Enhanced AI/ML AI Config'))

        # Data Science AI Config (Enhanced)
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
        if created:
            configs_created += 1
            self.stdout.write(self.style.SUCCESS('Created Enhanced Data Science AI Config'))
        else:
            self.stdout.write(self.style.SUCCESS('Updated Enhanced Data Science AI Config'))
