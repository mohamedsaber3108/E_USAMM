import { Link, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { motion, useScroll, useTransform, useMotionValue, useSpring } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { coursesApi, categoriesApi, CourseListItem } from '@/api';
import { Button } from '@/components/ui/button';
import { useState, useEffect, useRef, useCallback } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import SEO, { buildOrganizationJsonLd, buildWebSiteJsonLd } from '@/components/SEO';
import { CategoryIcon, getCategoryColors } from '@/components/CategoryIcon';
import { ExploreCoursesModal } from '@/components/ExploreCoursesModal';
import BundlesSection from '@/components/BundlesSection';

/* ─── Reveal Variants ───────────────────────────────────── */
function Reveal({ children, className = '', delay = 0 }: { children: React.ReactNode; className?: string; delay?: number }) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y: 40 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-80px' }}
      transition={{ duration: 0.7, delay, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}

function RevealScale({ children, className = '', delay = 0 }: { children: React.ReactNode; className?: string; delay?: number }) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, scale: 0.92 }}
      whileInView={{ opacity: 1, scale: 1 }}
      viewport={{ once: true, margin: '-60px' }}
      transition={{ duration: 0.6, delay, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}

function RevealSlide({ children, className = '', delay = 0, direction = 'left' }: { children: React.ReactNode; className?: string; delay?: number; direction?: 'left' | 'right' }) {
  const { i18n } = useTranslation();
  const isRTL = i18n.language === 'ar';
  // Auto-flip direction for RTL: left becomes right and vice versa
  const effectiveDirection = isRTL ? (direction === 'left' ? 'right' : 'left') : direction;
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, x: effectiveDirection === 'left' ? -40 : 40 }}
      whileInView={{ opacity: 1, x: 0 }}
      viewport={{ once: true, margin: '-60px' }}
      transition={{ duration: 0.7, delay, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}

/* ─── Scroll Indicator with RTL-aware parallax ─────────────── */
function ScrollIndicator() {
  const { i18n } = useTranslation();
  const isRTL = i18n.language === 'ar';
  const { scrollYProgress } = useScroll();
  
  // Parallax effect that works in both LTR and RTL directions
  const y = useTransform(scrollYProgress, [0, 0.15], [0, 20]);
  const opacity = useTransform(scrollYProgress, [0, 0.1], [1, 0]);
  
  return (
    <motion.div
      style={{ y, opacity }}
      className="flex flex-col items-center gap-2"
    >
      <span className="text-white/50 text-xs font-medium tracking-wider uppercase">
        {isRTL ? 'اسحب للأسفل' : 'Scroll Down'}
      </span>
      <motion.div
        animate={{ y: [0, 8, 0] }}
        transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
        className="w-6 h-10 rounded-full border-2 border-white/30 flex justify-center pt-2"
      >
        <motion.div
          animate={{ y: [0, 12, 0] }}
          transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
          className="w-1.5 h-1.5 rounded-full bg-white/60"
        />
      </motion.div>
      <motion.svg
        xmlns="http://www.w3.org/2000/svg"
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="text-white/40"
        style={{ transform: isRTL ? 'rotate(90deg)' : 'rotate(-90deg)' }}
      >
        <path d="M5 12h14" />
        <path d="m12 5 7 7-7 7" />
      </motion.svg>
    </motion.div>
  );
}

/* ─── Animated Counter ──────────────────────────────────── */
function useCountUp(target: number, duration = 2200) {
  const [count, setCount] = useState(0);
  const [started, setStarted] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting && !started) setStarted(true); },
      { threshold: 0.3 }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, [started]);

  useEffect(() => {
    if (!started) return;
    const start = performance.now();
    const tick = (now: number) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 4);
      setCount(Math.floor(eased * target));
      if (progress < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }, [started, target, duration]);

  return { count, ref };
}

/* ─── Floating Orbs Background ──────────────────────────── */
function FloatingOrbs() {
  return (
    <div className="absolute inset-0 overflow-hidden pointer-events-none">
      <motion.div
        className="absolute w-[600px] h-[600px] rounded-full bg-gradient-to-br from-teal-500/[0.07] to-emerald-500/[0.04] blur-[100px]"
        animate={{ x: [0, 30, -20, 0], y: [0, -20, 30, 0] }}
        transition={{ duration: 20, repeat: Infinity, ease: 'linear' }}
        style={{ top: '-10%', insetInlineEnd: '-10%' }}
      />
      <motion.div
        className="absolute w-[500px] h-[500px] rounded-full bg-gradient-to-tr from-blue-500/[0.05] to-teal-500/[0.03] blur-[80px]"
        animate={{ x: [0, -25, 15, 0], y: [0, 25, -15, 0] }}
        transition={{ duration: 25, repeat: Infinity, ease: 'linear' }}
        style={{ bottom: '-5%', insetInlineStart: '-5%' }}
      />
      <motion.div
        className="absolute w-[300px] h-[300px] rounded-full bg-gradient-to-r from-violet-500/[0.04] to-teal-500/[0.03] blur-[60px]"
        animate={{ x: [0, 15, -10, 0], y: [0, -15, 10, 0] }}
        transition={{ duration: 15, repeat: Infinity, ease: 'linear' }}
        style={{ top: '40%', insetInlineStart: '30%' }}
      />
    </div>
  );
}

/* ─── Hero Interactive Card Stack ───────────────────────── */
function HeroVisual() {
  const containerRef = useRef<HTMLDivElement>(null);
  const mouseX = useMotionValue(0);
  const mouseY = useMotionValue(0);
  const rotateX = useSpring(useTransform(mouseY, [-200, 200], [8, -8]), { stiffness: 100, damping: 30 });
  const rotateY = useSpring(useTransform(mouseX, [-200, 200], [-8, 8]), { stiffness: 100, damping: 30 });

  const handleMouse = useCallback((e: React.MouseEvent) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    mouseX.set(e.clientX - rect.left - rect.width / 2);
    mouseY.set(e.clientY - rect.top - rect.height / 2);
  }, [mouseX, mouseY]);

  const cards = [
    { label: 'Knowledge', color: 'from-teal-500 to-teal-700', rotate: -12, y: 20, icon: <svg className="w-7 h-7" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" /></svg> },
    { label: 'Quiz', color: 'from-indigo-500 to-indigo-700', rotate: 4, y: -10, icon: <svg className="w-7 h-7" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg> },
    { label: 'Action', color: 'from-emerald-500 to-emerald-700', rotate: 10, y: 5, icon: <svg className="w-7 h-7" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg> },
  ];

  return (
    <motion.div
      ref={containerRef}
      onMouseMove={handleMouse}
      onMouseLeave={() => { mouseX.set(0); mouseY.set(0); }}
      style={{ rotateX, rotateY, transformStyle: 'preserve-3d' }}
      className="relative w-80 h-96 md:w-96 md:h-[420px] lg:w-[420px] lg:h-[480px] perspective-[1200px]"
    >
      {cards.map((c, i) => (
        <motion.div
          key={i}
          className={`absolute inset-0 bg-gradient-to-br ${c.color} rounded-3xl shadow-2xl flex flex-col items-center justify-center gap-4 border border-white/20`}
          initial={{ opacity: 0, y: 80, rotate: 0 }}
          animate={{ opacity: 1, y: c.y, rotate: c.rotate }}
          transition={{ duration: 1, delay: 0.6 + i * 0.2, ease: [0.22, 1, 0.36, 1] }}
          style={{ transformStyle: 'preserve-3d', zIndex: (i + 1) * 10 }}
          whileHover={{ scale: 1.04, transition: { duration: 0.3 } }}
        >
          <div className="w-16 h-16 rounded-2xl bg-white/15 backdrop-blur-sm flex items-center justify-center text-white shadow-inner">
            {c.icon}
          </div>
          <span className="text-white font-semibold text-base tracking-wide">{c.label}</span>
          <div className="flex gap-2 mt-1">
            {[...Array(3)].map((_, j) => (
              <div key={j} className="w-10 h-2 bg-white/20 rounded-full" />
            ))}
          </div>
          <div className="mt-2 px-5 py-2 bg-white/10 rounded-full text-sm text-white/70 font-medium backdrop-blur-sm border border-white/10">
            +{(i + 1) * 10} pts
          </div>
        </motion.div>
      ))}
      {/* Glow effect behind cards */}
      <div className="absolute inset-0 -z-10 bg-gradient-to-br from-teal-400/20 to-emerald-400/10 rounded-full blur-[60px] scale-75" />
    </motion.div>
  );
}

/* ─── Course Card ─────────────────────────────────────────── */
function CourseCard({ course, index }: { course: CourseListItem; index: number }) {
  const { t } = useTranslation();
  const thumbnailGradients = ['from-teal-600 to-teal-800','from-indigo-600 to-indigo-800','from-emerald-600 to-emerald-800','from-violet-600 to-violet-800','from-amber-500 to-orange-600'];
  const patternList = ['thumbnail-pattern-dots','thumbnail-pattern-waves','thumbnail-pattern-geo'];
  const hash = course.title.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
  const gradient = thumbnailGradients[hash % thumbnailGradients.length];
  const pattern = patternList[Math.floor(hash / 3) % patternList.length];

  return (
    <motion.div
      initial={{ opacity: 0, y: 30 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-40px' }}
      transition={{ duration: 0.6, delay: index * 0.1, ease: [0.22, 1, 0.36, 1] }}
    >
      <Link to={`/courses/${course.slug}`} className="group block flex-shrink-0 w-[300px] md:w-auto snap-start">
        <div className="bg-card rounded-2xl border border-border/60 dark:border-white/8 overflow-hidden shadow-sm hover:shadow-2xl hover:shadow-primary/5 transition-all duration-500 hover:-translate-y-2 h-full">
          <div className="aspect-[16/10] relative overflow-hidden">
            {course.thumbnail ? (
              <img src={course.thumbnail} alt={course.title} className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-110" loading="lazy" />
            ) : (
              <div className={`w-full h-full bg-gradient-to-br ${gradient} ${pattern} flex items-center justify-center transition-transform duration-700 group-hover:scale-110`}>
                <span className="text-white/15 text-8xl font-bold select-none">{course.title.charAt(0)}</span>
              </div>
            )}
            <div className="absolute inset-0 bg-gradient-to-t from-black/50 via-black/10 to-transparent" />
            {course.is_featured && (
              <span className="absolute top-3 start-3 bg-amber-400/90 text-amber-900 text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-md backdrop-blur-sm flex items-center gap-1">
                <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20"><path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" /></svg>
                {t('courses.featured')}
              </span>
            )}
            <span className={`absolute bottom-3 start-3 text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-md ${course.difficulty === 'beginner' ? 'badge-beginner' : course.difficulty === 'intermediate' ? 'badge-intermediate' : 'badge-advanced'}`}>
              {t(`courses.${course.difficulty}`)}
            </span>
          </div>
          <div className="p-5">
            <p className="text-[10px] font-bold text-primary uppercase tracking-widest mb-2">{course.category_name}</p>
            <h3 className="text-base font-semibold text-card-foreground line-clamp-2 mb-2 group-hover:text-primary transition-colors duration-300 leading-tight">
              {course.title}
            </h3>
            <p className="text-sm text-muted-foreground mb-3">{course.instructor_name}</p>
            <div className="flex items-center justify-between text-xs font-medium text-muted-foreground pt-3 border-t border-border/50">
              <span className="flex items-center gap-1.5">
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                {course.duration_hours}h · {course.total_cards} cards
              </span>
              <span className={`font-bold text-base ${course.pricing_type === 'free' ? 'text-success' : 'text-primary'}`}>
                {course.pricing_type === 'free' ? t('courses.free') : `$${course.price}`}
              </span>
            </div>
          </div>
        </div>
      </Link>
    </motion.div>
  );
}

/* ─── Testimonial Card ───────────────────────────────────── */
function TestimonialCard({ name, role, quote, delay }: { name: string; role: string; quote: string; delay: number }) {
  return (
    <Reveal delay={delay}>
      <div className="bg-card rounded-2xl border border-border/60 dark:border-white/8 p-6 md:p-8 hover:border-primary/20 transition-all duration-300 hover:shadow-lg h-full flex flex-col">
        <div className="flex gap-1 mb-4">
          {[...Array(5)].map((_, i) => (
            <svg key={i} className="w-4 h-4 text-amber-400" fill="currentColor" viewBox="0 0 20 20"><path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" /></svg>
          ))}
        </div>
        <p className="text-sm text-muted-foreground leading-relaxed flex-1 italic">"{quote}"</p>
        <div className="mt-5 pt-5 border-t border-border/50 flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary/20 to-primary/5 flex items-center justify-center text-primary font-bold text-sm">
            {name.charAt(0)}
          </div>
          <div>
            <p className="text-sm font-semibold text-foreground">{name}</p>
            <p className="text-xs text-muted-foreground">{role}</p>
          </div>
        </div>
      </div>
    </Reveal>
  );
}

/* ─── Main Landing Page ──────────────────────────────────── */
export default function Landing() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [showExploreModal, setShowExploreModal] = useState(false);
  
  // Smart navigation: logged-in users go to My Learning, others go to register
  const handleStartLearning = () => {
    if (user) {
      navigate('/my-learning');
    } else {
      navigate('/register');
    }
  };
  
  const { data: coursesData } = useQuery({
    queryKey: ['courses', 'featured'],
    queryFn: () => coursesApi.fetchAll({ is_featured: true, page_size: 6 }),
  });
  const { data: categoriesData } = useQuery({
    queryKey: ['categories'],
    queryFn: () => categoriesApi.fetchAll(),
  });

  const courses = coursesData?.data?.results || [];
  const categories = categoriesData?.data || [];

  const heroRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({ target: heroRef, offset: ['start start', 'end start'] });
  const heroY = useTransform(scrollYProgress, [0, 1], [0, 120]);
  const heroOpacity = useTransform(scrollYProgress, [0, 0.7], [1, 0]);

  return (
    <div className="overflow-x-hidden">
      <SEO
        title="AI-Powered Learning Platform"
        description="Transform your career with gamified courses, AI coaching, and personalized learning paths. Learn in Arabic and English."
        url="/"
        jsonLd={{ ...buildOrganizationJsonLd(), ...buildWebSiteJsonLd() }}
      />

      {/* ══════════════════════════════════════════════════════════
          HERO — Premium, immersive, conversion-focused
      ══════════════════════════════════════════════════════════ */}
      <section ref={heroRef} className="relative min-h-[94vh] flex items-center overflow-hidden">
        {/* Layered background */}
        <div className="absolute inset-0 bg-gradient-to-b from-[#041414] via-[#071e1e] to-[#0a2a2a]" />
        <div className="absolute inset-0">
          <div className="absolute top-0 end-0 w-[800px] h-[800px] bg-teal-500/[0.08] rounded-full blur-[120px] -translate-y-1/4 translate-x-1/4 rtl:-translate-x-1/4" />
          <div className="absolute bottom-0 start-0 w-[600px] h-[600px] bg-emerald-400/[0.06] rounded-full blur-[100px] translate-y-1/4 -translate-x-1/4 rtl:translate-x-1/4" />
          <div className="absolute top-1/2 start-1/2 -translate-x-1/2 -translate-y-1/2 w-[1000px] h-[600px] bg-teal-400/[0.03] rounded-full blur-[150px] rotate-12" />
        </div>
        {/* Subtle grid */}
        <div className="absolute inset-0 opacity-[0.025]"
          style={{ backgroundImage: 'linear-gradient(rgba(255,255,255,0.1) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.1) 1px, transparent 1px)', backgroundSize: '64px 64px' }} />

        <motion.div style={{ y: heroY, opacity: heroOpacity }} className="container mx-auto px-6 md:px-8 relative z-10 py-20 md:py-32">
          <div className="flex flex-col lg:flex-row items-center gap-16 lg:gap-20">
            {/* Left - Content */}
            <div className="flex-1 max-w-2xl text-white">
              <motion.div
                initial={{ opacity: 0, y: 24 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.1, ease: [0.22, 1, 0.36, 1] }}
                className="inline-flex items-center gap-2.5 bg-white/[0.06] backdrop-blur-md border border-white/[0.08] rounded-full px-5 py-2.5 text-sm text-teal-200/80 mb-8"
              >
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-400" />
                </span>
                {t('landing.hero.badge')}
              </motion.div>

              <motion.h1
                initial={{ opacity: 0, y: 24 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.2, ease: [0.22, 1, 0.36, 1] }}
                className="text-[2.75rem] md:text-[3.5rem] lg:text-[4rem] font-bold leading-[1.08] mb-7 tracking-tight"
              >
                {t('landing.hero.title')}{' '}
                <br className="hidden sm:block" />
                <span className="relative inline-block">
                  <span className="text-transparent bg-clip-text bg-gradient-to-r from-teal-300 via-emerald-300 to-cyan-300">
                    {t('landing.hero.titleHighlight')}
                  </span>
                  <motion.span
                    className="absolute -bottom-1 inset-x-0 h-[3px] bg-gradient-to-r from-teal-400 to-emerald-400 rounded-full origin-left rtl:origin-right"
                    initial={{ scaleX: 0 }}
                    animate={{ scaleX: 1 }}
                    transition={{ duration: 0.8, delay: 0.8, ease: [0.22, 1, 0.36, 1] }}
                  />
                </span>
              </motion.h1>

              <motion.p
                initial={{ opacity: 0, y: 24 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.35, ease: [0.22, 1, 0.36, 1] }}
                className="text-[1.1rem] text-teal-100/60 mb-10 leading-relaxed max-w-lg"
              >
                {t('landing.hero.subtitle')}
              </motion.p>

              <motion.div
                initial={{ opacity: 0, y: 24 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.45, ease: [0.22, 1, 0.36, 1] }}
                className="flex flex-wrap gap-4 mb-10"
              >
                <Button size="lg" onClick={handleStartLearning} className="bg-white text-[#0a2929] hover:bg-teal-50 font-semibold px-8 shadow-xl shadow-black/30 text-base md:text-lg h-14 md:h-16 rounded-xl group hover:scale-105 active:scale-95 transition-transform">
                  {t('landing.hero.cta')}
                  <svg className="w-5 h-5 ms-2 transition-transform duration-300 group-hover:translate-x-1 rtl:group-hover:-translate-x-1 rtl:rotate-180" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" /></svg>
                </Button>
                <Button size="lg" variant="outline" onClick={() => setShowExploreModal(true)} className="border-white/15 text-white bg-white/[0.04] hover:bg-white/[0.08] hover:text-white hover:border-white/25 px-8 text-base md:text-lg backdrop-blur-sm h-14 md:h-16 rounded-xl hover:scale-105 active:scale-95 transition-all">
                  {t('landing.hero.ctaSecondary')}
                </Button>
              </motion.div>

              {/* Social proof strip */}
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.6, ease: [0.22, 1, 0.36, 1] }}
                className="flex items-center gap-6 flex-wrap"
              >
                <div className="flex items-center gap-3">
                  <div className="flex -space-x-2.5 rtl:space-x-reverse">
                    {['A','S','M','K'].map((letter, i) => (
                      <div key={i} className="w-8 h-8 rounded-full border-2 border-[#0a2929] bg-gradient-to-br from-teal-400 to-emerald-500 flex items-center justify-center text-[10px] font-bold text-white">
                        {letter}
                      </div>
                    ))}
                  </div>
                  <div className="text-sm text-teal-200/60">
                    {t('landing.hero.learnersJoined')}
                  </div>
                </div>
                <div className="hidden sm:flex items-center gap-1.5 text-sm text-teal-200/60">
                  <div className="flex gap-0.5">
                    {[...Array(5)].map((_, i) => (
                      <svg key={i} className="w-3.5 h-3.5 text-amber-400" fill="currentColor" viewBox="0 0 20 20"><path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" /></svg>
                    ))}
                  </div>
                  <span>{t('landing.hero.ratingText')}</span>
                </div>
              </motion.div>
            </div>

            {/* Right - Visual */}
            <motion.div
              initial={{ opacity: 0, scale: 0.85 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 1, delay: 0.5, ease: [0.22, 1, 0.36, 1] }}
              className="flex-shrink-0 hidden lg:block"
            >
              <HeroVisual />
            </motion.div>
          </div>
        </motion.div>

        {/* Scroll indicator - RTL aware */}
        <motion.div
          className="absolute bottom-10 start-1/2 -translate-x-1/2 z-10"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 1.5 }}
        >
          <ScrollIndicator />
        </motion.div>
      </section>

      {/* ══════════════════════════════════════════════════════════
          STATS — Floating, glassmorphic
      ══════════════════════════════════════════════════════════ */}
      <section className="relative -mt-16 z-20 pb-12">
        <div className="container mx-auto px-6 md:px-8">
          <motion.div
            initial={{ opacity: 0, y: 40 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
            className="bg-card/80 dark:bg-card/60 backdrop-blur-xl border border-border/80 dark:border-white/10 rounded-2xl shadow-xl shadow-black/5 dark:shadow-black/20 p-8 md:p-10"
          >
            <div className="grid grid-cols-2 md:grid-cols-4 gap-8 md:gap-6">
              {[
                { value: 55, label: t('landing.stats.courses'), suffix: '+', icon: <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" /></svg> },
                { value: 620, label: t('landing.stats.cards'), suffix: '+', icon: <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" /></svg> },
                { value: 9, label: t('landing.stats.categories'), suffix: '', icon: <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zm10 0a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zm10 0a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" /></svg> },
                { value: 16, label: t('landing.stats.free'), suffix: '', icon: <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg> },
              ].map((stat, i) => {
                const { count, ref } = useCountUp(stat.value);
                return (
                  <div key={i} ref={ref} className="flex flex-col items-center text-center gap-2">
                    <div className="w-10 h-10 rounded-xl bg-primary/8 flex items-center justify-center text-primary mb-1">
                      {stat.icon}
                    </div>
                    <div className="text-4xl md:text-5xl lg:text-6xl font-bold text-foreground tabular-nums tracking-tight">
                      {count}{stat.suffix}
                    </div>
                    <div className="text-sm text-muted-foreground font-medium">{stat.label}</div>
                  </div>
                );
              })}
            </div>
          </motion.div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════
          HOW IT WORKS — Clean, visual timeline
      ══════════════════════════════════════════════════════════ */}
      <section className="py-28 md:py-36 bg-background relative">
        <FloatingOrbs />
        <div className="container mx-auto px-6 md:px-8 relative z-10">
          <Reveal className="text-center mb-16 md:mb-20">
            <span className="inline-flex items-center gap-2 text-xs font-semibold text-primary uppercase tracking-[0.2em] mb-4">
              <span className="w-8 h-px bg-primary/40" />
              {t('landing.howItWorks.label')}
              <span className="w-8 h-px bg-primary/40" />
            </span>
            <h2 className="text-3xl md:text-[2.5rem] font-bold text-foreground mb-4 leading-tight">
              {t('landing.howItWorks.title')}
            </h2>
            <p className="text-muted-foreground max-w-md mx-auto">{t('landing.howItWorks.subtitle')}</p>
          </Reveal>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 md:gap-8 max-w-5xl mx-auto relative">
            {/* Animated connector */}
            <div className="hidden md:block absolute top-20 start-[18%] end-[18%] h-px">
              <motion.div
                className="h-full bg-gradient-to-r from-primary/30 via-primary/50 to-primary/30"
                initial={{ scaleX: 0 }}
                whileInView={{ scaleX: 1 }}
                viewport={{ once: true }}
                transition={{ duration: 1, delay: 0.3, ease: [0.22, 1, 0.36, 1] }}
                style={{ originX: 0 }}
              />
            </div>

            {[
              {
                num: '01',
                title: t('landing.howItWorks.step1Title'),
                desc: t('landing.howItWorks.step1Desc'),
                icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" /></svg>,
                gradient: 'from-teal-500/10 to-teal-500/5',
              },
              {
                num: '02',
                title: t('landing.howItWorks.step2Title'),
                desc: t('landing.howItWorks.step2Desc'),
                icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" /></svg>,
                gradient: 'from-blue-500/10 to-blue-500/5',
              },
              {
                num: '03',
                title: t('landing.howItWorks.step3Title'),
                desc: t('landing.howItWorks.step3Desc'),
                icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0 001.946.806 3.42 3.42 0 013.138 3.138 3.42 3.42 0 00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138 3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806 3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438 3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z" /></svg>,
                gradient: 'from-emerald-500/10 to-emerald-500/5',
              },
            ].map((step, i) => (
              <RevealScale key={i} delay={i * 0.15}>
                <div className={`relative flex flex-col items-center text-center p-8 md:p-10 bg-gradient-to-b ${step.gradient} rounded-2xl border border-border/60 dark:border-white/8 hover:border-primary/20 hover:shadow-xl hover:shadow-primary/5 transition-all duration-500 group h-full`}>
                  <div className="absolute -top-3.5 left-1/2 -translate-x-1/2 px-3 py-1 bg-primary text-primary-foreground text-[11px] font-bold rounded-full shadow-md">
                    {step.num}
                  </div>
                  <div className="w-14 h-14 rounded-2xl bg-background border border-border/80 flex items-center justify-center text-primary mb-6 mt-2 shadow-sm group-hover:shadow-md group-hover:border-primary/30 transition-all duration-300">
                    {step.icon}
                  </div>
                  <h3 className="font-bold text-foreground text-lg mb-2">{step.title}</h3>
                  <p className="text-muted-foreground text-sm leading-relaxed">{step.desc}</p>
                </div>
              </RevealScale>
            ))}
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════
          FEATURES — Bento Grid Layout
      ══════════════════════════════════════════════════════════ */}
      <section className="py-28 md:py-36 bg-muted/30 relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-background via-transparent to-background opacity-40" />
        <div className="container mx-auto px-6 md:px-8 relative z-10">
          <Reveal className="text-center mb-16 md:mb-20">
            <span className="inline-flex items-center gap-2 text-xs font-semibold text-primary uppercase tracking-[0.2em] mb-4">
              <span className="w-8 h-px bg-primary/40" />
              {t('landing.whyUs.label')}
              <span className="w-8 h-px bg-primary/40" />
            </span>
            <h2 className="text-3xl md:text-[2.5rem] font-bold text-foreground mb-4 leading-tight">
              {t('landing.whyUs.title')}
            </h2>
            <p className="text-muted-foreground max-w-lg mx-auto">{t('landing.whyUs.subtitle')}</p>
          </Reveal>

          {/* Bento grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-5 max-w-6xl mx-auto">
            {/* Large featured card */}
            <RevealSlide direction="left" className="md:col-span-2 lg:col-span-2 lg:row-span-2">
              <div className="h-full bg-gradient-to-br from-[#071e1e] to-[#0d3333] rounded-2xl p-8 md:p-10 border border-white/10 text-white relative overflow-hidden group">
                <div className="absolute top-0 end-0 w-64 h-64 bg-teal-500/10 rounded-full blur-[80px] group-hover:bg-teal-500/15 transition-all duration-700" />
                <div className="relative">
                  <div className="w-12 h-12 rounded-xl bg-white/10 flex items-center justify-center mb-6">
                    <svg className="w-6 h-6 text-teal-300" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" /></svg>
                  </div>
                  <h3 className="text-2xl md:text-[1.75rem] font-bold mb-3 leading-tight">{t('landing.whyUs.cardTitle')}</h3>
                  <p className="text-teal-100/60 leading-relaxed max-w-md mb-8">
                    {t('landing.method.subtitle')}
                  </p>
                  <div className="flex gap-2 flex-wrap">
                    {[t('landing.method.knowledge'), t('landing.method.quiz'), t('landing.method.action'), t('landing.method.discussion'), t('landing.method.power')].map((type, i) => (
                      <span key={i} className="px-3 py-1.5 bg-white/[0.07] rounded-lg text-xs font-medium text-teal-200/80 border border-white/[0.08]">{type}</span>
                    ))}
                  </div>
                </div>
              </div>
            </RevealSlide>

            {/* Smaller cards */}
            <RevealSlide direction="right" delay={0.1}>
              <div className="h-full bg-card rounded-2xl p-6 md:p-7 border border-border/60 dark:border-white/8 hover:border-primary/20 hover:shadow-lg transition-all duration-400 group">
                <div className="w-10 h-10 rounded-xl bg-amber-500/10 flex items-center justify-center text-amber-600 dark:text-amber-400 mb-4 group-hover:scale-110 transition-transform duration-300">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" /></svg>
                </div>
                <h3 className="font-bold text-foreground mb-2">{t('landing.whyUs.gamified')}</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">{t('landing.whyUs.gamifiedDesc')}</p>
              </div>
            </RevealSlide>

            <RevealSlide direction="right" delay={0.2}>
              <div className="h-full bg-card rounded-2xl p-6 md:p-7 border border-border/60 dark:border-white/8 hover:border-primary/20 hover:shadow-lg transition-all duration-400 group">
                <div className="w-10 h-10 rounded-xl bg-blue-500/10 flex items-center justify-center text-blue-600 dark:text-blue-400 mb-4 group-hover:scale-110 transition-transform duration-300">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" /></svg>
                </div>
                <h3 className="font-bold text-foreground mb-2">{t('landing.whyUs.activeRecall')}</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">{t('landing.whyUs.activeRecallDesc')}</p>
              </div>
            </RevealSlide>

            <Reveal delay={0.15}>
              <div className="h-full bg-card rounded-2xl p-6 md:p-7 border border-border/60 dark:border-white/8 hover:border-primary/20 hover:shadow-lg transition-all duration-400 group">
                <div className="w-10 h-10 rounded-xl bg-emerald-500/10 flex items-center justify-center text-emerald-600 dark:text-emerald-400 mb-4 group-hover:scale-110 transition-transform duration-300">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" /></svg>
                </div>
                <h3 className="font-bold text-foreground mb-2">{t('landing.whyUs.expertCourses')}</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">{t('landing.whyUs.expertCoursesDesc')}</p>
              </div>
            </Reveal>

            <Reveal delay={0.2}>
              <div className="h-full bg-card rounded-2xl p-6 md:p-7 border border-border/60 dark:border-white/8 hover:border-primary/20 hover:shadow-lg transition-all duration-400 group">
                <div className="w-10 h-10 rounded-xl bg-violet-500/10 flex items-center justify-center text-violet-600 dark:text-violet-400 mb-4 group-hover:scale-110 transition-transform duration-300">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
                </div>
                <h3 className="font-bold text-foreground mb-2">{t('landing.whyUs.realWorld')}</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">{t('landing.whyUs.realWorldDesc')}</p>
              </div>
            </Reveal>

            <Reveal delay={0.25}>
              <div className="h-full bg-card rounded-2xl p-6 md:p-7 border border-border/60 dark:border-white/8 hover:border-primary/20 hover:shadow-lg transition-all duration-400 group">
                <div className="w-10 h-10 rounded-xl bg-rose-500/10 flex items-center justify-center text-rose-600 dark:text-rose-400 mb-4 group-hover:scale-110 transition-transform duration-300">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                </div>
                <h3 className="font-bold text-foreground mb-2">{t('landing.whyUs.freeCourses')}</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">{t('landing.whyUs.freeCoursesDesc')}</p>
              </div>
            </Reveal>
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════
          BUNDLES SECTION
      ══════════════════════════════════════════════════════════ */}
      <BundlesSection />

      {/* ══════════════════════════════════════════════════════════
          CATEGORIES — Enhanced with animations
      ══════════════════════════════════════════════════════════ */}
      {categories.length > 0 && (
        <section className="py-32 md:py-40 bg-gradient-to-b from-background via-muted/20 to-background relative overflow-hidden">
          {/* Animated background elements */}
          <motion.div
            className="absolute top-0 end-0 w-[600px] h-[600px] bg-gradient-to-br from-teal-500/[0.04] to-cyan-500/[0.02] rounded-full blur-[120px]"
            animate={{
              scale: [1, 1.2, 1],
              opacity: [0.3, 0.5, 0.3],
            }}
            transition={{
              duration: 8,
              repeat: Infinity,
              ease: 'easeInOut',
            }}
          />
          <motion.div
            className="absolute bottom-0 start-0 w-[500px] h-[500px] bg-gradient-to-tr from-blue-500/[0.03] to-teal-500/[0.02] rounded-full blur-[100px]"
            animate={{
              scale: [1, 1.1, 1],
              opacity: [0.2, 0.4, 0.2],
            }}
            transition={{
              duration: 10,
              repeat: Infinity,
              ease: 'easeInOut',
              delay: 1,
            }}
          />

          <div className="container mx-auto px-6 md:px-8 relative z-10">
            <Reveal className="text-center mb-16">
              <motion.span
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.6 }}
                className="inline-flex items-center gap-2 text-xs font-semibold text-primary uppercase tracking-[0.2em] mb-4"
              >
                <span className="w-8 h-px bg-primary/40" />
                {t('landing.topics.label')}
                <span className="w-8 h-px bg-primary/40" />
              </motion.span>
              <div className="flex items-center justify-center gap-3 mb-4">
                <motion.div
                  animate={{
                    rotate: [0, 10, -10, 0],
                    scale: [1, 1.1, 1],
                  }}
                  transition={{
                    duration: 3,
                    repeat: Infinity,
                    ease: 'easeInOut',
                  }}
                >
                  <svg className="w-10 h-10 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zm10 0a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zm10 0a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
                  </svg>
                </motion.div>
                <h2 className="text-3xl md:text-[2.75rem] font-bold text-foreground leading-tight">{t('landing.topics.title')}</h2>
              </div>
              <p className="text-muted-foreground text-lg">{t('landing.topics.subtitle')}</p>
            </Reveal>

            {/* Domain-grouped categories */}
            <div className="space-y-12 max-w-6xl mx-auto">
              {categories.filter((cat: any) => !cat.parent).map((domain: any, domainIndex: number) => {
                const subcategories = domain.subcategories?.length ? domain.subcategories : [domain];
                const domainSlug = domain.slug || domain.name?.toLowerCase().replace(/\s+/g, '-').replace(/_/g, '-') || '';

                return (
                  <motion.div
                    key={domain.id}
                    initial={{ opacity: 0, y: 40 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true }}
                    transition={{ duration: 0.6, delay: domainIndex * 0.1 }}
                    className="space-y-6"
                  >
                    {/* Domain Header */}
                    <div className="flex items-center gap-4 pb-4 border-b border-border/40">
                      <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center">
                        <CategoryIcon type={domainSlug} size={24} />
                      </div>
                      <div>
                        <h3 className="text-2xl font-bold text-foreground">{domain.name}</h3>
                        {domain.description && (
                          <p className="text-sm text-muted-foreground mt-1">{domain.description}</p>
                        )}
                      </div>
                    </div>

                    {/* Subcategories Grid */}
                    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4 md:gap-5">
                      {subcategories.map((cat: any, i: number) => {
                // Use category slug or name to determine icon and colors
                const categorySlug = cat.slug || cat.name?.toLowerCase().replace(/\s+/g, '-').replace(/_/g, '-') || '';
                const colors = getCategoryColors(categorySlug);

                return (
                  <motion.div
                    key={cat.id}
                    initial={{ opacity: 0, y: 30, scale: 0.9 }}
                    whileInView={{ opacity: 1, y: 0, scale: 1 }}
                    viewport={{ once: true, margin: '-50px' }}
                    transition={{
                      duration: 0.5,
                      delay: i * 0.05,
                      ease: [0.22, 1, 0.36, 1],
                    }}
                  >
                    <Link
                      to={`/courses?category=${cat.id}`}
                      className="group block"
                    >
                      <motion.div
                        className="flex flex-col items-center gap-4 p-6 rounded-2xl border-2 border-border/60 dark:border-white/8 bg-card hover:bg-card/80 transition-all duration-500 text-center cursor-pointer relative overflow-hidden shadow-sm hover:shadow-xl hover:shadow-primary/10 hover:border-primary/30"
                        whileHover={{
                          y: -12,
                          scale: 1.05,
                          transition: { duration: 0.3 },
                        }}
                        whileTap={{ scale: 0.95 }}
                      >
                        {/* Hover glow effect */}
                        <motion.div
                          className="absolute inset-0 bg-gradient-to-br from-teal-400/10 to-cyan-400/5 opacity-0 group-hover:opacity-100 transition-opacity duration-500"
                        />

                        {/* Animated icon container */}
                        <motion.div
                          className="relative z-10"
                          whileHover={{ rotate: [0, -10, 10, 0], scale: 1.1 }}
                          transition={{ duration: 0.5 }}
                        >
                          <CategoryIcon type={categorySlug} size={28} />
                        </motion.div>

                        {/* Category name */}
                        <span className="text-sm font-bold leading-tight relative z-10 text-foreground group-hover:text-primary transition-colors duration-300">
                          {cat.name}
                        </span>

                        {/* Arrow indicator on hover */}
                        <motion.div
                          className="absolute bottom-2 end-2 text-primary opacity-0 group-hover:opacity-100"
                          initial={{ x: -10 }}
                          whileHover={{ x: 0 }}
                          transition={{ duration: 0.3 }}
                        >
                          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                          </svg>
                        </motion.div>
                      </motion.div>
                    </Link>
                  </motion.div>
                );
              })}
                    </div>
                  </motion.div>
                );
              })}
            </div>

            {/* View All Categories CTA */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.6, delay: 0.3 }}
              className="text-center mt-12"
            >
              <Link to="/courses">
                <Button
                  size="lg"
                  variant="outline"
                  className="border-primary/30 text-primary hover:bg-primary hover:text-primary-foreground hover:border-primary rounded-xl group"
                >
                  {t('landing.topics.viewAll', 'View All Categories')}
                  <motion.svg
                    className="w-4 h-4 ms-2 rtl:rotate-180"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                    animate={{ x: [0, 5, 0] }}
                    transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" />
                  </motion.svg>
                </Button>
              </Link>
            </motion.div>
          </div>
        </section>
      )}

      {/* ══════════════════════════════════════════════════════════
          FEATURED COURSES - Disabled as per user request
      ══════════════════════════════════════════════════════════ */}
      {false && courses.length > 0 && (
        <section className="py-28 md:py-36 bg-muted/20 relative">
          <div className="container mx-auto px-6 md:px-8">
            <div className="flex flex-col md:flex-row md:items-end justify-between mb-12 md:mb-16 gap-4">
              <Reveal>
                <span className="inline-flex items-center gap-2 text-xs font-semibold text-primary uppercase tracking-[0.2em] mb-4">
                  <span className="w-8 h-px bg-primary/40" />
                  {t('landing.featured.badge')}
                </span>
                <h2 className="text-3xl md:text-[2.5rem] font-bold text-foreground leading-tight">{t('landing.featured.title')}</h2>
                <p className="text-muted-foreground mt-2">{t('landing.featured.subtitle')}</p>
              </Reveal>
              <Link to="/courses" className="hidden md:block">
                <Button variant="outline" className="border-border text-foreground hover:bg-accent hover:text-accent-foreground rounded-xl group">
                  {t('landing.featured.viewAll')}
                  <svg className="w-4 h-4 ms-2 transition-transform duration-300 group-hover:translate-x-1 rtl:group-hover:-translate-x-1 rtl:rotate-180" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" /></svg>
                </Button>
              </Link>
            </div>
            <div className="flex md:grid md:grid-cols-2 lg:grid-cols-3 gap-6 overflow-x-auto md:overflow-visible pb-4 md:pb-0 snap-x snap-mandatory scrollbar-hide">
              {courses.slice(0, 6).map((c, i) => <CourseCard key={c.id} course={c} index={i} />)}
            </div>
            <div className="text-center mt-10 md:hidden">
              <Link to="/courses">
                <Button variant="outline" size="lg" className="border-border text-foreground rounded-xl">
                  {t('landing.featured.viewAllCourses')}
                  <svg className="w-4 h-4 ms-2 rtl:rotate-180" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" /></svg>
                </Button>
              </Link>
            </div>
          </div>
        </section>
      )}

      {/* ══════════════════════════════════════════════════════════
          CARD TYPES — Immersive dark section
      ══════════════════════════════════════════════════════════ */}
      <section className="py-28 md:py-36 bg-gradient-to-b from-[#041414] via-[#071e1e] to-[#0a2a2a] text-white overflow-hidden relative">
        {/* Ambient effects */}
        <div className="absolute inset-0">
          <div className="absolute top-1/4 start-1/4 w-[500px] h-[500px] bg-teal-500/[0.04] rounded-full blur-[120px]" />
          <div className="absolute bottom-1/4 end-1/4 w-[400px] h-[400px] bg-blue-500/[0.03] rounded-full blur-[100px]" />
        </div>
        <div className="absolute inset-0 opacity-[0.02]"
          style={{ backgroundImage: 'radial-gradient(circle, #fff 0.5px, transparent 0.5px)', backgroundSize: '48px 48px' }} />

        <div className="container mx-auto px-6 md:px-8 relative z-10">
          <Reveal className="text-center mb-14 md:mb-18">
            <span className="inline-flex items-center gap-2 text-xs font-semibold text-teal-300/80 uppercase tracking-[0.2em] mb-4">
              <span className="w-8 h-px bg-teal-400/30" />
              {t('landing.method.label')}
              <span className="w-8 h-px bg-teal-400/30" />
            </span>
            <h2 className="text-3xl md:text-[2.5rem] font-bold mb-4 leading-tight">{t('landing.method.title')}</h2>
            <p className="text-teal-200/50 max-w-lg mx-auto">{t('landing.method.subtitle')}</p>
          </Reveal>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-4 max-w-5xl mx-auto">
            {[
              { type: t('landing.method.knowledge'), color: 'from-teal-600/80 to-teal-800/80', pts: '10 pts', desc: t('landing.method.knowledgeDesc'), icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" /></svg> },
              { type: t('landing.method.quiz'), color: 'from-blue-600/80 to-blue-800/80', pts: '15 pts', desc: t('landing.method.quizDesc'), icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg> },
              { type: t('landing.method.action'), color: 'from-emerald-600/80 to-emerald-800/80', pts: '20 pts', desc: t('landing.method.actionDesc'), icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg> },
              { type: t('landing.method.discussion'), color: 'from-violet-600/80 to-violet-800/80', pts: '15 pts', desc: t('landing.method.discussionDesc'), icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" /></svg> },
              { type: t('landing.method.power'), color: 'from-amber-500/80 to-amber-700/80', pts: t('landing.method.bonus'), desc: t('landing.method.powerDesc'), icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" /></svg> },
            ].map((card, i) => (
              <RevealScale key={i} delay={i * 0.08}>
                <div className={`bg-gradient-to-b ${card.color} rounded-2xl p-6 text-center border border-white/[0.08] hover:border-white/20 hover:scale-[1.03] hover:shadow-2xl hover:shadow-white/5 transition-all duration-500 group backdrop-blur-sm`}>
                  <div className="w-12 h-12 mx-auto rounded-xl bg-white/[0.08] border border-white/[0.06] flex items-center justify-center text-white/80 mb-4 group-hover:bg-white/[0.12] group-hover:text-white transition-all duration-300">
                    {card.icon}
                  </div>
                  <div className="font-bold text-sm mb-1">{card.type}</div>
                  <div className="text-[11px] text-white/40 mb-4">{card.desc}</div>
                  <div className="bg-white/[0.06] border border-white/[0.06] rounded-full py-1.5 px-3 text-[11px] font-bold text-white/60 inline-block">{card.pts}</div>
                </div>
              </RevealScale>
            ))}
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════
          TESTIMONIALS — Social Proof
      ══════════════════════════════════════════════════════════ */}
      <section className="py-28 md:py-36 bg-background relative">
        <FloatingOrbs />
        <div className="container mx-auto px-6 md:px-8 relative z-10">
          <Reveal className="text-center mb-14 md:mb-18">
            <span className="inline-flex items-center gap-2 text-xs font-semibold text-primary uppercase tracking-[0.2em] mb-4">
              <span className="w-8 h-px bg-primary/40" />
              {t('landing.testimonials.label')}
              <span className="w-8 h-px bg-primary/40" />
            </span>
            <h2 className="text-3xl md:text-[2.5rem] font-bold text-foreground mb-4 leading-tight">{t('landing.testimonials.title')}</h2>
            <p className="text-muted-foreground max-w-md mx-auto">{t('landing.testimonials.subtitle')}</p>
          </Reveal>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5 max-w-5xl mx-auto">
            <TestimonialCard
              name={t('landing.testimonials.t1Name')}
              role={t('landing.testimonials.t1Role')}
              quote={t('landing.testimonials.t1Quote')}
              delay={0}
            />
            <TestimonialCard
              name={t('landing.testimonials.t2Name')}
              role={t('landing.testimonials.t2Role')}
              quote={t('landing.testimonials.t2Quote')}
              delay={0.1}
            />
            <TestimonialCard
              name={t('landing.testimonials.t3Name')}
              role={t('landing.testimonials.t3Role')}
              quote={t('landing.testimonials.t3Quote')}
              delay={0.2}
            />
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════
          FINAL CTA — High impact conversion
      ══════════════════════════════════════════════════════════ */}
      <section className="py-20 md:py-28 bg-background">
        <div className="container mx-auto px-6 md:px-8">
          <Reveal>
            <div className="relative max-w-4xl mx-auto rounded-3xl overflow-hidden">
              {/* Background */}
              <div className="absolute inset-0 bg-gradient-to-br from-[#071e1e] via-[#0a2929] to-[#0d3333]" />
              <div className="absolute inset-0">
                <div className="absolute top-0 end-0 w-[400px] h-[400px] bg-teal-400/10 rounded-full blur-[100px] -translate-y-1/3 translate-x-1/4 rtl:-translate-x-1/4" />
                <div className="absolute bottom-0 start-0 w-[300px] h-[300px] bg-emerald-400/8 rounded-full blur-[80px] translate-y-1/3 -translate-x-1/4 rtl:translate-x-1/4" />
              </div>
              <div className="absolute inset-0 opacity-[0.03]"
                style={{ backgroundImage: 'radial-gradient(circle, #fff 0.5px, transparent 0.5px)', backgroundSize: '32px 32px' }} />

              {/* Content */}
              <div className="relative px-8 py-14 md:px-16 md:py-20 text-center text-white">
                <motion.div
                  initial={{ opacity: 0, scale: 0.9 }}
                  whileInView={{ opacity: 1, scale: 1 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.6 }}
                  className="w-14 h-14 mx-auto mb-7 rounded-2xl bg-white/10 border border-white/10 flex items-center justify-center"
                >
                  <svg className="w-7 h-7 text-teal-300" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
                </motion.div>

                <h2 className="text-3xl md:text-4xl font-bold mb-4 leading-tight">
                  {t('landing.cta.title')}
                </h2>
                <p className="text-teal-100/60 mb-10 max-w-md mx-auto leading-relaxed">
                  {t('landing.cta.subtitle')}
                </p>

                <div className="flex flex-wrap gap-4 justify-center mb-8">
                  <Button size="lg" onClick={handleStartLearning} className="bg-white text-[#0a2929] hover:bg-teal-50 font-semibold px-10 shadow-xl shadow-black/20 text-[15px] h-13 rounded-xl group">
                    {t('landing.cta.button')}
                    <svg className="w-4 h-4 ms-2 transition-transform duration-300 group-hover:translate-x-1 rtl:group-hover:-translate-x-1 rtl:rotate-180" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" /></svg>
                  </Button>
                  <Link to="/courses">
                    <Button size="lg" variant="outline" className="border-white/15 text-white bg-white/[0.04] hover:bg-white/[0.08] hover:text-white hover:border-white/25 px-10 text-[15px] backdrop-blur-sm h-13 rounded-xl">
                      {t('landing.cta.browse')}
                    </Button>
                  </Link>
                </div>

                <div className="flex items-center justify-center gap-6 text-sm text-teal-200/50 flex-wrap">
                  <span className="flex items-center gap-2">
                    <svg className="w-4 h-4 text-emerald-400/70" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" /></svg>
                    {t('landing.cta.noCard')}
                  </span>
                  <span className="flex items-center gap-2">
                    <svg className="w-4 h-4 text-emerald-400/70" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" /></svg>
                    {t('landing.cta.freeCourses')}
                  </span>
                  <span className="flex items-center gap-2">
                    <svg className="w-4 h-4 text-emerald-400/70" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" /></svg>
                    {t('landing.cta.instant')}
                  </span>
                </div>
              </div>
            </div>
          </Reveal>
        </div>
      </section>

      {/* Explore Courses Modal */}
      <ExploreCoursesModal 
        open={showExploreModal} 
        onClose={setShowExploreModal} 
 />

    </div>
  );
}
