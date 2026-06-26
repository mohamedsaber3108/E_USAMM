import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  coursesApi,
  categoriesApi,
  CourseListItem,
  CourseCategory,
} from "@/api";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { motion } from "framer-motion";
import {
  staggerContainerVariants,
  staggerItemVariants,
} from "@/lib/animations";

/* ─── Course Card ─────────────────────────────────────────── */
function CourseCard({ course }: { course: CourseListItem }) {
  const difficultyColors: Record<string, string> = {
    beginner: "bg-emerald-100 text-emerald-800",
    intermediate: "bg-blue-100 text-blue-800",
    advanced: "bg-rose-100 text-rose-800",
  };
  return (
    <Link
      to={`/courses/${course.slug}`}
      className="group block flex-shrink-0 w-72 md:w-auto focus:ring-2 focus:ring-teal-500 rounded-2xl"
      aria-label={`View course: ${course.title} by ${course.instructor_name}. ${course.difficulty} level, ${course.duration_hours} hours, ${course.total_cards} cards. ${course.pricing_type === "free" ? "Free" : `$${course.price}`}`}
    >
      <div className="bg-white rounded-2xl border border-gray-100 overflow-hidden shadow-sm hover:shadow-xl transition-all duration-300 hover:-translate-y-1 h-full">
        <div className="aspect-video bg-gradient-to-br from-teal-700 to-teal-900 relative">
          {course.thumbnail ? (
            <img
              src={course.thumbnail}
              alt=""
              className="w-full h-full object-cover"
              aria-hidden="true"
            />
          ) : (
            <div
              className="w-full h-full flex items-center justify-center text-white/30 text-6xl font-bold select-none"
              aria-hidden="true"
            >
              {course.title.charAt(0)}
            </div>
          )}
          {course.is_featured && (
            <span
              className="absolute top-3 left-3 bg-amber-400 text-amber-900 text-xs font-bold px-2.5 py-1 rounded-full"
              aria-label="Featured course"
            >
              ⭐ Featured
            </span>
          )}
          <span
            className={`absolute top-3 right-3 text-xs font-semibold px-2.5 py-1 rounded-full ${difficultyColors[course.difficulty] || "bg-gray-100"}`}
          >
            {course.difficulty}
          </span>
        </div>
        <div className="p-5">
          <p className="text-xs font-semibold text-teal-600 uppercase tracking-wide mb-1.5">
            {course.category_name}
          </p>
          <h3 className="font-semibold text-gray-900 line-clamp-2 mb-2 group-hover:text-teal-700 transition leading-snug">
            {course.title}
          </h3>
          <p className="text-sm text-gray-400 mb-4">{course.instructor_name}</p>
          <div className="flex items-center justify-between text-xs text-gray-500 pt-3 border-t border-gray-100">
            <span className="flex items-center gap-1">
              <span aria-hidden="true">🕐</span> {course.duration_hours}h
              &nbsp;·&nbsp; <span aria-hidden="true">🃏</span>{" "}
              {course.total_cards} cards
            </span>
            <span
              className={`font-bold text-sm ${course.pricing_type === "free" ? "text-emerald-600" : "text-teal-700"}`}
            >
              {course.pricing_type === "free" ? "FREE" : `$${course.price}`}
            </span>
          </div>
        </div>
      </div>
    </Link>
  );
}

/* ─── Stat Item ───────────────────────────────────────────── */
function Stat({ value, label }: { value: string; label: string }) {
  return (
    <div className="text-center">
      <div className="text-3xl md:text-4xl font-bold text-white">{value}</div>
      <div className="text-teal-300 text-sm mt-1 font-medium">{label}</div>
    </div>
  );
}

/* ─── Step Card ───────────────────────────────────────────── */
function Step({
  num,
  icon,
  title,
  desc,
}: {
  num: string;
  icon: string;
  title: string;
  desc: string;
}) {
  return (
    <div className="relative flex flex-col items-center text-center p-8 bg-white rounded-2xl shadow-sm border border-gray-100 hover:shadow-lg transition-shadow">
      <div className="absolute -top-4 left-1/2 -translate-x-1/2 w-8 h-8 bg-teal-700 text-white text-xs font-bold rounded-full flex items-center justify-center shadow-lg">
        {num}
      </div>
      <div className="text-5xl mb-4 mt-2">{icon}</div>
      <h3 className="font-semibold text-gray-900 text-lg mb-2">{title}</h3>
      <p className="text-gray-500 text-sm leading-relaxed">{desc}</p>
    </div>
  );
}

/* ─── Feature Card ────────────────────────────────────────── */
function Feature({
  icon,
  title,
  desc,
  color,
}: {
  icon: string;
  title: string;
  desc: string;
  color: string;
}) {
  return (
    <div className="group flex gap-4 p-6 bg-white rounded-2xl border border-gray-100 hover:border-teal-200 hover:shadow-lg transition-all duration-300">
      <div
        className={`w-12 h-12 rounded-xl flex items-center justify-center text-2xl flex-shrink-0 ${color}`}
      >
        {icon}
      </div>
      <div>
        <h3 className="font-semibold text-gray-900 mb-1 group-hover:text-teal-700 transition">
          {title}
        </h3>
        <p className="text-sm text-gray-500 leading-relaxed">{desc}</p>
      </div>
    </div>
  );
}

/* ─── Floating Card Visual ────────────────────────────────── */
function HeroCardStack() {
  const cards = [
    {
      label: "Knowledge",
      color: "from-teal-600 to-teal-800",
      rotate: "-rotate-6",
      z: "z-10",
      translate: "translate-y-4",
    },
    {
      label: "Quiz",
      color: "from-blue-600 to-blue-800",
      rotate: "rotate-2",
      z: "z-20",
      translate: "",
    },
    {
      label: "Action",
      color: "from-emerald-600 to-emerald-800",
      rotate: "rotate-6",
      z: "z-30",
      translate: "-translate-y-4",
    },
  ];
  return (
    <div className="relative w-56 h-80 mx-auto mt-8 lg:mt-0">
      {cards.map((c, i) => (
        <div
          key={i}
          className={`absolute inset-0 bg-gradient-to-br ${c.color} rounded-2xl shadow-2xl ${c.rotate} ${c.z} ${c.translate} transition-transform duration-500 flex flex-col items-center justify-center gap-3 border border-white/10`}
          style={{ transformOrigin: "bottom center" }}
        >
          <div className="w-12 h-12 rounded-full bg-white/20 flex items-center justify-center text-2xl">
            {i === 0 ? "📖" : i === 1 ? "❓" : "⚡"}
          </div>
          <span className="text-white font-semibold text-sm tracking-wide">
            {c.label}
          </span>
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
        </div>
      ))}
    </div>
  );
}

/* ─── Main Landing Page ───────────────────────────────────── */
export default function Landing() {
  const { data: coursesData } = useQuery({
    queryKey: ["courses", "featured"],
    queryFn: () => coursesApi.fetchAll({ is_featured: true, page_size: 6 }),
  });
  const { data: categoriesData } = useQuery({
    queryKey: ["categories"],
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
          <div
            className="absolute inset-0 opacity-5"
            style={{
              backgroundImage:
                "radial-gradient(circle, #fff 1px, transparent 1px)",
              backgroundSize: "40px 40px",
            }}
          />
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
                Flip cards, earn points, and build real-world skills. E-USAM
                turns learning into an engaging game — with 55+ courses across 9
                categories.
              </p>
              <div className="flex flex-wrap gap-4 mb-10">
                <Link to="/courses">
                  <Button
                    size="lg"
                    className="bg-white text-teal-900 hover:bg-teal-50 font-semibold px-8 shadow-lg shadow-black/20 text-base"
                  >
                    Explore Courses
                  </Button>
                </Link>
                <Link to="/register">
                  <Button
                    size="lg"
                    variant="outline"
                    className="border-white/40 text-white bg-white/10 hover:bg-white/20 hover:text-white hover:border-white/60 px-8 text-base backdrop-blur"
                  >
                    Start Free →
                  </Button>
                </Link>
              </div>
              {/* Trust badges */}
              <div className="flex flex-wrap items-center gap-6 text-sm text-teal-300">
                <span className="flex items-center gap-1.5">
                  <span className="text-emerald-400">✓</span> No credit card
                  needed
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="text-emerald-400">✓</span> 16 free courses
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="text-emerald-400">✓</span> Learn at your pace
                </span>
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
            <Stat value="55+" label="Courses" />
            <Stat value="620+" label="Learning Cards" />
            <Stat value="9" label="Categories" />
            <Stat value="Free" label="To Get Started" />
          </div>
        </div>
      </section>

      {/* ── How It Works ─────────────────────────────────────────── */}
      <section className="py-24 bg-gray-50">
        <div className="container mx-auto px-4">
          <div className="text-center mb-16">
            <Badge
              variant="outline"
              className="text-teal-700 border-teal-200 bg-teal-50 mb-4"
            >
              How it works
            </Badge>
            <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4">
              Learning Made Simple
            </h2>
            <p className="text-gray-500 max-w-xl mx-auto">
              Three steps to turn curiosity into capability
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-10 max-w-4xl mx-auto relative">
            {/* Connector line */}
            <div className="hidden md:block absolute top-1/2 left-[16.66%] right-[16.66%] h-px bg-gradient-to-r from-teal-200 via-teal-300 to-teal-200 -translate-y-1/2 z-0" />
            <Step
              num="1"
              icon="🔍"
              title="Browse Courses"
              desc="Discover 55+ expert-crafted courses across 9 categories — from tech to business to soft skills."
            />
            <Step
              num="2"
              icon="🃏"
              title="Flip & Learn"
              desc="Knowledge, Quiz, Action, Discussion, and Power cards. Each flip deepens understanding."
            />
            <Step
              num="3"
              icon="🏆"
              title="Earn & Grow"
              desc="Collect points, track progress, and build a portfolio of real-world skills."
            />
          </div>
        </div>
      </section>

      {/* ── Features ─────────────────────────────────────────────── */}
      <section className="py-24 bg-white">
        <div className="container mx-auto px-4">
          <div className="flex flex-col lg:flex-row gap-16 items-center">
            <div className="flex-1 max-w-lg">
              <Badge
                variant="outline"
                className="text-teal-700 border-teal-200 bg-teal-50 mb-4"
              >
                Why E-USAM?
              </Badge>
              <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4 leading-tight">
                A Better Way to Learn
              </h2>
              <p className="text-gray-500 leading-relaxed mb-6">
                Traditional courses are passive. E-USAM is active. Every card
                demands interaction — read, quiz yourself, take action, join
                discussion. Knowledge that sticks.
              </p>
              <Link to="/courses">
                <Button className="bg-teal-700 hover:bg-teal-800 text-white px-6">
                  Browse All Courses →
                </Button>
              </Link>
            </div>
            <div className="flex-1 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Feature
                icon="🃏"
                title="5 Card Types"
                desc="Knowledge, Quiz, Action, Discussion, and Power cards — each with a different learning purpose."
                color="bg-teal-50"
              />
              <Feature
                icon="🎮"
                title="Gamified Progress"
                desc="Points, milestones, and progress tracking that turn every card flip into a win."
                color="bg-amber-50"
              />
              <Feature
                icon="🧠"
                title="Active Recall"
                desc="Quiz and action cards don't let you passively scroll. They force you to retrieve and apply."
                color="bg-blue-50"
              />
              <Feature
                icon="🚀"
                title="55+ Expert Courses"
                desc="Curated courses across tech, business, marketing, design, data science, and more."
                color="bg-emerald-50"
              />
              <Feature
                icon="💡"
                title="Practical Challenges"
                desc="Action cards give you real tasks. You leave each course with deliverables, not just notes."
                color="bg-violet-50"
              />
              <Feature
                icon="🆓"
                title="Free to Start"
                desc="16 courses are completely free. No credit card, no trial period. Just learn."
                color="bg-rose-50"
              />
            </div>
          </div>
        </div>
      </section>

      {/* ── Categories ───────────────────────────────────────────── */}
      {categories.length > 0 && (
        <section className="py-20 bg-gray-50">
          <div className="container mx-auto px-4">
            <div className="text-center mb-12">
              <Badge
                variant="outline"
                className="text-teal-700 border-teal-200 bg-teal-50 mb-4"
              >
                Categories
              </Badge>
              <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4">
                Find Your Path
              </h2>
              <p className="text-gray-500">
                9 categories. Something for everyone.
              </p>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3 max-w-4xl mx-auto">
              {categories
                .flatMap((cat) =>
                  cat.subcategories?.length ? cat.subcategories : [cat],
                )
                .map((cat: CourseCategory, i) => {
                  const icons = [
                    "💼",
                    "💻",
                    "📊",
                    "🎨",
                    "📣",
                    "🧠",
                    "👥",
                    "🌐",
                    "🎓",
                  ];
                  const colors = [
                    "bg-teal-50 text-teal-800 border-teal-100 hover:bg-teal-100 hover:border-teal-200",
                    "bg-blue-50 text-blue-800 border-blue-100 hover:bg-blue-100 hover:border-blue-200",
                    "bg-violet-50 text-violet-800 border-violet-100 hover:bg-violet-100 hover:border-violet-200",
                    "bg-amber-50 text-amber-800 border-amber-100 hover:bg-amber-100 hover:border-amber-200",
                    "bg-rose-50 text-rose-800 border-rose-100 hover:bg-rose-100 hover:border-rose-200",
                    "bg-emerald-50 text-emerald-800 border-emerald-100 hover:bg-emerald-100 hover:border-emerald-200",
                    "bg-orange-50 text-orange-800 border-orange-100 hover:bg-orange-100 hover:border-orange-200",
                    "bg-cyan-50 text-cyan-800 border-cyan-100 hover:bg-cyan-100 hover:border-cyan-200",
                    "bg-indigo-50 text-indigo-800 border-indigo-100 hover:bg-indigo-100 hover:border-indigo-200",
                  ];
                  return (
                    <Link
                      key={cat.id}
                      to={`/courses?category=${cat.id}`}
                      className={`flex flex-col items-center gap-2 p-4 rounded-2xl border transition-all duration-200 text-center cursor-pointer hover:-translate-y-0.5 hover:shadow-md ${colors[i % colors.length]}`}
                    >
                      <span className="text-2xl">
                        {icons[i % icons.length]}
                      </span>
                      <span className="text-xs font-semibold leading-tight">
                        {cat.name}
                      </span>
                    </Link>
                  );
                })}
            </div>
          </div>
        </section>
      )}

      {/* ── Featured Courses ─────────────────────────────────────── */}
      {courses.length > 0 && (
        <section className="py-24 bg-white">
          <div className="container mx-auto px-4">
            <div className="flex items-end justify-between mb-12">
              <div>
                <Badge
                  variant="outline"
                  className="text-teal-700 border-teal-200 bg-teal-50 mb-4"
                >
                  Featured
                </Badge>
                <h2 className="text-3xl md:text-4xl font-bold text-gray-900">
                  Top Courses to Start
                </h2>
                <p className="text-gray-500 mt-2">
                  Handpicked for high impact and learner success
                </p>
              </div>
              <Link to="/courses" className="hidden md:block">
                <Button
                  variant="outline"
                  className="border-teal-200 text-teal-700 hover:bg-teal-50"
                >
                  View All 55+ →
                </Button>
              </Link>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {courses.slice(0, 6).map((c) => (
                <CourseCard key={c.id} course={c} />
              ))}
            </div>
            <div className="text-center mt-10 md:hidden">
              <Link to="/courses">
                <Button
                  variant="outline"
                  size="lg"
                  className="border-teal-200 text-teal-700 hover:bg-teal-50"
                >
                  View All Courses →
                </Button>
              </Link>
            </div>
          </div>
        </section>
      )}

      {/* ── Card Types Showcase ───────────────────────────────────── */}
      <section className="py-24 bg-gradient-to-br from-gray-900 to-teal-950 text-white overflow-hidden relative">
        <div
          className="absolute inset-0 opacity-5"
          style={{
            backgroundImage:
              "radial-gradient(circle, #fff 1px, transparent 1px)",
            backgroundSize: "32px 32px",
          }}
        />
        <div className="container mx-auto px-4 relative">
          <div className="text-center mb-16">
            <Badge className="bg-white/10 text-teal-200 border-white/20 mb-4">
              The E-USAM Method
            </Badge>
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              5 Types of Cards. One Powerful Method.
            </h2>
            <p className="text-teal-200/70 max-w-xl mx-auto">
              Each card type serves a specific learning purpose — together they
              create lasting understanding.
            </p>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 max-w-4xl mx-auto">
            {[
              {
                type: "Knowledge",
                icon: "📖",
                color: "from-teal-700 to-teal-900",
                pts: "10 pts",
                desc: "Core concepts explained",
              },
              {
                type: "Quiz",
                icon: "❓",
                color: "from-blue-700 to-blue-900",
                pts: "15 pts",
                desc: "Test understanding",
              },
              {
                type: "Action",
                icon: "⚡",
                color: "from-emerald-700 to-emerald-900",
                pts: "20 pts",
                desc: "Real-world tasks",
              },
              {
                type: "Discussion",
                icon: "💬",
                color: "from-violet-700 to-violet-900",
                pts: "15 pts",
                desc: "Share & reflect",
              },
              {
                type: "Power",
                icon: "⭐",
                color: "from-amber-600 to-amber-800",
                pts: "Bonus",
                desc: "Special challenges",
              },
            ].map((card, i) => (
              <div
                key={i}
                className={`bg-gradient-to-br ${card.color} rounded-2xl p-5 text-center border border-white/10 hover:scale-105 transition-transform duration-200`}
              >
                <div className="text-3xl mb-3">{card.icon}</div>
                <div className="font-semibold text-sm mb-1">{card.type}</div>
                <div className="text-xs text-white/60 mb-3 leading-snug">
                  {card.desc}
                </div>
                <div className="bg-white/10 rounded-full py-1 px-2 text-xs font-bold text-white/80">
                  {card.pts}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Final CTA ─────────────────────────────────────────────── */}
      <section className="py-24 bg-white">
        <div className="container mx-auto px-4">
          <div className="max-w-3xl mx-auto bg-gradient-to-br from-teal-700 via-teal-800 to-[#0a2929] rounded-3xl p-12 text-center text-white relative overflow-hidden shadow-2xl">
            <div
              className="absolute inset-0 opacity-10"
              style={{
                backgroundImage:
                  "radial-gradient(circle, #fff 1px, transparent 1px)",
                backgroundSize: "28px 28px",
              }}
            />
            <div className="relative">
              <div className="text-5xl mb-6">🚀</div>
              <h2 className="text-3xl md:text-4xl font-bold mb-4 leading-tight">
                Ready to Level Up?
              </h2>
              <p className="text-teal-100/80 mb-8 max-w-lg mx-auto leading-relaxed">
                Join E-USAM today. Start with 16 free courses. Build skills that
                matter. Every card flip brings you closer to your goal.
              </p>
              <div className="flex flex-wrap gap-4 justify-center">
                <Link to="/register">
                  <Button
                    size="lg"
                    className="bg-white text-teal-900 hover:bg-teal-50 font-semibold px-10 shadow-lg text-base"
                  >
                    Get Started Free
                  </Button>
                </Link>
                <Link to="/courses">
                  <Button
                    size="lg"
                    variant="outline"
                    className="border-white/40 text-white bg-white/10 hover:bg-white/20 hover:text-white hover:border-white/60 px-10 text-base"
                  >
                    Browse Courses
                  </Button>
                </Link>
              </div>
              <p className="text-teal-300 text-sm mt-6">
                No credit card · Cancel anytime · Start in 60 seconds
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
