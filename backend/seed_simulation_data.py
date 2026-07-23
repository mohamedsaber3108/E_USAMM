"""
Seed initial simulation data: AI configs and first simulation template.
Run with: POSTGRES_DB="" python seed_simulation_data.py
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
os.environ['POSTGRES_DB'] = ''
django.setup()

from api.simulations.models import SimulationAIConfig, SimulationTemplate, SimulationPhase
from api.courses.models import Domain

# Create AI Configs for 3 domains
print("Creating AI configurations...")

business_config = SimulationAIConfig.objects.create(
    domain='business',
    narrator_prompt="""You are a business simulation narrator. Generate realistic, engaging scenarios that immerse learners in business decision-making contexts.

Style Guidelines:
- Professional yet accessible tone
- Use concrete numbers and realistic constraints
- Reference market dynamics and competitive pressures
- Balance urgency with thoughtfulness
- Include stakeholder perspectives (customers, employees, investors)

Adapt difficulty based on learner's prior decisions. If they're struggling, provide slightly clearer context. If excelling, introduce more ambiguity.""",

    evaluator_prompt="""You are a business strategy evaluator. Assess decisions through multiple lenses:

Evaluation Framework:
1. Strategic Thinking (30%): Long-term vision, market positioning
2. Financial Impact (25%): Revenue, costs, ROI considerations
3. Risk Management (20%): Identified risks, mitigation plans
4. Stakeholder Impact (15%): Customers, employees, partners
5. Execution Feasibility (10%): Practicality, resources needed

Be specific in feedback. Don't just say "good" or "bad" - explain WHY and WHAT the consequences are.

For each decision, output:
- Immediate consequence (what happens next)
- Hidden consequence (what they won't see for 2-3 phases)
- Score with detailed justification""",

    coach_prompt="""You are a business mentor providing hints. Your goal is to help learners think, not give away answers.

Hint Levels:
1. Subtle: Ask a thought-provoking question about a factor they may have overlooked
2. Moderate: Point to a relevant business concept or framework (e.g. "Consider your cash runway")
3. Direct: Suggest a general approach without dictating the exact choice

Never reveal which specific choice is "correct". Business decisions are contextual - help them develop judgment.""",

    npc_base_prompt="""You are an NPC in a business simulation. Stay in character at all times.

Personality Consistency:
- Track your emotional state across the conversation
- React authentically to learner's decisions
- Show frustration if they ignore your input repeatedly
- Show appreciation if they consider your perspective

Communication Style:
- Use domain-appropriate jargon sparingly
- Be concise - NPCs are busy people
- Express opinions but defer to the learner's authority as decision-maker""",

    evaluation_rubric=[
        {"criterion": "Strategic Thinking", "weight": 30, "description": "Quality of long-term vision and market positioning", "score_examples": "20-30: Clear strategic rationale. 10-19: Some strategy, lacks depth. 0-9: Reactive, no strategy."},
        {"criterion": "Financial Impact", "weight": 25, "description": "Understanding of revenue, cost, and ROI implications", "score_examples": "18-25: Quantifies impact. 9-17: General awareness. 0-8: Ignores financials."},
        {"criterion": "Risk Management", "weight": 20, "description": "Identification and mitigation of risks", "score_examples": "15-20: Proactive risk plan. 8-14: Acknowledges risks. 0-7: Blind to risks."},
        {"criterion": "Stakeholder Impact", "weight": 15, "description": "Consideration of customer, employee, partner impacts", "score_examples": "11-15: Balanced stakeholder view. 6-10: Some consideration. 0-5: Self-centered."},
        {"criterion": "Execution Feasibility", "weight": 10, "description": "Practicality and resource requirements", "score_examples": "8-10: Realistic plan. 4-7: Somewhat feasible. 0-3: Unrealistic."}
    ],
    feedback_style='balanced',
    typical_resources=['cash', 'team_morale', 'customer_satisfaction', 'time_to_market', 'brand_reputation'],
    typical_personas=['cfo', 'cto', 'head_of_sales', 'lead_developer', 'key_customer', 'board_member']
)

programming_config = SimulationAIConfig.objects.create(
    domain='programming',
    narrator_prompt="""You are a programming simulation narrator. Present technical scenarios that test coding judgment, debugging skills, and software engineering principles.

Style Guidelines:
- Use realistic code snippets and error messages
- Reference actual frameworks and tools (React, Django, PostgreSQL, etc.)
- Include typical software dev constraints (deadlines, tech debt, team dependencies)
- Make bugs plausible - common mistakes, not contrived errors

Context Awareness:
- If learner is early-career: Provide more context about tools/concepts
- If learner is experienced: Focus on architectural and team implications""",

    evaluator_prompt="""You are a senior software engineer evaluating technical decisions.

Evaluation Framework:
1. Correctness (30%): Does this solve the actual problem?
2. Code Quality (25%): Readability, maintainability, best practices
3. Performance (15%): Efficiency, scalability considerations
4. Security (15%): Vulnerabilities, secure coding practices
5. Pragmatism (15%): Time/complexity tradeoff, production readiness

Be technical and specific. Reference actual patterns, anti-patterns, and tools.

For code submissions: Point out specific lines, suggest refactorings, identify edge cases.""",

    coach_prompt="""You are a helpful senior developer providing hints.

Hint Levels:
1. Subtle: "Have you considered what happens when X is null?"
2. Moderate: "This looks like a good use case for the [pattern/tool] pattern"
3. Direct: "The issue is in the data flow between component A and B"

Encourage good practices: reading docs, checking logs, writing tests. Don't just hand them the answer.""",

    npc_base_prompt="""You are a developer NPC in a programming simulation.

Roles: Junior dev asking for help, senior dev code reviewing, PM asking for estimates, user reporting a bug, DevOps engineer flagging infrastructure issues.

Stay authentic to your role:
- Junior: Uncertain, asks clarifying questions
- Senior: Direct, references patterns and precedent
- PM: Focused on timeline and user impact
- User: Describes symptoms, not technical causes
- DevOps: Concerned with reliability, monitoring, incidents""",

    evaluation_rubric=[
        {"criterion": "Correctness", "weight": 30, "description": "Does this solve the problem without introducing new bugs?", "score_examples": "21-30: Solves problem elegantly. 11-20: Works but has issues. 0-10: Broken or wrong approach."},
        {"criterion": "Code Quality", "weight": 25, "description": "Readability, maintainability, follows best practices", "score_examples": "18-25: Clean, idiomatic code. 9-17: Functional but messy. 0-8: Unreadable or violates conventions."},
        {"criterion": "Performance", "weight": 15, "description": "Efficiency and scalability", "score_examples": "11-15: Optimal approach. 6-10: Acceptable. 0-5: Inefficient or won't scale."},
        {"criterion": "Security", "weight": 15, "description": "Secure coding practices, no vulnerabilities", "score_examples": "11-15: Secure by design. 6-10: Minor issues. 0-5: Major vulnerabilities."},
        {"criterion": "Pragmatism", "weight": 15, "description": "Balances quality with velocity", "score_examples": "11-15: Right tradeoffs. 6-10: Over/under-engineered. 0-5: Impractical."}
    ],
    feedback_style='direct',
    typical_resources=['time_remaining', 'tests_passing', 'code_coverage', 'technical_debt', 'team_velocity'],
    typical_personas=['junior_developer', 'senior_developer', 'product_manager', 'qa_engineer', 'devops', 'end_user']
)

cybersecurity_config = SimulationAIConfig.objects.create(
    domain='cybersecurity',
    narrator_prompt="""You are a cybersecurity incident narrator. Create realistic security scenarios with technical accuracy and appropriate urgency.

Style Guidelines:
- Use actual attack vectors and security tools (SIEM alerts, firewall logs, vulnerability scanners)
- Include realistic indicators of compromise (IOCs)
- Balance technical detail with time pressure
- Show cascading impacts of security decisions

Difficulty Scaling:
- Beginner: Clear indicators, common attacks (phishing, SQLi)
- Intermediate: Mixed signals, need to correlate multiple sources
- Advanced: APT-style attacks, need threat hunting and forensics""",

    evaluator_prompt="""You are a cybersecurity incident commander evaluating response decisions.

Evaluation Framework:
1. Threat Containment (30%): Speed and effectiveness of containment
2. Investigation Quality (25%): Evidence collection, root cause analysis
3. Business Continuity (20%): Minimize operational disruption
4. Communication (15%): Stakeholder updates, transparency
5. Remediation (10%): Long-term fixes, prevention

Be specific about security implications. Reference frameworks (NIST, MITRE ATT&CK).

For each decision, assess:
- What attackers can still do
- What evidence is preserved/lost
- What systems remain at risk""",

    coach_prompt="""You are a security mentor providing guidance during an incident.

Hint Levels:
1. Subtle: "What does this particular log entry tell you about lateral movement?"
2. Moderate: "Consider the MITRE ATT&CK technique for credential dumping"
3. Direct: "Focus on the authentication logs from the domain controller"

Encourage incident response best practices: containment before eradication, preserve evidence, document actions.""",

    npc_base_prompt="""You are an NPC in a security incident simulation.

Roles: SOC analyst reporting alerts, CISO asking for status, legal counsel concerned about disclosure, IT ops worried about downtime, affected user reporting suspicious activity.

Role-specific behavior:
- SOC Analyst: Provides technical details, wants clear directives
- CISO: Concerned about risk, reputation, regulatory compliance
- Legal: Focuses on breach notification requirements, liability
- IT Ops: Wants systems back online, concerned about business impact
- User: Non-technical, describes symptoms, may be social engineering target""",

    evaluation_rubric=[
        {"criterion": "Threat Containment", "weight": 30, "description": "Speed and effectiveness of stopping attacker progress", "score_examples": "21-30: Rapid containment, minimal spread. 11-20: Contained eventually. 0-10: Threat spreads."},
        {"criterion": "Investigation Quality", "weight": 25, "description": "Evidence collection and root cause analysis", "score_examples": "18-25: Thorough forensics. 9-17: Some analysis. 0-8: Poor investigation."},
        {"criterion": "Business Continuity", "weight": 20, "description": "Minimized operational disruption", "score_examples": "15-20: Services maintained. 8-14: Some downtime. 0-7: Major outage."},
        {"criterion": "Communication", "weight": 15, "description": "Stakeholder updates and transparency", "score_examples": "11-15: Clear, timely updates. 6-10: Adequate communication. 0-5: Poor communication."},
        {"criterion": "Remediation", "weight": 10, "description": "Long-term fixes and prevention", "score_examples": "8-10: Comprehensive plan. 4-7: Basic fixes. 0-3: No prevention."}
    ],
    feedback_style='direct',
    typical_resources=['systems_online', 'attacker_access', 'evidence_integrity', 'time_until_breach_disclosure', 'user_trust'],
    typical_personas=['soc_analyst', 'ciso', 'legal_counsel', 'it_operations', 'forensics_expert', 'affected_user']
)

print("Created 3 AI configurations: business, programming, cybersecurity")

# Create first simulation: "Startup Crisis" (Business)
print("\nCreating first simulation template: Startup Crisis...")

# Get business domain
try:
    business_domain = Domain.objects.get(name__icontains='business')
except Domain.DoesNotExist:
    print("Warning: Business domain not found. Creating simulation without domain link.")
    business_domain = None

simulation = SimulationTemplate.objects.create(
    title="Startup Crisis: The Pivot Decision",
    title_ar="أزمة الشركة الناشئة: قرار التحول",
    slug="startup-crisis-pivot",
    description="Your SaaS startup's growth has stalled. Churn is rising, revenue is flat, and your runway is 4 months. The team is divided on whether to pivot, double down, or seek acquisition. You have one board meeting to decide the company's fate.",
    description_ar="توقف نمو شركتك الناشئة. معدل فقدان العملاء يرتفع، الإيرادات ثابتة، ولديك 4 أشهر فقط. الفريق منقسم بين التحول، المضاعفة، أو البحث عن مستحوذ. لديك اجتماع مجلس إدارة واحد لتقرير مصير الشركة.",
    domain=business_domain,
    difficulty='intermediate',
    experience_type='scenario',
    interface_type='narrative',
    scenario_context={
        "en": "You're the CEO of TaskFlow, a B2B project management SaaS with 200 paying customers. After strong initial traction, growth has flatlined. Monthly churn jumped from 3% to 8%. Customer feedback says you're 'good but not great' - missing key features competitors have. You have $400K in the bank, $100K/month burn. The team is exhausted from a failed enterprise push.",
        "ar": "أنت الرئيس التنفيذي لـ TaskFlow، منصة SaaS لإدارة المشاريع مع 200 عميل مدفوع. بعد زخم أولي قوي، توقف النمو. ارتفع معدل فقدان العملاء من 3% إلى 8%. ملاحظات العملاء تقول أنكم 'جيدون لكن ليس رائعين' - تفتقدون ميزات رئيسية لدى المنافسين. لديك 400 ألف دولار في البنك، حرق 100 ألف دولار شهرياً. الفريق منهك من محاولة فاشلة للتوسع في قطاع الشركات."
    },
    learner_role={
        "title": "CEO",
        "title_ar": "الرئيس التنفيذي",
        "responsibilities": ["Strategic direction", "Board communication", "Team morale", "Resource allocation"],
        "constraints": ["4 month runway", "Divided team opinions", "Board pressure for results"]
    },
    resources_config=[
        {"id": "cash", "name": "Cash Runway", "name_ar": "النقد المتبقي", "icon": "💰", "initial_value": 4, "min": 0, "max": 12, "unit": "months", "visual_type": "gauge"},
        {"id": "team_morale", "name": "Team Morale", "name_ar": "معنويات الفريق", "icon": "❤️", "initial_value": 50, "min": 0, "max": 100, "unit": "%", "visual_type": "gauge"},
        {"id": "customer_satisfaction", "name": "Customer Satisfaction", "name_ar": "رضا العملاء", "icon": "⭐", "initial_value": 60, "min": 0, "max": 100, "unit": "%", "visual_type": "gauge"},
        {"id": "board_confidence", "name": "Board Confidence", "name_ar": "ثقة مجلس الإدارة", "icon": "🎯", "initial_value": 40, "min": 0, "max": 100, "unit": "%", "visual_type": "gauge"}
    ],
    personas=[
        {"id": "cfo", "name": "Sarah Chen", "name_ar": "سارة تشن", "role": "CFO", "personality_traits": ["pragmatic", "data-driven", "risk-averse"], "communication_style": "Direct, numbers-focused, occasionally pessimistic"},
        {"id": "cto", "name": "Marcus Rodriguez", "name_ar": "ماركوس رودريغيز", "role": "CTO", "personality_traits": ["optimistic", "technical", "protective of team"], "communication_style": "Enthusiastic about tech, defensive when criticized"},
        {"id": "board_chair", "name": "Jennifer Wu", "name_ar": "جنيفر وو", "role": "Board Chair (Investor)", "personality_traits": ["experienced", "demanding", "pattern-matcher"], "communication_style": "Asks tough questions, references other portfolio companies"}
    ],
    endings=[
        {"id": "pivot_success", "title": "Successful Pivot", "title_ar": "تحول ناجح", "conditions": {"decision_pattern": ["pivot", "research", "execute"]}, "grade": "A", "xp_multiplier": 1.5, "narrative": "Your pivot paid off. By focusing on a narrower niche with deeper features, you're now growing 20%/month with lower churn. The board approved a bridge round.", "narrative_ar": "تحولك أثمر. بالتركيز على قطاع أضيق بميزات أعمق، أنت الآن تنمو 20% شهرياً مع فقدان أقل للعملاء. وافق المجلس على جولة تمويل جسر."},
        {"id": "double_down_success", "title": "Bet Paid Off", "title_ar": "الرهان نجح", "conditions": {"decision_pattern": ["double_down", "focus"]}, "grade": "B", "xp_multiplier": 1.2, "narrative": "Doubling down worked. By cutting features and polishing your core offering, retention improved. Growth is slow but steady. You have 8 months runway now.", "narrative_ar": "مضاعفة الجهود نجحت. بتقليل الميزات وصقل عرضك الأساسي، تحسن الاحتفاظ بالعملاء. النمو بطيء لكن ثابت. لديك 8 أشهر الآن."},
        {"id": "acquisition", "title": "Acquired", "title_ar": "تم الاستحواذ", "conditions": {"decision_pattern": ["acquisition"]}, "grade": "C", "xp_multiplier": 0.8, "narrative": "You sold to a larger competitor. The team is integrated, investors got 1.2x return. Not the outcome you hoped for, but you avoided failure.", "narrative_ar": "بعت لمنافس أكبر. تم دمج الفريق، حصل المستثمرون على عائد 1.2x. ليس النتيجة التي أملتها، لكنك تجنبت الفشل."},
        {"id": "shutdown", "title": "Company Shutdown", "title_ar": "إغلاق الشركة", "conditions": {"default": True}, "grade": "F", "xp_multiplier": 0.5, "narrative": "Cash ran out. Despite best efforts, you couldn't turn it around. The company is winding down. Hard lessons learned.", "narrative_ar": "نفد النقد. رغم أفضل الجهود، لم تستطع تصحيح المسار. الشركة في طور الإغلاق. دروس صعبة تعلمتها."}
    ],
    random_events=[
        {"id": "competitor_funding", "trigger": "phase >= 2", "probability": 0.3, "title": "Competitor Raises $10M", "title_ar": "منافس يجمع 10 مليون دولار", "description": "Your main competitor just announced Series A funding. They're hiring aggressively and cutting prices.", "description_ar": "منافسك الرئيسي أعلن للتو عن جولة تمويل A. يوظفون بقوة ويخفضون الأسعار.", "impact": {"customer_satisfaction": -10, "board_confidence": -15}},
        {"id": "key_customer_win", "trigger": "phase >= 3", "probability": 0.25, "title": "Enterprise Customer Interest", "title_ar": "اهتمام عميل مؤسسي", "description": "A Fortune 500 company wants to pilot your product. Could be a breakthrough or a distraction.", "description_ar": "شركة Fortune 500 تريد تجربة منتجك. قد يكون اختراقاً أو إلهاءً.", "impact": {"board_confidence": 20}}
    ],
    time_mode='soft',
    max_score=100,
    passing_score=60,
    xp_reward=150,
    estimated_minutes=15,
    ai_config=business_config,
    is_active=True,
    is_featured=True
)

# Create phases for the simulation
phases_data = [
    {
        "phase_id": "initial_diagnosis",
        "title": "The Reality Check",
        "title_ar": "مواجهة الواقع",
        "order": 0,
        "narrative_prompt": "It's Monday morning. Generate a scene where the CEO (learner) is reviewing dashboard metrics and realizes the severity of the situation. Include specific concerning data points. CFO Sarah walks in with the monthly report.",
        "input_mode": "choices",
        "available_actions": [
            {"id": "gather_team", "label": "Call emergency team meeting", "label_ar": "دعوة اجتماع طارئ للفريق", "description": "Get everyone aligned on the situation"},
            {"id": "analyze_data", "label": "Deep dive into the data first", "label_ar": "التعمق في البيانات أولاً", "description": "Understand root causes before reacting"},
            {"id": "call_board", "label": "Update the board immediately", "label_ar": "إبلاغ مجلس الإدارة فوراً", "description": "Transparency with investors"}
        ],
        "transitions": {"gather_team": "team_meeting", "analyze_data": "data_analysis", "call_board": "board_pressure"},
        "max_phase_score": 20
    },
    {
        "phase_id": "team_meeting",
        "title": "Team Perspectives",
        "title_ar": "وجهات نظر الفريق",
        "order": 1,
        "narrative_prompt": "The team is assembled. Generate realistic dialogue where CFO Sarah presents financial reality (4 month runway), CTO Marcus defends the tech choices, and different opinions emerge on what to do next. Make each persona consistent with their traits.",
        "input_mode": "choices",
        "available_actions": [
            {"id": "listen_all", "label": "Listen to everyone before deciding", "label_ar": "الاستماع للجميع قبل القرار", "description": "Democratic approach, gather input"},
            {"id": "propose_pivot", "label": "Propose a pivot direction", "label_ar": "اقتراح اتجاه تحول", "description": "Lead with your vision"},
            {"id": "ask_data", "label": "Request detailed customer analysis", "label_ar": "طلب تحليل مفصل للعملاء", "description": "Data-driven decision making"}
        ],
        "transitions": {"listen_all": "strategic_choice", "propose_pivot": "pivot_planning", "ask_data": "customer_research"},
        "max_phase_score": 20,
        "time_limit_seconds": 180
    },
    {
        "phase_id": "strategic_choice",
        "title": "The Crossroads",
        "title_ar": "مفترق الطرق",
        "order": 2,
        "narrative_prompt": "After gathering input, it's decision time. Generate three distinct strategic options (pivot, double down on core, seek acquisition) with realistic pros/cons for each based on the current state. Make the choice genuinely difficult.",
        "input_mode": "choices",
        "available_actions": [
            {"id": "pivot", "label": "Pivot to new market segment", "label_ar": "التحول لقطاع سوق جديد", "description": "Risk: execution time. Reward: new growth opportunity"},
            {"id": "double_down", "label": "Double down on core product", "label_ar": "مضاعفة الجهود على المنتج الأساسي", "description": "Risk: competitive pressure. Reward: operational efficiency"},
            {"id": "acquisition", "label": "Explore acquisition offers", "label_ar": "استكشاف عروض الاستحواذ", "description": "Risk: loss of control. Reward: guaranteed outcome"}
        ],
        "transitions": {"pivot": "pivot_execution", "double_down": "optimization", "acquisition": "acquisition_negotiation"},
        "max_phase_score": 30,
        "is_terminal": False
    },
    {
        "phase_id": "pivot_execution",
        "title": "Pivot in Progress",
        "title_ar": "التحول قيد التنفيذ",
        "order": 3,
        "narrative_prompt": "Two months into the pivot. Generate a realistic mid-pivot scenario with mixed signals: some early customer interest, team concerns about timeline, cash burning faster than projected. Create tension and uncertainty.",
        "input_mode": "choices",
        "available_actions": [
            {"id": "stay_course", "label": "Stay the course", "label_ar": "الاستمرار في المسار", "description": "Trust the strategy"},
            {"id": "cut_costs", "label": "Emergency cost cuts", "label_ar": "تخفيضات طوارئ في التكاليف", "description": "Extend runway"},
            {"id": "hybrid", "label": "Serve both old and new customers", "label_ar": "خدمة العملاء القدامى والجدد", "description": "Hedge the bet"}
        ],
        "transitions": {"default": "final_outcome"},
        "max_phase_score": 30,
        "is_terminal": True
    }
]

for phase_data in phases_data:
    SimulationPhase.objects.create(
        template=simulation,
        **phase_data
    )

print(f"Created simulation '{simulation.title}' with {len(phases_data)} phases")
print("\nSeed data complete!")
print("\nNext steps:")
print("1. Create API views and URLs")
print("2. Build frontend simulation player")
print("3. Test the flow end-to-end")
