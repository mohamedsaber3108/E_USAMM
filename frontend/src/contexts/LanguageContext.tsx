import { createContext, useContext, useState, useEffect, ReactNode } from 'react';

type Language = 'en' | 'ar';

interface LanguageContextType {
  language: Language;
  setLanguage: (lang: Language) => void;
  t: (key: string) => string;
  isRTL: boolean;
}

const LanguageContext = createContext<LanguageContextType | undefined>(undefined);

const translations: Record<Language, Record<string, string>> = {
  en: {
    // Navigation
    'nav.home': 'Home',
    'nav.simulations': 'Simulations',
    'nav.login': 'Login',
    'nav.register': 'Register',
    'nav.profile': 'Profile',
    'nav.logout': 'Logout',

    // Simulations page
    'sim.title': 'Digital Simulations',
    'sim.subtitle': 'Practice real-world decision-making in immersive scenarios. Learn by doing, not just watching',
    'sim.filter.modes': 'All Modes',
    'sim.filter.types': 'All Types',
    'sim.filter.difficulties': 'All Difficulties',
    'sim.filter.domains': 'All Domains',
    'sim.start': 'Start Dynamic Sim',
    'sim.play': 'Play Simulation',
    'sim.loading': 'Loading simulations...',
    'sim.empty': 'No simulations found',
    'sim.minutes': 'min',
    'sim.plays': 'plays',

    // Simulation player
    'player.week': 'Week',
    'player.day': 'Day',
    'player.score': 'Score',
    'player.submit': 'Submit',
    'player.submit_allocation': 'Submit Allocation',
    'player.submit_decision': 'Submit Decision',
    'player.submit_response': 'Submit Response',
    'player.advance': 'Advance Time',
    'player.complete': 'Complete Simulation',
    'player.tasks_complete': 'All Tasks Complete!',
    'player.ready_advance': 'Ready to advance to the next period',
    'player.ask_mentor': 'Ask Mentor',
    'player.budget_available': 'Budget Available',
    'player.total_allocated': 'Total Allocated',

    // Feedback
    'feedback.task_complete': 'Task Complete!',
    'feedback.well_done': 'Well Done:',
    'feedback.consider': 'Consider:',
    'feedback.consequences': 'Consequences:',
    'feedback.auto_continuing': 'Auto-continuing in 3 seconds...',

    // Debrief
    'debrief.complete': 'Simulation Complete!',
    'debrief.final_score': 'Final Score',
    'debrief.xp_earned': 'XP Earned',
    'debrief.strengths': 'Strengths',
    'debrief.improvements': 'Areas for Improvement',
    'debrief.strongest_area': 'Strongest Area',
    'debrief.risk_profile': 'Risk Profile',
    'debrief.recommendations': 'Recommendations',
    'debrief.back': 'Back to Simulations',
    'debrief.try_again': 'Try Again',

    // Hint modal
    'hint.title': 'Ask Your Mentor',
    'hint.subtitle': 'Choose how much guidance you need',
    'hint.subtle': 'Subtle Hint',
    'hint.subtle_desc': 'A guiding question to help you think',
    'hint.moderate': 'Moderate Hint',
    'hint.moderate_desc': 'Points to a relevant concept or framework',
    'hint.direct': 'Direct Hint',
    'hint.direct_desc': 'Suggests a specific approach to consider',
    'hint.consulting': 'Consulting your mentor...',
    'hint.got_it': 'Got It!',
    'hint.need_more': 'Need More Help',

    // Errors
    'error.login_required': 'Please log in to start a simulation.',
    'error.start_failed': 'Failed to start simulation. Please try again.',

    // Workspace interface
    'workspace.title': 'Workspace',
    'workspace.format': 'Format',
    'workspace.examples': 'Examples & Guidance',
    'workspace.progress': 'Progress',
    'workspace.sections': 'sections',
    'workspace.characters': 'characters',
    'workspace.submit': 'Submit Work',
    'workspace.requirements': 'Requirements',
    'workspace.minimum': 'Minimum',
    'workspace.complete_section': 'Complete',
    'workspace.section': 'section',

    // Communication interface
    'comm.title': 'Communication Center',
    'comm.stakeholders': 'Stakeholders',
    'comm.previous_messages': 'Previous Messages',
    'comm.compose': 'Compose Message',
    'comm.select_tone': 'Select tone',
    'comm.write_message': 'Write your message here...',
    'comm.send': 'Send Message',
    'comm.to': 'To',
    'comm.situation': 'Situation',

    // Analysis interface
    'analysis.title': 'Data Analysis',
    'analysis.visualization': 'Data Visualization',
    'analysis.insights': 'Key Insights',
    'analysis.questions': 'Analysis Questions',
    'analysis.your_answer': 'Your answer...',
    'analysis.select_option': 'Select the best option',

    // Prioritization interface
    'priority.title': 'Task Prioritization',
    'priority.instructions': 'Drag items to reorder by priority (most important first)',
    'priority.criteria': 'Prioritization Criteria',
    'priority.urgency': 'Urgency',
    'priority.impact': 'Impact',
    'priority.effort': 'Effort',
    'priority.submit': 'Submit Priority List',
  },
  ar: {
    // Navigation
    'nav.home': 'الرئيسية',
    'nav.simulations': 'المحاكاة',
    'nav.login': 'تسجيل الدخول',
    'nav.register': 'إنشاء حساب',
    'nav.profile': 'الملف الشخصي',
    'nav.logout': 'تسجيل الخروج',

    // Simulations page
    'sim.title': 'المحاكاة الرقمية',
    'sim.subtitle': 'تدرب على اتخاذ القرارات الواقعية في سيناريوهات غامرة. تعلم بالممارسة، ليس فقط بالمشاهدة',
    'sim.filter.modes': 'كل الأنماط',
    'sim.filter.types': 'كل الأنواع',
    'sim.filter.difficulties': 'كل المستويات',
    'sim.filter.domains': 'كل المجالات',
    'sim.start': 'بدء المحاكاة الديناميكية',
    'sim.play': 'تشغيل المحاكاة',
    'sim.loading': 'جاري تحميل المحاكاة...',
    'sim.empty': 'لم يتم العثور على محاكاة',
    'sim.minutes': 'دقيقة',
    'sim.plays': 'مرة',

    // Simulation player
    'player.week': 'الأسبوع',
    'player.day': 'اليوم',
    'player.score': 'النقاط',
    'player.submit': 'إرسال',
    'player.submit_allocation': 'إرسال التخصيص',
    'player.submit_decision': 'إرسال القرار',
    'player.submit_response': 'إرسال الرد',
    'player.advance': 'التقدم في الوقت',
    'player.complete': 'إكمال المحاكاة',
    'player.tasks_complete': 'اكتملت جميع المهام!',
    'player.ready_advance': 'جاهز للانتقال إلى الفترة التالية',
    'player.ask_mentor': 'اسأل المرشد',
    'player.budget_available': 'الميزانية المتاحة',
    'player.total_allocated': 'الإجمالي المخصص',

    // Feedback
    'feedback.task_complete': 'اكتملت المهمة!',
    'feedback.well_done': 'أحسنت:',
    'feedback.consider': 'ضع في اعتبارك:',
    'feedback.consequences': 'العواقب:',
    'feedback.auto_continuing': 'المتابعة التلقائية خلال 3 ثوانٍ...',

    // Debrief
    'debrief.complete': 'اكتملت المحاكاة!',
    'debrief.final_score': 'النتيجة النهائية',
    'debrief.xp_earned': 'نقاط الخبرة المكتسبة',
    'debrief.strengths': 'نقاط القوة',
    'debrief.improvements': 'مجالات التحسين',
    'debrief.strongest_area': 'أقوى مجال',
    'debrief.risk_profile': 'ملف المخاطر',
    'debrief.recommendations': 'التوصيات',
    'debrief.back': 'العودة إلى المحاكاة',
    'debrief.try_again': 'حاول مرة أخرى',

    // Hint modal
    'hint.title': 'اسأل مرشدك',
    'hint.subtitle': 'اختر مقدار التوجيه الذي تحتاجه',
    'hint.subtle': 'تلميح خفيف',
    'hint.subtle_desc': 'سؤال إرشادي لمساعدتك على التفكير',
    'hint.moderate': 'تلميح متوسط',
    'hint.moderate_desc': 'يشير إلى مفهوم أو إطار عمل ذي صلة',
    'hint.direct': 'تلميح مباشر',
    'hint.direct_desc': 'يقترح نهجًا محددًا للنظر فيه',
    'hint.consulting': 'جاري استشارة مرشدك...',
    'hint.got_it': 'فهمت!',
    'hint.need_more': 'أحتاج المزيد من المساعدة',

    // Errors
    'error.login_required': 'يرجى تسجيل الدخول لبدء المحاكاة.',
    'error.start_failed': 'فشل في بدء المحاكاة. يرجى المحاولة مرة أخرى.',

    // Workspace interface
    'workspace.title': 'مساحة العمل',
    'workspace.format': 'التنسيق',
    'workspace.examples': 'أمثلة وإرشادات',
    'workspace.progress': 'التقدم',
    'workspace.sections': 'أقسام',
    'workspace.characters': 'حرف',
    'workspace.submit': 'إرسال العمل',
    'workspace.requirements': 'المتطلبات',
    'workspace.minimum': 'الحد الأدنى',
    'workspace.complete_section': 'إكمال قسم',
    'workspace.section': 'قسم',

    // Communication interface
    'comm.title': 'مركز الاتصالات',
    'comm.stakeholders': 'أصحاب المصلحة',
    'comm.previous_messages': 'الرسائل السابقة',
    'comm.compose': 'كتابة رسالة',
    'comm.select_tone': 'اختر النبرة',
    'comm.write_message': 'اكتب رسالتك هنا...',
    'comm.send': 'إرسال الرسالة',
    'comm.to': 'إلى',
    'comm.situation': 'الموقف',

    // Analysis interface
    'analysis.title': 'تحليل البيانات',
    'analysis.visualization': 'تصور البيانات',
    'analysis.insights': 'رؤى رئيسية',
    'analysis.questions': 'أسئلة التحليل',
    'analysis.your_answer': 'إجابتك...',
    'analysis.select_option': 'اختر الخيار الأفضل',

    // Prioritization interface
    'priority.title': 'ترتيب أولويات المهام',
    'priority.instructions': 'اسحب العناصر لإعادة ترتيبها حسب الأولوية (الأهم أولاً)',
    'priority.criteria': 'معايير تحديد الأولويات',
    'priority.urgency': 'الاستعجال',
    'priority.impact': 'التأثير',
    'priority.effort': 'الجهد',
    'priority.submit': 'إرسال قائمة الأولويات',
  }
};

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<Language>(() => {
    const stored = localStorage.getItem('language') as Language;
    return stored && (stored === 'en' || stored === 'ar') ? stored : 'en';
  });

  useEffect(() => {
    localStorage.setItem('language', language);
    document.documentElement.lang = language;
    document.documentElement.dir = language === 'ar' ? 'rtl' : 'ltr';
  }, [language]);

  const setLanguage = (lang: Language) => {
    setLanguageState(lang);
  };

  const t = (key: string): string => {
    return translations[language][key] || key;
  };

  const isRTL = language === 'ar';

  return (
    <LanguageContext.Provider value={{ language, setLanguage, t, isRTL }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error('useLanguage must be used within LanguageProvider');
  }
  return context;
}
