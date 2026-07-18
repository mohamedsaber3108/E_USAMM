/**
 * SkeletonCard - Shimmer loading skeleton matching CourseCard dimensions
 * 
 * Used for loading states in course grids. Matches the exact structure of CourseCard:
 * - aspect-[16/10] thumbnail area
 * - p-5 content area with category, title, instructor, and metadata placeholders
 */
function SkeletonCard() {
  return (
    <div className="bg-card rounded-2xl border border-border/60 overflow-hidden animate-pulse">
      {/* Thumbnail skeleton - matches aspect-[16/10] */}
      <div className="aspect-[16/10] bg-muted relative overflow-hidden">
        <div className="absolute inset-0 skeleton-shimmer" />
      </div>
      
      {/* Content skeleton - matches p-5 structure */}
      <div className="p-5 space-y-3">
        {/* Category placeholder */}
        <div className="h-3 bg-muted rounded w-1/4 skeleton-shimmer" />
        
        {/* Title placeholder */}
        <div className="h-4 bg-muted rounded w-3/4 skeleton-shimmer" />
        
        {/* Instructor/metadata placeholder */}
        <div className="h-3 bg-muted rounded w-1/2 skeleton-shimmer" />
      </div>
    </div>
  );
}

export default SkeletonCard;