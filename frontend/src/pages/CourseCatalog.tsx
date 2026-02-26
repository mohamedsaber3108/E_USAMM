import { useQuery } from '@tanstack/react-query';
import { Link, useSearchParams } from 'react-router-dom';
import { coursesApi, categoriesApi, CourseListItem } from '@/api';
import { Input } from '@/components/ui/input';
import { useState, useMemo } from 'react';

const difficultyColors: Record<string, string> = {
  beginner: 'bg-green-100 text-green-800',
  intermediate: 'bg-blue-100 text-blue-800',
  advanced: 'bg-red-100 text-red-800',
};

function CourseCard({ course }: { course: CourseListItem }) {
  return (
    <Link to={`/courses/${course.slug}`} className="group block">
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-sm hover:shadow-lg transition-all duration-300 hover:-translate-y-1">
        <div className="aspect-video bg-gradient-to-br from-teal-600 to-teal-800 relative">
          {course.thumbnail ? (
            <img src={course.thumbnail} alt={course.title} className="w-full h-full object-cover" />
          ) : (
            <div className="w-full h-full flex items-center justify-center text-white/60 text-5xl font-bold">
              {course.title.charAt(0)}
            </div>
          )}
          <span className={`absolute top-2 right-2 text-xs font-medium px-2 py-1 rounded ${difficultyColors[course.difficulty]}`}>
            {course.difficulty}
          </span>
        </div>
        <div className="p-4">
          <p className="text-xs text-teal-600 font-medium mb-1">{course.category_name}</p>
          <h3 className="font-semibold text-gray-900 line-clamp-2 mb-2 group-hover:text-teal-700 transition">{course.title}</h3>
          <p className="text-sm text-gray-500 mb-3">{course.instructor_name}</p>
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span>{course.duration_hours}h · {course.total_cards} cards</span>
            <span className="font-bold text-teal-700">{course.pricing_type === 'free' ? 'FREE' : `$${course.price}`}</span>
          </div>
          {course.user_progress && (
            <div className="mt-3">
              <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
                <div className="h-full bg-teal-500 rounded-full" style={{ width: `${course.user_progress.progress_percentage}%` }} />
              </div>
              <p className="text-xs text-gray-500 mt-1">{Math.round(course.user_progress.progress_percentage)}%</p>
            </div>
          )}
        </div>
      </div>
    </Link>
  );
}

export default function CourseCatalog() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [search, setSearch] = useState(searchParams.get('search') || '');
  const difficulty = searchParams.get('difficulty') || '';
  const categoryId = searchParams.get('category') || '';

  const { data: categoriesData } = useQuery({
    queryKey: ['categories'],
    queryFn: () => categoriesApi.fetchAll(),
  });

  const params = useMemo(() => {
    const p: Record<string, any> = { page_size: 100 };
    if (search) p.search = search;
    if (difficulty) p.difficulty = difficulty;
    if (categoryId) p.category = categoryId;
    return p;
  }, [search, difficulty, categoryId]);

  const { data, isLoading } = useQuery({
    queryKey: ['courses', params],
    queryFn: () => coursesApi.fetchAll(params),
  });

  const courses = data?.data?.results || [];
  const categories = categoriesData?.data || [];

  const updateFilter = (key: string, value: string) => {
    const p = new URLSearchParams(searchParams);
    if (value) p.set(key, value);
    else p.delete(key);
    setSearchParams(p);
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold text-gray-900 mb-2">Course Catalog</h1>
      <p className="text-gray-600 mb-8">Browse and discover courses</p>

      <div className="flex flex-col lg:flex-row gap-8">
        {/* Filters sidebar */}
        <div className="lg:w-64 shrink-0 space-y-6">
          <div>
            <h3 className="font-semibold text-sm text-gray-700 mb-2">Search</h3>
            <Input
              placeholder="Search courses..."
              value={search}
              onChange={e => {
                setSearch(e.target.value);
                updateFilter('search', e.target.value);
              }}
            />
          </div>

          <div>
            <h3 className="font-semibold text-sm text-gray-700 mb-2">Difficulty</h3>
            <div className="space-y-1">
              {['beginner', 'intermediate', 'advanced'].map(d => (
                <label key={d} className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="radio"
                    name="difficulty"
                    checked={difficulty === d}
                    onChange={() => updateFilter('difficulty', difficulty === d ? '' : d)}
                    className="text-teal-600"
                  />
                  <span className="text-sm capitalize">{d}</span>
                </label>
              ))}
              {difficulty && (
                <button className="text-xs text-teal-600 hover:underline" onClick={() => updateFilter('difficulty', '')}>
                  Clear
                </button>
              )}
            </div>
          </div>

          {categories.length > 0 && (
            <div>
              <h3 className="font-semibold text-sm text-gray-700 mb-2">Category</h3>
              <div className="space-y-1">
                {categories.map(cat => (
                  <div key={cat.id}>
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="radio"
                        name="category"
                        checked={categoryId === String(cat.id)}
                        onChange={() => updateFilter('category', categoryId === String(cat.id) ? '' : String(cat.id))}
                        className="text-teal-600"
                      />
                      <span className="text-sm">{cat.name}</span>
                    </label>
                    {cat.subcategories?.map(sub => (
                      <label key={sub.id} className="flex items-center gap-2 cursor-pointer ml-4">
                        <input
                          type="radio"
                          name="category"
                          checked={categoryId === String(sub.id)}
                          onChange={() => updateFilter('category', categoryId === String(sub.id) ? '' : String(sub.id))}
                          className="text-teal-600"
                        />
                        <span className="text-sm text-gray-600">{sub.name}</span>
                      </label>
                    ))}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Course grid */}
        <div className="flex-1">
          {isLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
              {[1, 2, 3].map(i => (
                <div key={i} className="bg-gray-100 rounded-xl h-80 animate-pulse" />
              ))}
            </div>
          ) : courses.length === 0 ? (
            <div className="text-center py-16">
              <p className="text-gray-500 text-lg">No courses found</p>
              <p className="text-gray-400 text-sm mt-2">Try adjusting your filters</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
              {courses.map(c => <CourseCard key={c.id} course={c} />)}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
