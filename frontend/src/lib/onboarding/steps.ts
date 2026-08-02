/**
 * E-USAM Platform Onboarding — Complete Feature Discovery Steps
 *
 * Each step targets a real DOM element. Steps are grouped by page.
 * The onboarding engine navigates between pages automatically.
 */

export interface OnboardingStep {
  id: string;
  page: string; // route path where this step lives
  element?: string; // CSS selector (omit for page-level intro)
  title: string;
  title_ar: string;
  description: string;
  description_ar: string;
  side?: 'top' | 'bottom' | 'left' | 'right';
  align?: 'start' | 'center' | 'end';
}

export const ONBOARDING_STEPS: OnboardingStep[] = [
  // ═══════════════════════════════════════════════════════════════════════════════
  // DASHBOARD — Your command center
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'welcome',
    page: '/dashboard',
    title: '👋 Welcome to E-USAM!',
    title_ar: '👋 مرحباً بك في E-USAM!',
    description: 'Let us show you around the platform. This quick tour will help you discover every feature. You can skip anytime or resume later.',
    description_ar: 'دعنا نريك المنصة. هذه الجولة السريعة ستساعدك على اكتشاف كل ميزة. يمكنك التخطي في أي وقت أو الاستئناف لاحقاً.',
  },
  {
    id: 'dashboard-stats',
    page: '/dashboard',
    element: '.progress-section',
    title: 'Your Progress at a Glance',
    title_ar: 'تقدمك بنظرة واحدة',
    description: 'Track your courses, XP points, streak days, and achievements. Everything updates in real-time as you learn.',
    description_ar: 'تتبع دوراتك، نقاط XP، أيام السلسلة، والإنجازات. كل شيء يتحدث لحظياً أثناء تعلمك.',
    side: 'bottom',
  },
  {
    id: 'dashboard-quick-actions',
    page: '/dashboard',
    element: '[data-tour="quick-actions"]',
    title: 'Quick Actions',
    title_ar: 'إجراءات سريعة',
    description: 'Jump directly to courses, AI coach, achievements, or certificates with one click.',
    description_ar: 'انتقل مباشرة إلى الدورات، المدرب الذكي، الإنجازات، أو الشهادات بنقرة واحدة.',
    side: 'bottom',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // NAVBAR — Navigation
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'nav-bar',
    page: '/dashboard',
    element: 'nav',
    title: 'Navigation Bar',
    title_ar: 'شريط التنقل',
    description: 'Access every section of the platform from here. Your courses, simulations, AI coach, and more are one click away.',
    description_ar: 'اوصل لأي قسم في المنصة من هنا. دوراتك، المحاكاة، المدرب الذكي، والمزيد بنقرة واحدة.',
    side: 'bottom',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // COURSES — Browse & Learn
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'courses-intro',
    page: '/categories',
    title: '📚 Course Categories',
    title_ar: '📚 فئات الدورات',
    description: 'Browse 55+ expert courses organized by category. From programming to leadership — all AI-enhanced with interactive cards.',
    description_ar: 'تصفح 55+ دورة متخصصة مصنفة حسب الفئة. من البرمجة إلى القيادة — كلها معززة بالذكاء الاصطناعي مع بطاقات تفاعلية.',
  },
  {
    id: 'courses-categories',
    page: '/categories',
    element: '[data-tour="categories-grid"]',
    title: 'Choose Your Domain',
    title_ar: 'اختر مجالك',
    description: 'Each category contains curated courses. Click any category to explore its courses and start learning immediately.',
    description_ar: 'كل فئة تحتوي على دورات منسقة. اضغط على أي فئة لاستكشاف دوراتها وابدأ التعلم فوراً.',
    side: 'top',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // MY LEARNING — Your enrolled courses
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'my-learning-intro',
    page: '/my-learning',
    title: '🎯 My Learning',
    title_ar: '🎯 تعلّمي',
    description: 'Your personal learning space. See all enrolled courses, continue where you left off, and track completion progress.',
    description_ar: 'مساحة التعلم الشخصية الخاصة بك. شاهد جميع الدورات المسجلة، تابع من حيث توقفت، وتتبع تقدم الإكمال.',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // SIMULATIONS — Learn by Doing
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'simulations-intro',
    page: '/simulations',
    title: '🎮 Interactive Simulations',
    title_ar: '🎮 المحاكاة التفاعلية',
    description: 'Practice real-world scenarios in a safe environment. Make decisions, see consequences, and build practical skills through role-play.',
    description_ar: 'تدرب على سيناريوهات واقعية في بيئة آمنة. اتخذ قرارات، شاهد العواقب، وابنِ مهارات عملية من خلال لعب الأدوار.',
  },
  {
    id: 'simulations-list',
    page: '/simulations',
    element: '[data-tour="simulations"]',
    title: 'Choose a Simulation',
    title_ar: 'اختر محاكاة',
    description: 'Browse available simulations by type: Scenario, Role-play, Case Study. Each one tests your skills in realistic situations.',
    description_ar: 'تصفح المحاكاة المتاحة حسب النوع: سيناريو، لعب أدوار، دراسة حالة. كل واحدة تختبر مهاراتك في مواقف واقعية.',
    side: 'top',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // AI COACH — Masar
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'ai-coach-intro',
    page: '/ai-coach',
    title: '🤖 Masar — AI Learning Coach',
    title_ar: '🤖 مسار — مدربك الذكي',
    description: 'Your personal AI companion. Ask questions, get course recommendations, set learning goals, and get career guidance — all in natural conversation.',
    description_ar: 'رفيقك الشخصي بالذكاء الاصطناعي. اسأل أسئلة، احصل على توصيات دورات، حدد أهداف التعلم، واحصل على توجيه مهني — كله بمحادثة طبيعية.',
  },
  {
    id: 'ai-coach-input',
    page: '/ai-coach',
    element: '[data-tour="ai-coach-input"]',
    title: 'Chat with Masar',
    title_ar: 'دردش مع مسار',
    description: 'Type any question here. Masar understands your learning context and provides personalized guidance.',
    description_ar: 'اكتب أي سؤال هنا. مسار يفهم سياق تعلمك ويقدم توجيهاً مخصصاً.',
    side: 'top',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // CAREER PATHS
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'careers-intro',
    page: '/careers',
    title: '🛤️ Career Paths',
    title_ar: '🛤️ المسارات المهنية',
    description: 'Follow curated learning paths designed by industry experts. Each path takes you from beginner to job-ready with structured courses.',
    description_ar: 'اتبع مسارات تعلم منسقة مصممة من خبراء الصناعة. كل مسار يأخذك من المبتدئ إلى الجاهز للعمل بدورات منظمة.',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // LEADERBOARD — Competition
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'leaderboard-intro',
    page: '/leaderboard',
    title: '🏆 Leaderboard',
    title_ar: '🏆 لوحة المتصدرين',
    description: 'Compete with other learners! Earn XP by completing courses and activities. Climb the ranks and showcase your dedication.',
    description_ar: 'تنافس مع متعلمين آخرين! اكسب XP بإكمال الدورات والأنشطة. ارتقِ في الترتيب وأظهر التزامك.',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // BADGES — Achievements
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'badges-intro',
    page: '/badges',
    title: '🏅 Badges & Achievements',
    title_ar: '🏅 الشارات والإنجازات',
    description: 'Earn badges for milestones: course completions, streaks, top scores. Collect them all and show off your learning journey!',
    description_ar: 'احصل على شارات للإنجازات: إكمال الدورات، السلاسل، أعلى الدرجات. اجمعها جميعاً وأظهر رحلة تعلمك!',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // CERTIFICATES — Proof of Skills
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'certificates-intro',
    page: '/certificates',
    title: '📜 Certificates',
    title_ar: '📜 الشهادات',
    description: 'Earn verified certificates upon course completion. Download them, share on LinkedIn, and prove your expertise to employers.',
    description_ar: 'احصل على شهادات موثقة عند إكمال الدورة. حمّلها، شاركها على LinkedIn، وأثبت خبرتك لأصحاب العمل.',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // BUNDLES — Course Packages
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'bundles-intro',
    page: '/bundles',
    title: '📦 Learning Bundles',
    title_ar: '📦 الباقات التعليمية',
    description: 'Bundled courses for comprehensive learning. Get multiple courses at a better price and master an entire domain systematically.',
    description_ar: 'دورات مجمعة للتعلم الشامل. احصل على عدة دورات بسعر أفضل وأتقن مجالاً كاملاً بشكل منهجي.',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // PROFILE — Settings
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'profile-intro',
    page: '/profile',
    title: '⚙️ Your Profile',
    title_ar: '⚙️ ملفك الشخصي',
    description: 'Manage your account, preferences, language, and notification settings. Customize the platform to fit your learning style.',
    description_ar: 'إدارة حسابك، تفضيلاتك، اللغة، وإعدادات الإشعارات. خصص المنصة لتناسب أسلوب تعلمك.',
  },

  // ═══════════════════════════════════════════════════════════════════════════════
  // COMPLETION
  // ═══════════════════════════════════════════════════════════════════════════════
  {
    id: 'tour-complete',
    page: '/dashboard',
    title: '🎉 You\'re All Set!',
    title_ar: '🎉 أنت جاهز!',
    description: 'You\'ve discovered all the key features. Start with a course, chat with Masar, or explore simulations. Your learning journey begins now!',
    description_ar: 'اكتشفت جميع الميزات الرئيسية. ابدأ بدورة، دردش مع مسار، أو استكشف المحاكاة. رحلتك التعليمية تبدأ الآن!',
  },
];
