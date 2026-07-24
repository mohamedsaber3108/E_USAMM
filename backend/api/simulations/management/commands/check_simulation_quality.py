from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate
from api.simulations.quality_checker import check_simulation_quality, generate_quality_report_text

class Command(BaseCommand):
    help = 'Run quality checks on all simulations'
    
    def add_arguments(self, parser):
        parser.add_argument('--slug', type=str, help='Check specific simulation by slug')
        parser.add_argument('--fix-failures', action='store_true', help='Deactivate failing simulations')
    
    def handle(self, *args, **options):
        if options['slug']:
            templates = SimulationTemplate.objects.filter(slug=options['slug'])
        else:
            templates = SimulationTemplate.objects.filter(is_active=True)
        
        passing = 0
        failing = 0
        
        for template in templates:
            self.stdout.write(f"\n{'='*80}")
            self.stdout.write(f"Checking: {template.title} ({template.slug})")
            self.stdout.write(f"{'='*80}")
            
            report = check_simulation_quality(template)
            report_text = generate_quality_report_text(report)
            self.stdout.write(report_text)
            
            if report.is_passing():
                passing += 1
            else:
                failing += 1
                if options['fix_failures']:
                    template.is_active = False
                    template.save()
                    self.stdout.write(self.style.WARNING(f"  → Deactivated {template.slug}"))
        
        self.stdout.write(f"\n{'='*80}")
        self.stdout.write(self.style.SUCCESS(f"✅ Passing: {passing}"))
        self.stdout.write(self.style.ERROR(f"❌ Failing: {failing}"))
        self.stdout.write(f"{'='*80}")