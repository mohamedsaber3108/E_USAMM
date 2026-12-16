import { Link, useLocation } from "react-router-dom";
import { useEffect } from "react";
import { Home, Search } from "lucide-react";
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';

const NotFound = () => {
  const { t } = useTranslation();
  const location = useLocation();

  useEffect(() => {
    console.error("404 Error: User attempted to access non-existent route:", location.pathname);
  }, [location.pathname]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-teal-50 to-gray-100">
      <SEO noindex />
      <div className="text-center px-4">
        <h1 className="text-9xl font-bold text-teal-700">404</h1>
        <h2 className="text-3xl font-semibold text-gray-800 dark:text-gray-100 mt-4">
          {t('notFound.title')}
        </h2>
        <p className="text-gray-600 dark:text-gray-300 mt-2 mb-8 max-w-md mx-auto">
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
            className="flex items-center gap-2 px-6 py-3 border border-teal-700 text-teal-700 rounded-lg hover:bg-teal-50 transition"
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
