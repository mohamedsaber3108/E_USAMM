#!/usr/bin/env python
"""
Phase 3: User Demand Analysis Script
Analyzes user behavior data to identify content gaps based on real demand
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.base')
django.setup()

from django.db.models import Count
from api.simulations.models import SimulationSession, SimulationResult, SimulationTemplate
from api.courses.models import Domain, CourseCategory


def analyze_user_sessions():
    """Analyze actual user interaction data"""
    print("\n" + "="*70)
    print("📊 USER INTERACTION DATA ANALYSIS")
    print("="*70)
    
    total_sessions = SimulationSession.objects.count()
    completed = SimulationSession.objects.filter(status='completed').count()
    
    print(f"\nTotal Simulation Sessions: {total_sessions}")
    print(f"Completed Sessions: {completed}")
    
    if total_sessions > 0:
        completion_rate = completed / total_sessions * 100
        print(f"Completion Rate: {completion_rate:.1f}%")
        
        # Most played simulations
        popular = SimulationSession.objects.values(
            'simulation_template__title',
            'simulation_template__domain__name'
        ).annotate(
            play_count=Count('id')
        ).order_by('-play_count')[:10]
        
        print("\n🔥 MOST PLAYED SIMULATIONS:")
        for i, sim in enumerate(popular, 1):
            print(f"{i}. {sim['simulation_template__title']} ({sim['simulation_template__domain__name']})")
            print(f"   Plays: {sim['play_count']}")
        
        return True
    else:
        print("\n⚠️  No user interaction data available yet")
        return False


def analyze_proxy_demand():
    """Use proxy metrics to infer demand when analytics are unavailable"""
    print("\n" + "="*70)
    print("🎯 PROXY DEMAND INDICATORS (No Analytics Available)")
    print("="*70)
    
    # Priority combinations based on real-world skill demand
    priority_combos = {
        'High Demand (Assumed)': [
            ('Marketing', 'Performance Marketing', 'intermediate'),
            ('Programming', 'Frontend Development', 'intermediate'),
            ('AI/ML', 'Prompt Engineering', 'beginner'),
            ('Business', 'Entrepreneurship', 'beginner'),
            ('Data', 'Data Analysis', 'intermediate'),
            ('Design', 'User Research', 'intermediate'),
            ('Cybersecurity', 'Incident Response', 'intermediate'),
            ('Soft Skills', 'Leadership', 'beginner'),
            ('Product', 'Product Discovery', 'intermediate'),
            ('Freelancing', 'Rate Setting', 'beginner'),
        ],
        'Medium Demand (Assumed)': [
            ('Marketing', 'SEO & SEM', 'intermediate'),
            ('Programming', 'Backend Development', 'advanced'),
            ('Business', 'Strategy Consulting', 'advanced'),
            ('Data', 'Business Intelligence', 'intermediate'),
            ('Design', 'Visual Design', 'beginner'),
        ],
    }
    
    print("\n📊 DEMAND vs SUPPLY ANALYSIS:\n")
    
    results = []
    
    for demand_level, combos in priority_combos.items():
        print(f"\n{demand_level}:")
        for domain_name, spec, difficulty in combos:
            try:
                # Try to find domain by name
                domain = Domain.objects.filter(name__icontains=domain_name.split()[0]).first()
                
                if domain:
                    count = SimulationTemplate.objects.filter(
                        domain=domain,
                        difficulty=difficulty,
                        is_active=True
                    ).count()
                    
                    status = "✅" if count >= 5 else "⚠️" if count >= 2 else "❌"
                    print(f"  {status} {domain_name} + {difficulty}: {count} simulations")
                    
                    results.append({
                        'domain': domain_name,
                        'specialization': spec,
                        'difficulty': difficulty,
                        'supply': count,
                        'demand_level': demand_level,
                        'priority': 'P0' if count < 3 else 'P1' if count < 5 else 'P2'
                    })
                else:
                    print(f"  ❌ {domain_name} + {difficulty}: Domain not found")
                    results.append({
                        'domain': domain_name,
                        'specialization': spec,
                        'difficulty': difficulty,
                        'supply': 0,
                        'demand_level': demand_level,
                        'priority': 'P0'
                    })
            except Exception as e:
                print(f"  ❌ {domain_name} + {difficulty}: Error - {str(e)}")
                results.append({
                    'domain': domain_name,
                    'specialization': spec,
                    'difficulty': difficulty,
                    'supply': 0,
                    'demand_level': demand_level,
                    'priority': 'P0'
                })
    
    return results


def analyze_current_coverage():
    """Analyze current simulation coverage by domain"""
    print("\n" + "="*70)
    print("🌍 CURRENT SIMULATION COVERAGE BY DOMAIN")
    print("="*70)
    
    domains = Domain.objects.filter(active=True).annotate(
        sim_count=Count('simulations', filter=models.Q(simulations__is_active=True))
    ).order_by('-sim_count')
    
    print("\nDomain Coverage:")
    for domain in domains:
        print(f"  {domain.name}: {domain.sim_count} active simulations")
    
    return domains


def analyze_specialization_gaps():
    """Identify gaps in specialization coverage"""
    print("\n" + "="*70)
    print("🔍 SPECIALIZATION COVERAGE GAPS")
    print("="*70)
    
    from api.simulations.models import DomainSpecialization
    
    specializations = DomainSpecialization.objects.filter(is_active=True).annotate(
        sim_count=Count('simulations')
    ).order_by('domain__name', 'name')
    
    print("\nSpecialization Coverage:")
    current_domain = None
    for spec in specializations:
        if spec.domain.name != current_domain:
            current_domain = spec.domain.name
            print(f"\n{current_domain}:")
        status = "✅" if spec.sim_count >= 3 else "⚠️" if spec.sim_count >= 1 else "❌"
        print(f"  {status} {spec.name}: {spec.sim_count} simulations")
    
    return specializations


def generate_demand_report():
    """Generate comprehensive demand analysis report"""
    print("\n" + "="*70)
    print("📈 PHASE 3: USER DEMAND ANALYSIS REPORT")
    print("="*70)
    
    # Check for user data
    has_user_data = analyze_user_sessions()
    
    # If no user data, use proxy analysis
    if not has_user_data:
        proxy_results = analyze_proxy_demand()
        
        # Save proxy analysis results for report
        return {
            'has_user_data': False,
            'proxy_results': proxy_results,
            'recommendation': 'Using proxy demand indicators (no analytics available)'
        }
    else:
        # Analyze coverage gaps
        analyze_current_coverage()
        analyze_specialization_gaps()
        
        return {
            'has_user_data': True,
            'recommendation': 'User data available - analyze actual behavior patterns'
        }


if __name__ == '__main__':
    report = generate_demand_report()
    
    print("\n" + "="*70)
    print("📋 ANALYSIS COMPLETE")
    print("="*70)
    print(f"\nReport generated: {report['recommendation']}")
    print("\nNext steps:")
    print("1. Review USER_DEMAND_REPORT.md for top 10 priorities")
    print("2. Focus on P0 items (High demand + Low supply)")
    print("3. Use Admin Generation Tool to create missing content")