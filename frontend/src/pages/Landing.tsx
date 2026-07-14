import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { coursesApi, categoriesApi, CourseListItem } from '@/api';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { staggerContainer, staggerItem } from '@/lib/animations';
import { useState, useEffect, useRef } from 'react';

/* ─── Course Card ─────────────────────────────────────────── */
function CourseCard({ course }: { course: CourseListItem }) {
  const thumbnailGradients = ['from-teal-600 to-teal-800','from-indigo-600 to-indigo-800','from-emerald-600 to-emerald-800','from-violet-600 to-violet-800','from-amber-500 to-orange-600'];
  const patternList = ['thumbnail-pattern-dots','thumbnail-pattern-waves','thumbnail-pattern-geo'];
  const hash = course.title.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
  const gradient = thumbnailGradients[hash % thumbnailGradients.length];
  const pattern = patternList[Math.floor(hash / 3) % patternList.length];

  return (
    <motion.div
      variants={staggerItem}
      initial="initial"
      whileInView="animate"
      viewport={{ once: true, margin: "-50px" }}
    >
      <Link to={`/courses/${course.slug}`} className="group block flex-shrink-0 w-72 md:w-auto snap-start">
        <motion.div
          className="bg-card rounded-2xl border-2 border-border/60 dark:border-white/10 overflow-hidden shadow-sm h-full"
          whileHover={{ y: -6, boxShadow: '0 25px 50px rgba(0,0,0,0.15)' }}
          transition={{ duration: 0.3 }}
        >
        <div className="aspect-[16/10] relative overflow-hidden">
          {course.thumbnail ? (
            <img src={course.thumbnail} alt={course.title} className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105" loading="lazy" />
          ) : (
            <div className={`w-full h-full bg-gradient-to-br ${gradient} ${pattern} flex items-center justify-center transition-transform duration-500 group-hover:scale-105`}>
              <span className="text-white/20 text-7xl font-bold select-none">{course.title.charAt(0)}</span>
            </div>
          )}
          <div className="absolute inset-0 bg-gradient-to-t from-black/40 via-transparent to-transparent" />
          {course.is_featured && (
            <span className="absolute top-3 left-3 bg-amber-400/90 text-amber-900 text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-md backdrop-blur-sm">
              ⭐ Featured
            </span>
          )}
          <span className={`absolute bottom-3 left-3 text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-md ${course.difficulty === 'beginner' ? 'badge-beginner' : course.difficulty === 'intermediate' ? 'badge-intermediate' : 'badge-advanced'}`}>
            {course.difficulty}
          </span>
        </div>
        <div className="p-5">
          <p className="text-[10px] font-bold text-primary uppercase tracking-widest mb-2">{course.category_name}</p>
          <h3 className="text-base font-semibold text-card-foreground line-clamp-2 mb-2 group-hover:text-primary transition-colors leading-tight">
            {course.title}
          </h3>
          <p className="text-sm font-medium text-muted-foreground mb-3">{course.instructor_name}</p>
          <div className="flex items-center justify-between text-xs font-medium text-muted-foreground pt-3 border-t border-border/50">
            <span>🕒 {course.duration_hours}h · {course.total_cards} cards</span>
            <span className={`font-bold text-base ${course.pricing_type === 'free' ? 'text-success' : 'text-primary'}`}>
              {course.pricing_type === 'free' ? 'FREE' : `$${course.price}`}
            </span>
          </div>
        </div>
        </motion.div>
      </Link>
    </motion.div>
  );
}

/* ─── Animated Counter ────────────────────────────────────── */
function useCountUp(target: number, duration = 2000) {
  const [count, setCount] = useState(0);
  const [started, setStarted] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting && !started) setStarted(true); },
      { threshold: 0.5 }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, [started]);

  useEffect(() => {
    if (!started) return;
    const start = performance.now();
    const tick = (now: number) => {
      const progress = Math.min((now - start) / duration, 1);
      setCount(Math.floor(progress * target));
      if (progress < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }, [started, target, duration]);

  return { count, ref };
}

/* ─── Stat Item ───────────────────────────────────────────── */
function Stat({ value, label, suffix = '' }: { value: number; label: string; suffix?: string }) {
  const { count, ref } = useCountUp(value);
  return (
    <motion.div
      ref={ref}
      className="text-center"
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      transition={{ duration: 0.5 }}
    >
      <div className="text-4xl md:text-5xl font-bold text-white">{count}{suffix}</div>
      <div className="text-teal-300 text-sm mt-1.5 font-medium">{label}</div>
    </motion.div>
  );
}

/* ─── Step Card ───────────────────────────────────────────── */
function Step({ num, icon, title, desc }: { num: string; icon: string; title: string; desc: string }) {
  return (
    <div className="relative flex flex-col items-center text-center p-8 bg-card rounded-2xl shadow-sm border border-border hover:shadow-lg transition-shadow">
      <div className="absolute -top-4 left-1/2 -translate-x-1/2 w-8 h-8 bg-primary text-primary-foreground text-xs font-bold rounded-full flex items-center justify-center shadow-lg">
        {num}
      </div>
      <div className="text-5xl mb-4 mt-2">{icon}</div>
      <h3 className="font-semibold text-card-foreground text-lg mb-2">{title}</h3>
      <p className="text-muted-foreground text-sm leading-relaxed">{desc}</p>
    </div>
  );
}

/* ─── Feature Card ────────────────────────────────────────── */
function Feature({ icon, title, desc, color }: { icon: string; title: string; desc: string; color: string }) {
  return (
    <div className="group flex gap-4 p-6 bg-card rounded-2xl border border-border hover:border-primary/30 hover:shadow-lg transition-all duration-300">
      <div className={`w-12 h-12 rounded-xl flex items-center justify-center text-2xl flex-shrink-0 ${color}`}>
        {icon}
      </div>
      <div>
        <h3 className="font-semibold text-card-foreground mb-1 group-hover:text-primary transition">{title}</h3>
        <p className="text-sm text-muted-foreground leading-relaxed">{desc}</p>
      </div>
    </div>
  );
}

/* ─── Floating Card Visual ────────────────────────────────── */
function HeroCardStack() {
  const cards = [
    { label: 'Knowledge', color: 'from-teal-600 to-teal-800', rotate: -6, z: 'z-10', y: 4 },
    { label: 'Quiz', color: 'from-indigo-600 to-indigo-800', rotate: 2, z: 'z-20', y: 0 },
    { label: 'Action', color: 'from-emerald-600 to-emerald-800', rotate: 6, z: 'z-30', y: -4 },
  ];
  return (
    <div className="relative w-56 h-80 mx-auto mt-8 lg:mt-0">
      {cards.map((c, i) => (
        <motion.div
          key={i}
          className={`absolute inset-0 bg-gradient-to-br ${c.color} rounded-2xl shadow-2xl ${c.z} flex flex-col items-center justify-center gap-3 border border-white/10`}
          initial={{ opacity: 0, y: 40, rotate: 0 }}
          animate={{ opacity: 1, y: c.y * 4, rotate: c.rotate }}
          transition={{ duration: 0.8, delay: 0.3 + i * 0.15, ease: 'easeOut' }}
          whileHover={{ y: c.y * 4 - 8, scale: 1.02, transition: { duration: 0.3 } }}
          style={{ transformOrigin: 'bottom center' }}
        >
          <div className="w-12 h-12 rounded-full bg-white/20 flex items-center justify-center text-2xl">
            {i === 0 ? '📖' : i === 1 ? '❓' : '⚡'}
          </div>
          <span className="text-white font-semibold text-sm tracking-wide">{c.label}</span>
          <div className="flex gap-1 mt-1">
            {[...Array(3)].map((_, j) => (
              <div key={j} className="w-8 h-1.5 bg-white/30 rounded-full" />
            ))}
          </div>
          <div className="w-20 h-1 bg-white/20 rounded-full" />
          <div className="w-16 h-1 bg-white/20 rounded-full" />
          <div className="mt-2 px-4 py-1.5 bg-white/20 rounded-full text-xs text-white font-medium">
            +{(i + 1) * 10} pts
          </div>
          </motion.div>
        ))}
    </div>
  );
}

/* ─── Main Landing Page ───────────────────────────────────── */
export default function Landing() {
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

  return (
    <div className="overflow-x-hidden">

      {/* ── Hero ─────────────────────────────────────────────────── */}
      <section className="relative bg-gradient-to-br from-[#0a2929] via-[#0d3333] to-[#0f3d3d] text-white overflow-hidden min-h-[90vh] flex items-center">
        {/* Background blobs */}
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute top-0 right-0 w-[600px] h-[600px] bg-teal-500/10 rounded-full blur-3xl -translate-y-1/2 translate-x-1/4" />
          <div className="absolute bottom-0 left-0 w-[400px] h-[400px] bg-teal-300/10 rounded-full blur-3xl translate-y-1/2 -translate-x-1/4" />
          {/* Grid pattern */}
          <div className="absolute inset-0 opacity-5"
            style={{ backgroundImage: 'radial-gradient(circle, #fff 1px, transparent 1px)', backgroundSize: '40px 40px' }} />
        </div>

        <div className="container mx-auto px-4 py-24 relative">
          <div className="flex flex-col lg:flex-row items-center gap-12 lg:gap-20">

            {/* Text */}
            <div className="flex-1 max-w-2xl">
              <div className="inline-flex items-center gap-2 bg-white/10 backdrop-blur border border-white/20 rounded-full px-4 py-1.5 text-sm text-teal-200 mb-6">
                <span className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse" />
                Card-Based Learning Platform
              </div>
              <h1 className="text-4xl md:text-5xl lg:text-6xl font-bold leading-[1.1] mb-6 tracking-tight">
                Master Skills Through
                <br />
                <span className="text-transparent bg-clip-text bg-gradient-to-r from-teal-300 to-emerald-300">
                  Interactive Cards
                </span>
              </h1>
              <p className="text-lg text-teal-100/80 mb-8 leading-relaxed max-w-xl">
                Flip cards, earn points, and build real-world skills. E-USAM turns learning into an engaging game — with 55+ courses across 9 categories.
              </p>
              <div className="flex flex-wrap gap-4 mb-10">
                <Link to="/courses">
                  <Button size="lg" className="bg-white text-teal-900 hover:bg-teal-50 font-semibold px-8 shadow-lg shadow-black/20 text-base">
                    Explore Courses
                  </Button>
                </Link>
                <Link to="/register">
                  <Button size="lg" variant="outline" className="border-white/40 text-white bg-white/10 hover:bg-white/20 hover:text-white hover:border-white/60 px-8 text-base backdrop-blur">
                    Start Free →
                  </Button>
                </Link>
              </div>
              {/* Trust badges */}
              <div className="flex flex-wrap items-center gap-6 text-sm text-teal-300">
                <span className="flex items-center gap-1.5"><span className="text-emerald-400">✓</span> No credit card needed</span>
                <span className="flex items-center gap-1.5"><span className="text-emerald-400">✓</span> 16 free courses</span>
                <span className="flex items-center gap-1.5"><span className="text-emerald-400">✓</span> Learn at your pace</span>
              </div>
            </div>

            {/* Card stack visual */}
            <div className="flex-shrink-0 w-full max-w-xs lg:max-w-sm">
              <HeroCardStack />
            </div>
          </div>
        </div>
      </section>

      {/* ── Stats Strip ──────────────────────────────────────────── */}
      <section className="bg-gradient-to-r from-teal-800 to-teal-700 py-10">
        <div className="container mx-auto px-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
            <Stat value={55} label="Courses" suffix="+" />
            <Stat value={620} label="Learning Cards" suffix="+" />
            <Stat value={9} label="Categories" />
            <Stat value={16} label="Free Courses" />
          </div>
        </div>
      </section>

      {/* ── How It Works ─────────────────────────────────────────── */}
      <section className="py-24 bg-muted/30">
        <div className="container mx-auto px-4">
          <div className="text-center mb-16">
            <Badge variant="outline" className="text-primary border-primary/30 bg-primary/10 mb-4">How it works</Badge>
            <h2 className="text-3xl md:text-4xl font-bold text-foreground mb-4">Learning Made Simple</h2>
            <p className="text-muted-foreground max-w-xl mx-auto">Three steps to turn curiosity into capability</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-10 max-w-4xl mx-auto relative">
            {/* Connector line */}
            <div className="hidden md:block absolute top-1/2 left-[16.66%] right-[16.66%] h-px bg-gradient-to-r from-primary/30 via-primary/50 to-primary/30 -translate-y-1/2 z-0" />
            <Step num="1" icon="🔍" title="Browse Courses" desc="Discover 55+ expert-crafted courses across 9 categories — from tech to business to soft skills." />
            <Step num="2" icon="🃏" title="Flip & Learn" desc="Knowledge, Quiz, Action, Discussion, and Power cards. Each flip deepens understanding." />
            <Step num="3" icon="🏆" title="Earn & Grow" desc="Collect points, track progress, and build a portfolio of real-world skills." />
          </div>
        </div>
      </section>

      {/* ── Features ─────────────────────────────────────────────── */}
      <section className="py-24 bg-background">
        <div className="container mx-auto px-4">
          <div className="flex flex-col lg:flex-row gap-16 items-center">
            <div className="flex-1 max-w-lg">
              <Badge variant="outline" className="text-primary border-primary/30 bg-primary/10 mb-4">Why E-USAM?</Badge>
              <h2 className="text-3xl md:text-4xl font-bold text-foreground mb-4 leading-tight">
                A Better Way to Learn
              </h2>
              <p className="text-muted-foreground leading-relaxed mb-6">
                Traditional courses are passive. E-USAM is active. Every card demands interaction — read, quiz yourself, take action, join discussion. Knowledge that sticks.
              </p>
              <Link to="/courses">
                <Button className="bg-primary hover:bg-primary/90 text-primary-foreground px-6">
                  Browse All Courses →
                </Button>
              </Link>
            </div>
            <div className="flex-1 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Feature icon="🃏" title="5 Card Types" desc="Knowledge, Quiz, Action, Discussion, and Power cards — each with a different learning purpose." color="bg-teal-100 dark:bg-teal-900/30" />
              <Feature icon="🎮" title="Gamified Progress" desc="Points, milestones, and progress tracking that turn every card flip into a win." color="bg-amber-100 dark:bg-amber-900/30" />
              <Feature icon="🧠" title="Active Recall" desc="Quiz and action cards don't let you passively scroll. They force you to retrieve and apply." color="bg-blue-100 dark:bg-blue-900/30" />
              <Feature icon="🚀" title="55+ Expert Courses" desc="Curated courses across tech, business, marketing, design, data science, and more." color="bg-emerald-100 dark:bg-emerald-900/30" />
              <Feature icon="💡" title="Practical Challenges" desc="Action cards give you real tasks. You leave each course with deliverables, not just notes." color="bg-violet-100 dark:bg-violet-900/30" />
              <Feature icon="🆓" title="Free to Start" desc="16 courses are completely free. No credit card, no trial period. Just learn." color="bg-rose-100 dark:bg-rose-900/30" />
            </div>
          </div>
        </div>
      </section>

      {/* ── Categories ───────────────────────────────────────────── */}
      {categories.length > 0 && (
        <section className="py-20 bg-muted/30">
          <div className="container mx-auto px-4">
            <div className="text-center mb-12">
              <Badge variant="outline" className="text-primary border-primary/30 bg-primary/10 mb-4">Categories</Badge>
              <h2 className="text-3xl md:text-4xl font-bold text-foreground mb-4">Find Your Path</h2>
              <p className="text-muted-foreground">9 categories. Something for everyone.</p>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3 max-w-4xl mx-auto">
              {categories.flatMap(cat => cat.subcategories?.length ? cat.subcategories : [cat]).map((cat: any, i) => {
                const icons = ['💼','💻','📊','🎨','📣','🧠','👥','🌐','🎓'];
                const colors = [
                  'bg-teal-100 dark:bg-teal-900/30 text-teal-800 dark:text-teal-300 border-teal-200 dark:border-teal-800 hover:bg-teal-200 dark:hover:bg-teal-900/50',
                  'bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-300 border-blue-200 dark:border-blue-800 hover:bg-blue-200 dark:hover:bg-blue-900/50',
                  'bg-violet-100 dark:bg-violet-900/30 text-violet-800 dark:text-violet-300 border-violet-200 dark:border-violet-800 hover:bg-violet-200 dark:hover:bg-violet-900/50',
                  'bg-amber-100 dark:bg-amber-900/30 text-amber-800 dark:text-amber-300 border-amber-200 dark:border-amber-800 hover:bg-amber-200 dark:hover:bg-amber-900/50',
                  'bg-rose-100 dark:bg-rose-900/30 text-rose-800 dark:text-rose-300 border-rose-200 dark:border-rose-800 hover:bg-rose-200 dark:hover:bg-rose-900/50',
                  'bg-emerald-100 dark:bg-emerald-900/30 text-emerald-800 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800 hover:bg-emerald-200 dark:hover:bg-emerald-900/50',
                  'bg-orange-100 dark:bg-orange-900/30 text-orange-800 dark:text-orange-300 border-orange-200 dark:border-orange-800 hover:bg-orange-200 dark:hover:bg-orange-900/50',
                  'bg-cyan-100 dark:bg-cyan-900/30 text-cyan-800 dark:text-cyan-300 border-cyan-200 dark:border-cyan-800 hover:bg-cyan-200 dark:hover:bg-cyan-900/50',
                  'bg-indigo-100 dark:bg-indigo-900/30 text-indigo-800 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800 hover:bg-indigo-200 dark:hover:bg-indigo-900/50',
                ];
                return (
                  <Link
                    key={cat.id}
                    to={`/courses?category=${cat.id}`}
                    className={`flex flex-col items-center gap-2 p-4 rounded-2xl border transition-all duration-200 text-center cursor-pointer hover:-translate-y-0.5 hover:shadow-md ${colors[i % colors.length]}`}
                  >
                    <span className="text-2xl">{icons[i % icons.length]}</span>
                    <span className="text-xs font-semibold leading-tight">{cat.name}</span>
                  </Link>
                );
              })}
            </div>
          </div>
        </section>
      )}

      {/* ── Featured Courses ─────────────────────────────────────── */}
      {courses.length > 0 && (
        <section className="py-24 bg-background">
          <div className="container mx-auto px-4">
            <div className="flex items-end justify-between mb-12">
              <div>
                <Badge variant="outline" className="text-primary border-primary/30 bg-primary/10 mb-4">Featured</Badge>
                <h2 className="text-3xl md:text-4xl font-bold text-foreground">Top Courses to Start</h2>
                <p className="text-muted-foreground mt-2">Handpicked for high impact and learner success</p>
              </div>
              <Link to="/courses" className="hidden md:block">
                <Button variant="outline" className="border-primary/30 text-primary hover:bg-primary/10">
                  View All 55+ →
                </Button>
              </Link>
            </div>
            <div className="flex md:grid md:grid-cols-2 lg:grid-cols-3 gap-6 overflow-x-auto md:overflow-visible pb-4 md:pb-0 snap-x snap-mandatory scrollbar-hide">
              {courses.slice(0, 6).map(c => <CourseCard key={c.id} course={c} />)}
            </div>
            <div className="text-center mt-10 md:hidden">
              <Link to="/courses">
                <Button variant="outline" size="lg" className="border-primary/30 text-primary hover:bg-primary/10">
                  View All Courses →
                </Button>
              </Link>
            </div>
          </div>
        </section>
      )}

      {/* ── Card Types Showcase ───────────────────────────────────── */}
      <section className="py-24 bg-gradient-to-br from-gray-900 to-teal-950 text-white overflow-hidden relative">
        <div className="absolute inset-0 opacity-5"
          style={{ backgroundImage: 'radial-gradient(circle, #fff 1px, transparent 1px)', backgroundSize: '32px 32px' }} />
        <div className="container mx-auto px-4 relative">
          <div className="text-center mb-16">
            <Badge className="bg-white/10 text-teal-200 border-white/20 mb-4">The E-USAM Method</Badge>
            <h2 className="text-3xl md:text-4xl font-bold mb-4">5 Types of Cards. One Powerful Method.</h2>
            <p className="text-teal-200/70 max-w-xl mx-auto">Each card type serves a specific learning purpose — together they create lasting understanding.</p>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 max-w-4xl mx-auto">
            {[
              { type: 'Knowledge', icon: '📖', color: 'from-teal-700 to-teal-900', pts: '10 pts', desc: 'Core concepts explained' },
              { type: 'Quiz', icon: '❓', color: 'from-blue-700 to-blue-900', pts: '15 pts', desc: 'Test understanding' },
              { type: 'Action', icon: '⚡', color: 'from-emerald-700 to-emerald-900', pts: '20 pts', desc: 'Real-world tasks' },
              { type: 'Discussion', icon: '💬', color: 'from-violet-700 to-violet-900', pts: '15 pts', desc: 'Share & reflect' },
              { type: 'Power', icon: '⭐', color: 'from-amber-600 to-amber-800', pts: 'Bonus', desc: 'Special challenges' },
            ].map((card, i) => (
              <div key={i} className={`bg-gradient-to-br ${card.color} rounded-2xl p-5 text-center border border-white/10 hover:scale-105 transition-transform duration-200`}>
                <div className="text-3xl mb-3">{card.icon}</div>
                <div className="font-semibold text-sm mb-1">{card.type}</div>
                <div className="text-xs text-white/60 mb-3 leading-snug">{card.desc}</div>
                <div className="bg-white/10 rounded-full py-1 px-2 text-xs font-bold text-white/80">{card.pts}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Final CTA ─────────────────────────────────────────────── */}
      <section className="py-24 bg-background">
        <div className="container mx-auto px-4">
          <div className="max-w-3xl mx-auto bg-gradient-to-br from-teal-700 via-teal-800 to-[#0a2929] rounded-3xl p-12 text-center text-white relative overflow-hidden shadow-2xl">
            <div className="absolute inset-0 opacity-10"
              style={{ backgroundImage: 'radial-gradient(circle, #fff 1px, transparent 1px)', backgroundSize: '28px 28px' }} />
            <div className="relative">
              <div className="text-5xl mb-6">🚀</div>
              <h2 className="text-3xl md:text-4xl font-bold mb-4 leading-tight">
                Ready to Level Up?
              </h2>
              <p className="text-teal-100/80 mb-8 max-w-lg mx-auto leading-relaxed">
                Join E-USAM today. Start with 16 free courses. Build skills that matter. Every card flip brings you closer to your goal.
              </p>
              <div className="flex flex-wrap gap-4 justify-center">
                <Link to="/register">
                  <Button size="lg" className="bg-white text-teal-900 hover:bg-teal-50 font-semibold px-10 shadow-lg text-base">
                    Get Started Free
                  </Button>
                </Link>
                <Link to="/courses">
                  <Button size="lg" variant="outline" className="border-white/40 text-white bg-white/10 hover:bg-white/20 hover:text-white hover:border-white/60 px-10 text-base">
                    Browse Courses
                  </Button>
                </Link>
              </div>
              <p className="text-teal-300 text-sm mt-6">No credit card · Cancel anytime · Start in 60 seconds</p>
            </div>
          </div>
        </div>
      </section>

    </div>
  );
}