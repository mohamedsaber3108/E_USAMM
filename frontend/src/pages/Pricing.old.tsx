import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import { motion } from 'framer-motion';
import SEO from '@/components/SEO';

export default function Pricing() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';

  const plans = [
    {
      name: 'Free',
      name_ar: 'مجاني',
      price: '$0',
      period: 'forever',
      period_ar: 'للأبد',
      description: 'Perfect for getting started',
      description_ar: 'مثالي للبدء',
      features: [
        'Access to 16 free courses',
        'Interactive card-based learning',
        'Basic gamification (XP, badges)',
        'Community leaderboard',
        'Course certificates',
      ],
      features_ar: [
        'الوصول إلى 16 دورة مجانية',
        'التعلم التفاعلي بالبطاقات',
        'التلعيب الأساسي (XP، شارات)',
        'لوحة المتصدرين',
        'شهادات الدورات',
      ],
      cta: 'Start Free',
      cta_ar: 'ابدأ مجاناً',
      featured: false,
    },
    {
      name: 'Pro',
      name_ar: 'احترافي',
      price: '$9.99',
      period: 'per month',
      period_ar: 'شهرياً',
      description: 'For serious learners',
      description_ar: 'للمتعلمين الجادّين',
      features: [
        'Access to ALL 55+ courses',
        'AI Coach (Masar) unlimited access',
        'Personalized learning paths',
        'Career roadmaps',
        'Priority support',
        'Advanced analytics',
        'Downloadable resources',
        'Premium certificates',
      ],
      features_ar: [
        'الوصول لجميع الـ 55+ دورة',
        'مسار AI وصول غير محدود',
        'مسارات تعلم مخصصة',
        'خرائط طريق مهنية',
        'دعم أولوية',
        'تحليلات متقدمة',
        'موارد قابلة للتحميل',
        'شهادات مميزة',
      ],
      cta: 'Start Pro',
      cta_ar: 'ابدأ الاحترافي',
      featured: true,
    },
    {
      name: 'Enterprise',
      name_ar: 'للشركات',
      price: 'Custom',
      price_ar: 'حسب الطلب',
      period: 'contact us',
      period_ar: 'اتصل بنا',
      description: 'For teams and organizations',
      description_ar: 'للفرق والمؤسسات',
      features: [
        'Everything in Pro',
        'Custom course creation',
        'Team management dashboard',
        'Advanced reporting',
        'SSO integration',
        'Dedicated account manager',
        'Custom branding',
        'API access',
      ],
      features_ar: [
        'كل ميزات الاحترافي',
        'إنشاء دورات مخصصة',
        'لوحة إدارة الفريق',
        'تقارير متقدمة',
        'تكامل SSO',
        'مدير حساب مخصص',
        'علامة تجارية مخصصة',
        'وصول API',
      ],
      cta: 'Contact Sales',
      cta_ar: 'اتصل بالمبيعات',
      featured: false,
    },
  ];

  const faqs = [
    {
      q: 'Can I upgrade or downgrade anytime?',
      q_ar: 'هل يمكنني الترقية أو التخفيض في أي وقت؟',
      a: 'Yes! You can upgrade, downgrade, or cancel your subscription at any time. Changes take effect at the start of the next billing cycle.',
      a_ar: 'نعم! يمكنك الترقية أو التخفيض أو إلغاء اشتراكك في أي وقت. تدخل التغييرات حيز التنفيذ في بداية دورة الفوترة التالية.',
    },
    {
      q: 'What payment methods do you accept?',
      q_ar: 'ما طرق الدفع التي تقبلونها؟',
      a: 'We accept all major credit cards (Visa, Mastercard, Amex) and PayPal. Enterprise customers can pay via invoice.',
      a_ar: 'نقبل جميع بطاقات الائتمان الرئيسية (Visa، Mastercard، Amex) و PayPal. يمكن للعملاء من الشركات الدفع عبر الفاتورة.',
    },
    {
      q: 'Is there a refund policy?',
      q_ar: 'هل هناك سياسة استرداد؟',
      a: 'Yes, we offer a 30-day money-back guarantee. If you\'re not satisfied, contact support for a full refund.',
      a_ar: 'نعم، نقدم ضمان استرداد الأموال لمدة 30 يومًا. إذا لم تكن راضيًا، اتصل بالدعم لاسترداد المبلغ بالكامل.',
    },
    {
      q: 'Do you offer student discounts?',
      q_ar: 'هل تقدمون خصومات للطلاب؟',
      a: 'Yes! Students with a valid .edu email get 50% off Pro plans. Contact support with your student email.',
      a_ar: 'نعم! يحصل الطلاب الذين لديهم بريد إلكتروني .edu صالح على خصم 50٪ على الخطط الاحترافية. اتصل بالدعم ببريدك الطلابي.',
    },
  ];

  return (
    <div className="min-h-screen bg-background">
      <SEO
        title="Pricing Plans | E-USAM"
        description="Choose the perfect plan for your learning journey. Start free or unlock all courses with Pro."
        url="/pricing"
      />

      {/* Header */}
      <section className="pt-24 pb-12 text-center">
        <div className="container mx-auto px-6 md:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <span className="inline-block px-4 py-1.5 bg-primary/10 text-primary text-xs font-semibold rounded-full mb-4 uppercase tracking-wider">
              {isAr ? 'الأسعار' : 'Pricing'}
            </span>
            <h1 className="text-4xl md:text-5xl font-bold text-foreground mb-4">
              {isAr ? 'خطة لكل متعلم' : 'A Plan for Every Learner'}
            </h1>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              {isAr
                ? 'ابدأ مجاناً مع 16 دورة. قم بالترقية للوصول الكامل عندما تكون جاهزًا.'
                : 'Start free with 16 courses. Upgrade for full access when you\'re ready.'}
            </p>
          </motion.div>
        </div>
      </section>

      {/* Plans */}
      <section className="pb-20">
        <div className="container mx-auto px-6 md:px-8">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl mx-auto">
            {plans.map((plan, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: i * 0.1 }}
                className={`relative rounded-2xl border p-8 bg-card ${
                  plan.featured
                    ? 'border-primary shadow-xl shadow-primary/10 scale-105'
                    : 'border-border/60 dark:border-white/8'
                }`}
              >
                {plan.featured && (
                  <span className="absolute -top-3 left-1/2 -translate-x-1/2 px-4 py-1 bg-primary text-primary-foreground text-xs font-bold rounded-full">
                    {isAr ? 'الأكثر شعبية' : 'Most Popular'}
                  </span>
                )}

                <div className="text-center mb-6">
                  <h3 className="text-xl font-bold text-foreground mb-2">
                    {isAr ? plan.name_ar : plan.name}
                  </h3>
                  <p className="text-sm text-muted-foreground mb-4">
                    {isAr ? plan.description_ar : plan.description}
                  </p>
                  <div className="mb-1">
                    <span className="text-4xl font-bold text-foreground">
                      {isAr && plan.price_ar ? plan.price_ar : plan.price}
                    </span>
                  </div>
                  <span className="text-sm text-muted-foreground">
                    {isAr ? plan.period_ar : plan.period}
                  </span>
                </div>

                <ul className="space-y-3 mb-8" dir={isAr ? 'rtl' : 'ltr'}>
                  {(isAr ? plan.features_ar : plan.features).map((feature, j) => (
                    <li key={j} className="flex items-start gap-2 text-sm">
                      <svg
                        className="w-5 h-5 text-primary flex-shrink-0 mt-0.5"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      <span className="text-muted-foreground">{feature}</span>
                    </li>
                  ))}
                </ul>

                <Link to={plan.name === 'Free' ? '/register' : '/contact'} className="block">
                  <Button
                    className={`w-full ${
                      plan.featured
                        ? 'bg-primary text-primary-foreground hover:bg-primary/90'
                        : 'bg-accent text-accent-foreground hover:bg-accent/80'
                    }`}
                    size="lg"
                  >
                    {isAr ? plan.cta_ar : plan.cta}
                  </Button>
                </Link>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section className="py-20 bg-muted/30">
        <div className="container mx-auto px-6 md:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-foreground mb-3">
              {isAr ? 'الأسئلة الشائعة' : 'Frequently Asked Questions'}
            </h2>
            <p className="text-muted-foreground">
              {isAr ? 'هل لديك أسئلة؟ لدينا إجابات.' : 'Have questions? We have answers.'}
            </p>
          </div>

          <div className="max-w-3xl mx-auto space-y-4">
            {faqs.map((faq, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: i * 0.05 }}
                className="bg-card rounded-xl border border-border/60 dark:border-white/8 p-6"
              >
                <h3 className="font-semibold text-foreground mb-2" dir={isAr ? 'rtl' : 'ltr'}>
                  {isAr ? faq.q_ar : faq.q}
                </h3>
                <p className="text-sm text-muted-foreground leading-relaxed" dir={isAr ? 'rtl' : 'ltr'}>
                  {isAr ? faq.a_ar : faq.a}
                </p>
              </motion.div>
            ))}
          </div>

          <div className="text-center mt-12">
            <p className="text-muted-foreground mb-4">
              {isAr ? 'لا تزال لديك أسئلة؟' : 'Still have questions?'}
            </p>
            <Link to="/contact">
              <Button variant="outline" size="lg">
                {isAr ? 'اتصل بنا' : 'Contact Us'}
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
