import { Link, useLocation } from "react-router-dom";
import { useEffect } from "react";
import { Home, Search } from "lucide-react";
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';

// WT-03: flag WT_DARK_404_ENABLED, build-time VITE_WT_DARK_404_ENABLED, default OFF.
// OFF keeps the old classes exactly. ON uses the existing --background and --foreground tokens
// (both have a .dark value in index.css) and dark teal pairs on their own lines. No WT-04 variables.
export const NOT_FOUND_CLASSES = {
  legacy: {
    page: "bg-gradient-to-br from-teal-50 to-gray-100",
    code: "text-teal-700",
    title: "text-gray-800 dark:text-gray-100",
    text: "text-gray-600 dark:text-gray-300",
    outline: "border border-teal-700 text-teal-700 hover:bg-teal-50",
  },
  dark404: {
    page: "bg-background text-foreground",
    code: "text-teal-700 dark:text-teal-300",
    title: "text-foreground",
    text: "text-foreground",
    outline:
      "border border-teal-700 text-teal-700 hover:bg-teal-50 dark:border-teal-300 dark:text-teal-300 dark:hover:bg-teal-900/40",
  },
} as const;

const NotFound = () => {
  const { t } = useTranslation();
  const location = useLocation();
  const c = import.meta.env.VITE_WT_DARK_404_ENABLED === 'true' ? NOT_FOUND_CLASSES.dark404 : NOT_FOUND_CLASSES.legacy;

  useEffect(() => {
    console.error("404 Error: User attempted to access non-existent route:", location.pathname);
  }, [location.pathname]);

  return (
    <div className={`min-h-screen flex items-center justify-center ${c.page}`}>
      <SEO noindex />
      <div className="text-center px-4">
        <h1 className={`text-9xl font-bold ${c.code}`}>404</h1>
        <h2 className={`text-3xl font-semibold mt-4 ${c.title}`}>
          {t('notFound.title')}
        </h2>
        <p className={`mt-2 mb-8 max-w-md mx-auto ${c.text}`}>
          {t('notFound.description')}
        </p>
        <div className="flex gap-4 justify-center flex-wrap">
          <Link
            to="/"
            className="flex items-center gap-2 px-6 py-3 bg-teal-700 text-white rounded-lg hover:bg-teal-800 transition"
          >
            <Home size={20} />
            {t('notFound.goHome')}
          </Link>
          <Link
            to="/categories"
            className={`flex items-center gap-2 px-6 py-3 rounded-lg transition ${c.outline}`}
          >
            <Search size={20} />
            {t('notFound.browseCourses')}
          </Link>
        </div>
      </div>
    </div>
  );
};

export default NotFound;
