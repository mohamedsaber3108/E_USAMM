"""
Seed Cybersecurity simulations for:
- Incident Response
- Penetration Testing
- Security Audit
- Threat Hunting
- Compliance
- Cloud Security
- Application Security
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed Cybersecurity domain simulations'
    
    def handle(self, *args, **options):
        # Get or create Cybersecurity domain
        security_domain, _ = Domain.objects.get_or_create(
            slug='cybersecurity',
            defaults={
                'name': 'Cybersecurity',
                'description': 'Security operations, penetration testing, and compliance',
                'icon': '🛡️',
                'color_hex': '#EF4444'
            }
        )
        
        # Create Cybersecurity AI Config
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='cybersecurity',
            defaults={
                'narrator_prompt': 'You are a cybersecurity expert narrator. Create realistic security scenarios with threat detection, incident response, and defense strategies.',
                'evaluator_prompt': 'You are a security expert evaluating security decisions. Score based on technical correctness (40%), incident response effectiveness (25%), compliance (15%), and communication (20%).',
                'coach_prompt': 'You are a security mentor providing guidance on threat detection, response, and security best practices.',
                'npc_base_prompt': 'You are a security stakeholder (CISO, SOC analyst, incident responder, compliance officer). Express realistic security concerns.',
                'evaluation_rubric': [
                    {'criterion': 'Technical Correctness', 'weight': 40, 'description': 'Security techniques, tools, and procedures'},
                    {'criterion': 'Incident Response', 'weight': 25, 'description': 'Detection, containment, eradication, recovery'},
                    {'criterion': 'Compliance', 'weight': 15, 'description': 'Regulatory adherence, documentation, audit readiness'},
                    {'criterion': 'Communication', 'weight': 20, 'description': 'Stakeholder updates, reporting, documentation'}
                ],
                'feedback_style': 'direct',
                'typical_resources': ['threat_level', 'incident_response_time', 'compliance_score', 'system_availability', 'data_integrity'],
                'typical_personas': ['ciso', 'soc_analyst', 'incident_responder', 'compliance_officer', 'ceo', 'legal_counsel']
            }
        )
        
        # Seed Incident Response Simulations
        self._seed_incident_response(security_domain, ai_config)
        self._seed_penetration_testing(security_domain, ai_config)
        self._seed_security_audit(security_domain, ai_config)
        self._seed_threat_hunting(security_domain, ai_config)
        self._seed_compliance(security_domain, ai_config)
        
        self.stdout.write(self.style.SUCCESS('Cybersecurity simulations seeded successfully'))
    
    def _seed_incident_response(self, domain, ai_config):
        """Seed Incident Response simulations"""
        # Beginner: Basic Incident Response
        SimulationTemplate.objects.get_or_create(
            slug='ir-basics',
            defaults={
                'title': 'Incident Response Basics',
                'title_ar': 'أساسيات الاستجابة للحوادث',
                'description': 'Learn incident response fundamentals: detection, reporting, and initial response.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'incident',
                'interface_type': 'command_center',
                'time_mode': 'soft',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 180,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Malware Analysis
        SimulationTemplate.objects.get_or_create(
            slug='malware-analysis',
            defaults={
                'title': 'Malware Analysis',
                'title_ar': 'تحليل البرمجيات الخبيثة',
                'description': 'Analyze malware behavior, identify indicators of compromise, and develop mitigation strategies.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'incident',
                'interface_type': 'code',
                'time_mode': 'soft',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 280,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Advanced Persistent Threat
        SimulationTemplate.objects.get_or_create(
            slug='apt-response',
            defaults={
                'title': 'Advanced Persistent Threat Response',
                'title_ar': 'الاستجابة للتهديدات المستمرة المتقدمة',
                'description': 'Respond to sophisticated APT campaigns with multiple attack vectors and persistence mechanisms.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'incident',
                'interface_type': 'command_center',
                'time_mode': 'hard',
                'estimated_minutes': 45,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 400,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_penetration_testing(self, domain, ai_config):
        """Seed Penetration Testing simulations"""
        # Beginner: Basic Vulnerability Scanning
        SimulationTemplate.objects.get_or_create(
            slug='vuln-scanning',
            defaults={
                'title': 'Vulnerability Scanning',
                'title_ar': 'مسح الثغرات',
                'description': 'Learn to use vulnerability scanners, interpret results, and prioritize remediation.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'debug',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 180,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Web Application Testing
        SimulationTemplate.objects.get_or_create(
            slug='web-pentest',
            defaults={
                'title': 'Web Application Penetration Testing',
                'title_ar': 'اختبار اختراق تطبيقات الويب',
                'description': 'Test web applications for OWASP Top 10 vulnerabilities including SQL injection, XSS, and CSRF.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'debug',
                'interface_type': 'code',
                'time_mode': 'soft',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 280,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Network Penetration Testing
        SimulationTemplate.objects.get_or_create(
            slug='network-pentest',
            defaults={
                'title': 'Network Penetration Testing',
                'title_ar': 'اختبار اختراق الشبكة',
                'description': 'Conduct comprehensive network penetration tests including internal and external assessments.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'debug',
                'interface_type': 'code',
                'time_mode': 'soft',
                'estimated_minutes': 40,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 380,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_security_audit(self, domain, ai_config):
        """Seed Security Audit simulations"""
        # Beginner: Code Review Basics
        SimulationTemplate.objects.get_or_create(
            slug='code-review-basics',
            defaults={
                'title': 'Security Code Review Basics',
                'title_ar': 'أساسيات مراجعة كود الأمان',
                'description': 'Learn to identify common security vulnerabilities in code during reviews.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'audit',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 180,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Architecture Review
        SimulationTemplate.objects.get_or_create(
            slug='arch-review',
            defaults={
                'title': 'Security Architecture Review',
                'title_ar': 'مراجعة معمارية الأمان',
                'description': 'Review system architecture for security weaknesses and design improvements.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'audit',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 280,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Compliance Audit
        SimulationTemplate.objects.get_or_create(
            slug='compliance-audit',
            defaults={
                'title': 'Compliance Security Audit',
                'title_ar': 'مراجعة الامتثال للأمن',
                'description': 'Conduct comprehensive security audits for GDPR, SOC 2, or ISO 27001 compliance.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'audit',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 40,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 380,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_threat_hunting(self, domain, ai_config):
        """Seed Threat Hunting simulations"""
        # Beginner: Indicator Analysis
        SimulationTemplate.objects.get_or_create(
            slug='indicator-analysis',
            defaults={
                'title': 'Threat Indicator Analysis',
                'title_ar': 'تحليل مؤشرات التهديد',
                'description': 'Analyze threat indicators and correlate them with security events.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'data',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 180,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Behavioral Analysis
        SimulationTemplate.objects.get_or_create(
            slug='behavioral-analysis',
            defaults={
                'title': 'Behavioral Threat Hunting',
                'title_ar': 'صيد التهديدات السلوكية',
                'description': 'Identify anomalous behavior patterns that indicate potential threats.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'data',
                'time_mode': 'relaxed',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 280,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Advanced Threat Hunting
        SimulationTemplate.objects.get_or_create(
            slug='advanced-hunting',
            defaults={
                'title': 'Advanced Threat Hunting',
                'title_ar': 'صيد التهديدات المتقدمة',
                'description': 'Proactively hunt for sophisticated threats using advanced analytics and intelligence.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'data',
                'time_mode': 'relaxed',
                'estimated_minutes': 40,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 380,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_compliance(self, domain, ai_config):
        """Seed Compliance simulations"""
        # Beginner: GDPR Basics
        SimulationTemplate.objects.get_or_create(
            slug='gdpr-basics',
            defaults={
                'title': 'GDPR Compliance Basics',
                'title_ar': 'أساسيات امتثال GDPR',
                'description': 'Learn GDPR fundamentals including data subject rights and consent management.',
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
        
        # Intermediate: SOC 2 Audit
        SimulationTemplate.objects.get_or_create(
            slug='soc2-audit',
            defaults={
                'title': 'SOC 2 Audit Preparation',
                'title_ar': 'تحضير مراجعة SOC 2',
                'description': 'Prepare for SOC 2 audit by implementing controls and documentation requirements.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Multi-Compliance
        SimulationTemplate.objects.get_or_create(
            slug='multi-compliance',
            defaults={
                'title': 'Multi-Compliance Management',
                'title_ar': 'إدارة الامتثال المتعدد',
                'description': 'Manage compliance across multiple frameworks (GDPR, HIPAA, PCI-DSS) simultaneously.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 35,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 350,
                'ai_config': ai_config,
                'is_active': True
            }
        )