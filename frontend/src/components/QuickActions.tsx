import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { useTranslation } from 'react-i18next';

export default function QuickActions() {
  const { t } = useTranslation();

  const actions = [
    { label: t('quickActions.browseCourses'), icon: '📚', to: '/courses' },
    { label: t('quickActions.askMasar'), icon: '🤖', to: '/ai-coach' },
    { label: t('quickActions.careerPaths'), icon: '🎯', to: '/career-paths' },
    { label: t('quickActions.retakeQuiz'), icon: '🔄', to: '/onboarding' },
  ];

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm">
      <h2 className="text-sm font-medium text-gray-500 dark:text-gray-400 mb-3">
        {t('quickActions.title')}
      </h2>
      <div className="flex flex-wrap gap-2">
        {actions.map((action, i) => (
          <Link key={i} to={action.to}>
            <Button variant="outline" size="sm" className="gap-2">
              <span>{action.icon}</span>
              {action.label}
            </Button>
          </Link>
        ))}
      </div>
    </div>
  );
}