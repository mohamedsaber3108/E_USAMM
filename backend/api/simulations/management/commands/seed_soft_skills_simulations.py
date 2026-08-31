"""
Seed Soft Skills simulations for:
- Leadership
- Negotiation
- Communication
- Conflict Resolution
- Time Management
- Emotional Intelligence
- Critical Thinking
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed Soft Skills domain simulations'
    
    def handle(self, *args, **options):
        # Get or create Soft Skills domain
        soft_skills_domain, _ = Domain.objects.get_or_create(
            slug='soft-skills',
            defaults={
                'name': 'Soft Skills',
                'name_ar': 'المهارات الشخصية',
                'description': 'Interpersonal and professional skills development',
                'icon': '🤝',
                'color_hex': '#EC4899'
            }
        )
        
        # Create Soft Skills AI Config
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='soft-skills',
            defaults={
                'narrator_prompt': 'You are a soft skills expert narrator. Create realistic workplace scenarios with interpersonal challenges, communication dilemmas, and leadership situations.',
                'evaluator_prompt': 'You are a soft skills expert evaluating interpersonal decisions. Score based on emotional intelligence (30%), communication effectiveness (25%), relationship building (20%), situational awareness (15%), and outcome quality (10%).',
                'coach_prompt': 'You are a soft skills mentor providing guidance on communication, leadership, and interpersonal effectiveness.',
                'npc_base_prompt': 'You are a workplace character (employee, manager, client, colleague). Express realistic workplace emotions and concerns.',
                'evaluation_rubric': [
                    {'criterion': 'Emotional Intelligence', 'weight': 30, 'description': 'Self-awareness, empathy, emotional regulation'},
                    {'criterion': 'Communication Effectiveness', 'weight': 25, 'description': 'Clarity, active listening, non-verbal cues'},
                    {'criterion': 'Relationship Building', 'weight': 20, 'description': 'Trust, collaboration, conflict resolution'},
                    {'criterion': 'Situational Awareness', 'weight': 15, 'description': 'Reading the room, adapting approach'},
                    {'criterion': 'Outcome Quality', 'weight': 10, 'description': 'Achieving desired results'}
                ],
                'feedback_style': 'encouraging',
                'typical_resources': ['trust_level', 'team_morale', 'communication_clarity', 'relationship_strength', 'conflict_resolution_score'],
                'typical_personas': ['direct_report', 'manager', 'colleague', 'client', 'stakeholder', 'team_member']
            }
        )
        
        # Seed Leadership Simulations
        self._seed_leadership(soft_skills_domain, ai_config)
        self._seed_negotiation(soft_skills_domain, ai_config)
        self._seed_communication(soft_skills_domain, ai_config)
        self._seed_conflict_resolution(soft_skills_domain, ai_config)
        self._seed_time_management(soft_skills_domain, ai_config)
        
        self.stdout.write(self.style.SUCCESS('Soft Skills simulations seeded successfully'))
    
    def _seed_leadership(self, domain, ai_config):
        """Seed Leadership simulations"""
        # Beginner: Team Motivation
        SimulationTemplate.objects.get_or_create(
            slug='team-motivation',
            defaults={
                'title': 'Team Motivation',
                'title_ar': 'تحفيز الفريق',
                'description': 'Learn to motivate team members through recognition, empowerment, and vision sharing.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Delegation
        SimulationTemplate.objects.get_or_create(
            slug='delegation',
            defaults={
                'title': 'Effective Delegation',
                'title_ar': 'التفويض الفعال',
                'description': 'Master delegation techniques including task assignment, accountability, and follow-up.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Vision & Strategy
        SimulationTemplate.objects.get_or_create(
            slug='vision-strategy',
            defaults={
                'title': 'Vision & Strategy Communication',
                'title_ar': 'رؤية و استراتيجية',
                'description': 'Communicate organizational vision and strategy to inspire and align teams.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_negotiation(self, domain, ai_config):
        """Seed Negotiation simulations"""
        # Beginner: Basic Negotiation
        SimulationTemplate.objects.get_or_create(
            slug='negotiation-basics',
            defaults={
                'title': 'Negotiation Basics',
                'title_ar': 'أساسيات التفاوض',
                'description': 'Learn fundamental negotiation techniques including preparation, opening, and closing.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'conversation',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Win-Win Negotiation
        SimulationTemplate.objects.get_or_create(
            slug='win-win-negotiation',
            defaults={
                'title': 'Win-Win Negotiation',
                'title_ar': 'التفاوض الفائز-الفائز',
                'description': 'Master collaborative negotiation techniques to create mutual value.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'conversation',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: High-Stakes Negotiation
        SimulationTemplate.objects.get_or_create(
            slug='high-stakes-negotiation',
            defaults={
                'title': 'High-Stakes Negotiation',
                'title_ar': 'مفاوضات عالية المخاطر',
                'description': 'Navigate complex, high-stakes negotiations with multiple stakeholders and competing interests.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'conversation',
                'interface_type': 'conversation',
                'time_mode': 'soft',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 300,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_communication(self, domain, ai_config):
        """Seed Communication simulations"""
        # Beginner: Active Listening
        SimulationTemplate.objects.get_or_create(
            slug='active-listening',
            defaults={
                'title': 'Active Listening',
                'title_ar': 'الاستماع النشط',
                'description': 'Practice active listening techniques including paraphrasing, clarifying, and empathy.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'conversation',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 10,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 100,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Difficult Conversations
        SimulationTemplate.objects.get_or_create(
            slug='difficult-conversations',
            defaults={
                'title': 'Difficult Conversations',
                'title_ar': 'محادثات صعبة',
                'description': 'Navigate difficult conversations including feedback, criticism, and sensitive topics.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'conversation',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Executive Communication
        SimulationTemplate.objects.get_or_create(
            slug='exec-communication',
            defaults={
                'title': 'Executive Communication',
                'title_ar': 'الاتصال التنفيذي',
                'description': 'Communicate complex information clearly and persuasively to executives and boards.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_conflict_resolution(self, domain, ai_config):
        """Seed Conflict Resolution simulations"""
        # Beginner: Early Conflict Detection
        SimulationTemplate.objects.get_or_create(
            slug='early-conflict',
            defaults={
                'title': 'Early Conflict Detection',
                'title_ar': 'كشف النزاعات المبكرة',
                'description': 'Identify early signs of conflict and address them before escalation.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Mediation
        SimulationTemplate.objects.get_or_create(
            slug='mediation',
            defaults={
                'title': 'Conflict Mediation',
                'title_ar': 'وساطة النزاع',
                'description': 'Mediate conflicts between team members to find mutually acceptable solutions.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Crisis Conflict
        SimulationTemplate.objects.get_or_create(
            slug='crisis-conflict',
            defaults={
                'title': 'Crisis Conflict Resolution',
                'title_ar': 'حل أزمة النزاع',
                'description': 'Manage high-tension conflicts during organizational crises and change.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'soft',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_time_management(self, domain, ai_config):
        """Seed Time Management simulations"""
        # Beginner: Priority Setting
        SimulationTemplate.objects.get_or_create(
            slug='priority-setting',
            defaults={
                'title': 'Priority Setting',
                'title_ar': 'تحديد الأولويات',
                'description': 'Learn to prioritize tasks effectively using frameworks like Eisenhower Matrix.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Focus & Deep Work
        SimulationTemplate.objects.get_or_create(
            slug='deep-work',
            defaults={
                'title': 'Focus & Deep Work',
                'title_ar': 'التركيز والعمل العميق',
                'description': 'Develop strategies for maintaining focus and achieving deep work states.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Time Blocking
        SimulationTemplate.objects.get_or_create(
            slug='time-blocking',
            defaults={
                'title': 'Time Blocking Strategy',
                'title_ar': 'استراتيجية حظر الوقت',
                'description': 'Implement time blocking to maximize productivity and minimize distractions.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )