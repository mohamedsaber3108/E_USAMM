import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { coursesApi, CourseListItem } from '@/api';
import { Button } from '@/components/ui/button';

function CourseCard({ course }: { course: CourseListItem }) {
  const difficultyColors: Record<string, string> = {
    beginner: 'bg-green-100 text-green-800',
    intermediate: 'bg-blue-100 text-blue-800',
    advanced: 'bg-red-100 text-red-800',
  };

  return (
    <Link to={`/courses/${course.slug}`} className="group block">
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-sm hover:shadow-lg transition-all duration-300 hover:-translate-y-1">
        <div className="aspect-video bg-gradient-to-br from-teal-600 to-teal-800 relative">
          {course.thumbnail ? (
            <img src={course.thumbnail} alt={course.title} className="w-full h-full object-cover" />
          ) : (
            <div className="w-full h-full flex items-center justify-center text-white/60 text-4xl font-bold">
              {course.title.charAt(0)}
            </div>
          )}
          {course.is_featured && (
            <span className="absolute top-2 left-2 bg-yellow-400 text-yellow-900 text-xs font-bold px-2 py-1 rounded">⭐ Featured</span>
          )}
          <span className={`absolute top-2 right-2 text-xs font-medium px-2 py-1 rounded ${difficultyColors[course.difficulty] || 'bg-gray-100'}`}>
            {course.difficulty}
          </span>
        </div>
        <div className="p-4">
          <p className="text-xs text-teal-600 font-medium mb-1">{course.category_name}</p>
          <h3 className="font-semibold text-gray-900 line-clamp-2 mb-2 group-hover:text-teal-700 transition">
            {course.title}
          </h3>
          <p className="text-sm text-gray-500 mb-3">{course.instructor_name}</p>
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span>{course.duration_hours}h · {course.total_cards} cards</span>
            <span className="font-bold text-teal-700">
              {course.pricing_type === 'free' ? 'FREE' : `$${course.price}`}
            </span>
          </div>
          {course.user_progress && (
            <div className="mt-3">
              <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className="h-full bg-teal-500 rounded-full transition-all"
                  style={{ width: `${course.user_progress.progress_percentage}%` }}
                />
              </div>
              <p className="text-xs text-gray-500 mt-1">{Math.round(course.user_progress.progress_percentage)}% complete</p>
            </div>
          )}
        </div>
      </div>
    </Link>
  );
}

export default function Landing() {
  const { data } = useQuery({
    queryKey: ['courses', 'featured'],
    queryFn: () => coursesApi.fetchAll({ is_featured: true }),
  });

  const courses = data?.data?.results || [];

  return (
    <div>
      {/* Hero */}
      <section className="relative bg-gradient-to-br from-teal-800 via-teal-700 to-teal-900 text-white overflow-hidden">
        <div className="absolute inset-0 opacity-10">
          <div className="absolute top-20 left-10 w-72 h-72 bg-white rounded-full blur-3xl" />
          <div className="absolute bottom-10 right-20 w-96 h-96 bg-teal-300 rounded-full blur-3xl" />
        </div>
        <div className="container mx-auto px-4 py-24 md:py-32 relative">
          <div className="max-w-3xl">
            <h1 className="text-4xl md:text-5xl lg:text-6xl font-bold mb-6 leading-tight">
              Master Skills Through<br />
              <span className="text-teal-300">Active Learning</span>
            </h1>
            <p className="text-lg md:text-xl text-teal-100 mb-8 max-w-2xl">
              Gamified card-based courses that make learning engaging. Flip cards, earn points, and build real skills.
            </p>
            <div className="flex flex-wrap gap-4">
              <Link to="/courses">
                <Button size="lg" className="bg-white text-teal-800 hover:bg-teal-50 font-semibold px-8">
                  Explore Courses
                </Button>
              </Link>
              <Link to="/register">
                <Button size="lg" variant="outline" className="border-white text-white bg-transparent hover:bg-white/20 hover:text-white px-8">
                  Start Free
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Benefits */}
      <section className="py-16 bg-gray-50">
        <div className="container mx-auto px-4">
          <h2 className="text-3xl font-bold text-center text-gray-900 mb-12">Why E-USAM?</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              { icon: '🃏', title: 'Card-Based Learning', desc: 'Interactive cards make complex topics digestible and fun.' },
              { icon: '🎮', title: 'Gamified Progress', desc: 'Earn points, track progress, and celebrate achievements.' },
              { icon: '🧠', title: 'Active Recall', desc: 'Quiz and action cards test understanding, not just reading.' },
              { icon: '🎯', title: 'Practical Skills', desc: 'Action challenges turn knowledge into real-world abilities.' },
            ].map((b, i) => (
              <div key={i} className="bg-white rounded-xl p-6 shadow-sm hover:shadow-md transition-shadow border border-gray-100">
                <div className="text-4xl mb-4">{b.icon}</div>
                <h3 className="font-semibold text-gray-900 mb-2">{b.title}</h3>
                <p className="text-sm text-gray-600">{b.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Featured Courses */}
      {courses.length > 0 && (
        <section className="py-16">
          <div className="container mx-auto px-4">
            <h2 className="text-3xl font-bold text-center text-gray-900 mb-4">Featured Courses</h2>
            <p className="text-center text-gray-600 mb-12">Start your learning journey today</p>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {courses.map((c) => <CourseCard key={c.id} course={c} />)}
            </div>
            <div className="text-center mt-8">
              <Link to="/courses">
                <Button variant="outline" size="lg">View All Courses</Button>
              </Link>
            </div>
          </div>
        </section>
      )}

      {/* CTA */}
      <section className="py-16 bg-gradient-to-r from-teal-700 to-teal-800 text-white">
        <div className="container mx-auto px-4 text-center">
          <h2 className="text-3xl font-bold mb-4">Ready to Start Learning?</h2>
          <p className="text-teal-100 mb-8 max-w-xl mx-auto">
            Join thousands of learners mastering new skills through our interactive card-based platform.
          </p>
          <Link to="/register">
            <Button size="lg" className="bg-white text-teal-800 hover:bg-teal-50 font-semibold px-8">
              Get Started Free
            </Button>
          </Link>
        </div>
      </section>
    </div>
  );
}
