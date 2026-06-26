import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { coursesApi, categoriesApi, CourseListItem, QueryParams } from "@/api";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { useState, useMemo } from "react";
import { useDebounce } from "@/hooks/useDebounce";
import { CardSkeleton } from "@/components/LoadingSpinner";
import { ErrorMessage } from "@/components/ErrorBoundary";

const difficultyColors: Record<string, string> = {
  beginner: "bg-green-100 text-green-800",
  intermediate: "bg-blue-100 text-blue-800",
  advanced: "bg-red-100 text-red-800",
};

function CourseCard({ course }: { course: CourseListItem }) {
  return (
    <Link
      to={`/courses/${course.slug}`}
      className="group block focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 focus-visible:ring-offset-2 rounded-xl"
      aria-label={`View course: ${course.title}. ${course.difficulty} level. ${course.pricing_type === "free" ? "Free" : `$${course.price}`}. ${course.duration_hours} hours, ${course.total_cards} cards.`}
    >
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-sm hover:shadow-lg transition-all duration-300 hover:-translate-y-1">
        <div className="aspect-video bg-gradient-to-br from-teal-600 to-teal-800 relative">
          {course.thumbnail ? (
            <img
              src={course.thumbnail}
              alt=""
              className="w-full h-full object-cover"
              aria-hidden="true"
            />
          ) : (
            <div
              className="w-full h-full flex items-center justify-center text-white/60 text-5xl font-bold"
              aria-hidden="true"
            >
              {course.title.charAt(0)}
            </div>
          )}
          <span
            className={`absolute top-2 right-2 text-xs font-medium px-2 py-1 rounded ${difficultyColors[course.difficulty]}`}
            aria-label={`Difficulty: ${course.difficulty}`}
          >
            {course.difficulty}
          </span>
        </div>
        <div className="p-4">
          <p className="text-xs text-teal-600 font-medium mb-1">
            {course.category_name}
          </p>
          <h3 className="font-semibold text-gray-900 line-clamp-2 mb-2 group-hover:text-teal-700 transition">
            {course.title}
          </h3>
          <p className="text-sm text-gray-500 mb-3">{course.instructor_name}</p>
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span
              aria-label={`${course.duration_hours} hours, ${course.total_cards} cards`}
            >
              {course.duration_hours}h · {course.total_cards} cards
            </span>
            <span
              className="font-bold text-teal-700"
              aria-label={
                course.pricing_type === "free"
                  ? "Free course"
                  : `Price: $${course.price}`
              }
            >
              {course.pricing_type === "free" ? "FREE" : `$${course.price}`}
            </span>
          </div>
          {course.user_progress && (
            <div
              className="mt-3"
              role="progressbar"
              aria-valuenow={Math.round(
                course.user_progress.progress_percentage,
              )}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-label={`${Math.round(course.user_progress.progress_percentage)}% complete`}
            >
              <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className="h-full bg-teal-500 rounded-full"
                  style={{
                    width: `${course.user_progress.progress_percentage}%`,
                  }}
                />
              </div>
              <p className="text-xs text-gray-500 mt-1">
                {Math.round(course.user_progress.progress_percentage)}%
              </p>
            </div>
          )}
        </div>
      </div>
    </Link>
  );
}

export default function CourseCatalog() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [search, setSearch] = useState(searchParams.get("search") || "");
  const debouncedSearch = useDebounce(search, 500);
  const difficulty = searchParams.get("difficulty") || "";
  const categoryId = searchParams.get("category") || "";

  const { data: categoriesData } = useQuery({
    queryKey: ["categories"],
    queryFn: () => categoriesApi.fetchAll(),
  });

  const params = useMemo((): QueryParams => {
    const p: QueryParams = { page_size: 100 };
    if (debouncedSearch) p.search = debouncedSearch;
    if (difficulty) p.difficulty = difficulty;
    if (categoryId) p.category = categoryId;
    return p;
  }, [debouncedSearch, difficulty, categoryId]);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["courses", params],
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
        <aside
          className="lg:w-64 shrink-0 space-y-6"
          aria-label="Course filters"
        >
          <div>
            <h3
              id="search-label"
              className="font-semibold text-sm text-gray-700 mb-2"
            >
              Search
            </h3>
            <Input
              placeholder="Search courses..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              aria-labelledby="search-label"
              aria-label="Search courses by title or description"
            />
          </div>

          <fieldset>
            <legend className="font-semibold text-sm text-gray-700 mb-2">
              Difficulty
            </legend>
            <div
              className="space-y-1"
              role="radiogroup"
              aria-label="Filter by difficulty"
            >
              {["beginner", "intermediate", "advanced"].map((d) => (
                <label
                  key={d}
                  className="flex items-center gap-2 cursor-pointer hover:bg-gray-50 p-1 rounded focus-within:ring-2 focus-within:ring-teal-500"
                >
                  <input
                    type="radio"
                    name="difficulty"
                    checked={difficulty === d}
                    onChange={() =>
                      updateFilter("difficulty", difficulty === d ? "" : d)
                    }
                    className="text-teal-600 focus:ring-2 focus:ring-teal-500"
                    aria-label={`Filter by ${d} difficulty`}
                  />
                  <span className="text-sm capitalize">{d}</span>
                </label>
              ))}
              {difficulty && (
                <button
                  className="text-xs text-teal-600 hover:underline focus:outline-none focus:ring-2 focus:ring-teal-500 rounded px-1"
                  onClick={() => updateFilter("difficulty", "")}
                  aria-label="Clear difficulty filter"
                >
                  Clear
                </button>
              )}
            </div>
          </fieldset>

          {categories.length > 0 && (
            <fieldset>
              <legend className="font-semibold text-sm text-gray-700 mb-2">
                Category
              </legend>
              <div
                className="space-y-1"
                role="radiogroup"
                aria-label="Filter by category"
              >
                {categories.map((cat) => (
                  <div key={cat.id}>
                    <label className="flex items-center gap-2 cursor-pointer hover:bg-gray-50 p-1 rounded focus-within:ring-2 focus-within:ring-teal-500">
                      <input
                        type="radio"
                        name="category"
                        checked={categoryId === String(cat.id)}
                        onChange={() =>
                          updateFilter(
                            "category",
                            categoryId === String(cat.id) ? "" : String(cat.id),
                          )
                        }
                        className="text-teal-600 focus:ring-2 focus:ring-teal-500"
                        aria-label={`Filter by category: ${cat.name}`}
                      />
                      <span className="text-sm">{cat.name}</span>
                    </label>
                    {cat.subcategories?.map((sub) => (
                      <label
                        key={sub.id}
                        className="flex items-center gap-2 cursor-pointer ml-4 hover:bg-gray-50 p-1 rounded focus-within:ring-2 focus-within:ring-teal-500"
                      >
                        <input
                          type="radio"
                          name="category"
                          checked={categoryId === String(sub.id)}
                          onChange={() =>
                            updateFilter(
                              "category",
                              categoryId === String(sub.id)
                                ? ""
                                : String(sub.id),
                            )
                          }
                          className="text-teal-600 focus:ring-2 focus:ring-teal-500"
                          aria-label={`Filter by subcategory: ${sub.name}`}
                        />
                        <span className="text-sm text-gray-600">
                          {sub.name}
                        </span>
                      </label>
                    ))}
                  </div>
                ))}
              </div>
            </fieldset>
          )}
        </aside>

        {/* Course grid */}
        <div className="flex-1">
          {isLoading ? (
            <CardSkeleton count={6} />
          ) : error ? (
            <ErrorMessage
              title="Failed to Load Courses"
              message="We couldn't load the courses. Please check your connection and try again."
              onRetry={() => refetch()}
              retryText="Retry"
            />
          ) : courses.length === 0 ? (
            <div className="text-center py-16">
              <p className="text-gray-500 text-lg">No courses found</p>
              <p className="text-gray-400 text-sm mt-2">
                Try adjusting your filters
              </p>
              <Button
                variant="outline"
                className="mt-4"
                onClick={() => {
                  setSearch("");
                  setSearchParams({});
                }}
              >
                Clear All Filters
              </Button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
              {courses.map((c) => (
                <CourseCard key={c.id} course={c} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
