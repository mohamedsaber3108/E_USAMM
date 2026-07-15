import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import SEO from '@/components/SEO';

export default function About() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';

  const values = [
    {
      icon: (
        <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
          />
        </svg>
      ),
      title: 'Active Learning',
      title_ar: 'التعلم النشط',
      desc: 'We believe learning happens by doing, not watching. Every card is designed to engage your mind.',
      desc_ar: 'نؤمن بأن التعلم يحدث من خلال الممارسة، وليس المشاهدة. كل بطاقة مصممة لإشراك عقلك.',
    },
    {
      icon: (
        <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M13 10V3L4 14h7v7l9-11h-7z"
          />
        </svg>
      ),
      title: 'Real-World Skills',
      title_ar: 'مهارات عملية',
      desc: 'Action cards force you to build, create, and solve. Leave with proof, not just notes.',
      desc_ar: 'بطاقات العمل تجبرك على البناء والإنشاء والحل. اخرج بإثبات، وليس فقط ملاحظات.',
    },
    {
      icon: (
        <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
          />
        </svg>
      ),
      title: 'Community Driven',
      title_ar: 'مجتمع متفاعل',
      desc: 'Learn alongside thousands of motivated learners. Discussion cards foster peer learning.',
      desc_ar: 'تعلم جنبًا إلى جنب مع آلاف المتعلمين المتحمسين. بطاقات النقاش تعزز التعلم من الأقران.',
    },
    {
      icon: (
        <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M3.055 11H5a2 2 0 012 2v1a2 2 0 002 2 2 2 0 012 2v2.945M8 3.935V5.5A2.5 2.5 0 0010.5 8h.5a2 2 0 012 2 2 2 0 104 0 2 2 0 012-2h1.064M15 20.488V18a2 2 0 012-2h3.064M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
      ),
      title: 'Bilingual by Design',
      title_ar: 'ثنائي اللغة بالتصميم',
      desc: 'Every course is available in Arabic and English. Learn in the language you think in.',
      desc_ar: 'كل دورة متاحة بالعربية والإنجليزية. تعلم باللغة التي تفكر بها.',
    },
  ];

  const stats = [
    { value: '55+', label: 'Expert Courses', label_ar: 'دورة متخصصة' },
    { value: '620+', label: 'Interactive Cards', label_ar: 'بطاقة تفاعلية' },
    { value: '9', label: 'Learning Domains', label_ar: 'مجال تعليمي' },
    { value: '500+', label: 'Active Learners', label_ar: 'متعلم نشط' },
  ];

  return (
    <div className="min-h-screen bg-background">
      <SEO
        title="About Us | E-USAM"
        description="Learn about E-USAM's mission to transform education with interactive card-based learning, gamification, and AI coaching."
        url="/about"
      />

      {/* Hero */}
      <section className="pt-24 pb-16 bg-gradient-to-b from-primary/5 to-transparent">
        <div className="container mx-auto px-6 md:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="max-w-3xl mx-auto text-center"
          >
            <span className="inline-block px-4 py-1.5 bg-primary/10 text-primary text-xs font-semibold rounded-full mb-4 uppercase tracking-wider">
              {isAr ? 'من نحن' : 'About Us'}
            </span>
            <h1 className="text-4xl md:text-5xl font-bold text-foreground mb-6">
              {isAr ? 'نعيد تعريف التعلم عبر الإنترنت' : 'Redefining Online Learning'}
            </h1>
            <p className="text-lg text-muted-foreground leading-relaxed" dir={isAr ? 'rtl' : 'ltr'}>
              {isAr
                ? 'E-USAM منصة تعليمية مبنية على الاعتقاد بأن التعلم الحقيقي يحدث من خلال الفعل، وليس المشاهدة السلبية. نحن نستخدم التلعيب، والذكاء الاصطناعي، ونظام البطاقات التفاعلية الفريد لجعل كل درس لا يُنسى.'
                : 'E-USAM is an education platform built on the belief that real learning happens through action, not passive watching. We use gamification, AI coaching, and a unique card-based system to make every lesson stick.'}
            </p>
          </motion.div>
        </div>
      </section>

      {/* Stats */}
      <section className="py-12">
        <div className="container mx-auto px-6 md:px-8">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 max-w-4xl mx-auto">
            {stats.map((stat, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.5, delay: i * 0.1 }}
                className="text-center"
              >
                <div className="text-4xl font-bold text-primary mb-2">{stat.value}</div>
                <div className="text-sm text-muted-foreground">{isAr ? stat.label_ar : stat.label}</div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Mission */}
      <section className="py-20 bg-muted/30">
        <div className="container mx-auto px-6 md:px-8">
          <div className="max-w-4xl mx-auto">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.6 }}
              className="text-center mb-12"
            >
              <h2 className="text-3xl font-bold text-foreground mb-4">
                {isAr ? 'مهمتنا' : 'Our Mission'}
              </h2>
              <p className="text-lg text-muted-foreground leading-relaxed max-w-2xl mx-auto" dir={isAr ? 'rtl' : 'ltr'}>
                {isAr
                  ? 'تمكين المتعلمين في الشرق الأوسط وحول العالم من بناء مهارات حقيقية من خلال تجارب تعلم تفاعلية ومشوقة وقائمة على الأدلة. نحن نؤمن بأن التعليم يجب أن يكون ممتعًا وفعالًا وفي متناول الجميع.'
                  : 'To empower learners across the Middle East and beyond to build real-world skills through interactive, engaging, and evidence-based learning experiences. We believe education should be fun, effective, and accessible to everyone.'}
              </p>
            </motion.div>
          </div>
        </div>
      </section>

      {/* Values */}
      <section className="py-20">
        <div className="container mx-auto px-6 md:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-foreground mb-3">
              {isAr ? 'قيمنا' : 'Our Values'}
            </h2>
            <p className="text-muted-foreground">
              {isAr ? 'المبادئ التي توجه كل قرار نتخذه' : 'The principles that guide every decision we make'}
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 max-w-5xl mx-auto">
            {values.map((value, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.6, delay: i * 0.1 }}
                className="bg-card rounded-xl border border-border/60 dark:border-white/8 p-6 hover:border-primary/20 hover:shadow-lg transition-all duration-300"
              >
                <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center text-primary mb-4">
                  {value.icon}
                </div>
                <h3 className="font-bold text-foreground mb-2" dir={isAr ? 'rtl' : 'ltr'}>
                  {isAr ? value.title_ar : value.title}
                </h3>
                <p className="text-sm text-muted-foreground leading-relaxed" dir={isAr ? 'rtl' : 'ltr'}>
                  {isAr ? value.desc_ar : value.desc}
                </p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* How We're Different */}
      <section className="py-20 bg-gradient-to-b from-transparent to-primary/5">
        <div className="container mx-auto px-6 md:px-8">
          <div className="max-w-4xl mx-auto">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.6 }}
              className="text-center mb-12"
            >
              <h2 className="text-3xl font-bold text-foreground mb-4">
                {isAr ? 'كيف نختلف' : 'How We\'re Different'}
              </h2>
            </motion.div>

            <div className="space-y-6">
              {[
                {
                  title: '5 Card Types, Not Just Videos',
                  title_ar: '5 أنواع بطاقات، وليس مجرد فيديوهات',
                  desc: 'Knowledge cards teach, Quiz cards test, Action cards build, Discussion cards reflect, and Power cards challenge. Each type activates a different cognitive mode.',
                  desc_ar: 'بطاقات المعرفة تعلّم، بطاقات الاختبار تختبر، بطاقات العمل تبني، بطاقات النقاش تتأمل، وبطاقات القوة تتحدى. كل نوع ينشّط وضعًا معرفيًا مختلفًا.',
                },
                {
                  title: 'AI Coach, Not Search',
                  title_ar: 'مدرب ذكاء اصطناعي، وليس بحث',
                  desc: 'Masar (مسار) understands your goals, skill level, and interests. It builds personalized learning paths and adapts recommendations as you progress.',
                  desc_ar: 'مسار يفهم أهدافك ومستوى مهاراتك واهتماماتك. يبني مسارات تعلم مخصصة ويكيّف التوصيات مع تقدمك.',
                },
                {
                  title: 'Gamification That Matters',
                  title_ar: 'تلعيب ذو معنى',
                  desc: 'Points, badges, and leaderboards aren\'t gimmicks here — they map directly to real progress. Every XP point = a skill you actually learned.',
                  desc_ar: 'النقاط والشارات ولوحات المتصدرين ليست حيلًا هنا — إنها تعكس تقدمًا حقيقيًا. كل نقطة XP = مهارة تعلمتها بالفعل.',
                },
                {
                  title: 'Built for Arabic Speakers',
                  title_ar: 'مبنية للناطقين بالعربية',
                  desc: 'Every course is fully bilingual. RTL support isn\'t an afterthought — it\'s built into every component.',
                  desc_ar: 'كل دورة ثنائية اللغة بالكامل. دعم RTL ليس فكرة لاحقة — إنه مبني في كل مكون.',
                },
              ].map((item, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -20 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.6, delay: i * 0.1 }}
                  className="bg-card rounded-xl border border-border/60 dark:border-white/8 p-6"
                >
                  <h3 className="font-bold text-foreground mb-2" dir={isAr ? 'rtl' : 'ltr'}>
                    {isAr ? item.title_ar : item.title}
                  </h3>
                  <p className="text-sm text-muted-foreground leading-relaxed" dir={isAr ? 'rtl' : 'ltr'}>
                    {isAr ? item.desc_ar : item.desc}
                  </p>
                </motion.div>
              ))}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
