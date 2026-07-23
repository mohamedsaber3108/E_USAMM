import { useLanguage } from '../contexts/LanguageContext';

export const LanguageToggle = () => {
  const { language, setLanguage } = useLanguage();

  return (
    <button
      onClick={() => setLanguage(language === 'en' ? 'ar' : 'en')}
      className="px-3 py-1.5 rounded-lg bg-gray-700 hover:bg-gray-600 text-white font-medium transition-colors"
      aria-label="Toggle language"
    >
      {language === 'en' ? 'العربية' : 'EN'}
    </button>
  );
};

export default LanguageToggle;
