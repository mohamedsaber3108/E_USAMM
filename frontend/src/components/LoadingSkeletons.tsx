import { motion } from 'framer-motion';
import { Skeleton } from './LoadingSpinner';

// Course Card Skeleton
export function CourseCardSkeleton() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="bg-white dark:bg-gray-800 rounded-2xl overflow-hidden border border-gray-200 dark:border-gray-700 shadow-sm"
    >
      {/* Image skeleton */}
      <Skeleton className="w-full h-48" />

      {/* Content */}
      <div className="p-6 space-y-4">
        {/* Category badge */}
        <Skeleton className="w-20 h-5" />

        {/* Title */}
        <Skeleton className="w-full h-6" />
        <Skeleton className="w-3/4 h-6" />

        {/* Description */}
        <Skeleton className="w-full h-4" />
        <Skeleton className="w-5/6 h-4" />

        {/* Meta info */}
        <div className="flex gap-4 pt-2">
          <Skeleton className="w-16 h-4" />
          <Skeleton className="w-16 h-4" />
          <Skeleton className="w-16 h-4" />
        </div>

        {/* Progress bar */}
        <div className="pt-2">
          <Skeleton className="w-full h-2 rounded-full" />
        </div>
      </div>
    </motion.div>
  );
}

// Simulation Card Skeleton
export function SimulationCardSkeleton() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="bg-white dark:bg-gray-800 rounded-xl overflow-hidden border border-gray-200 dark:border-gray-700 shadow-md"
    >
      {/* Thumbnail skeleton */}
      <Skeleton className="w-full h-48" />

      {/* Content */}
      <div className="p-6 space-y-4">
        {/* Domain badge */}
        <Skeleton className="w-24 h-5" />

        {/* Title */}
        <Skeleton className="w-full h-6" />

        {/* Description */}
        <Skeleton className="w-full h-4" />

        {/* Meta info */}
        <div className="flex gap-4">
          <Skeleton className="w-16 h-4" />
          <Skeleton className="w-16 h-4" />
          <Skeleton className="w-16 h-4" />
        </div>

        {/* Button */}
        <Skeleton className="w-full h-12 rounded-lg" />
      </div>
    </motion.div>
  );
}

// Career Card Skeleton
export function CareerCardSkeleton() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="bg-white dark:bg-gray-800 rounded-2xl p-6 border border-gray-200 dark:border-gray-700 space-y-4"
    >
      {/* Icon */}
      <Skeleton className="w-12 h-12 rounded-lg" />

      {/* Title */}
      <Skeleton className="w-3/4 h-6" />

      {/* Description */}
      <Skeleton className="w-full h-4" />
      <Skeleton className="w-5/6 h-4" />

      {/* Meta chips */}
      <div className="flex gap-2">
        <Skeleton className="w-20 h-6 rounded-full" />
        <Skeleton className="w-24 h-6 rounded-full" />
      </div>

      {/* Button */}
      <Skeleton className="w-full h-10 rounded-lg" />
    </motion.div>
  );
}

// List Item Skeleton (for badges, certificates, etc.)
export function ListItemSkeleton() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700 flex items-center gap-4"
    >
      {/* Icon */}
      <Skeleton className="w-16 h-16 rounded-lg shrink-0" />

      {/* Content */}
      <div className="flex-1 space-y-2">
        <Skeleton className="w-3/4 h-5" />
        <Skeleton className="w-1/2 h-4" />
      </div>

      {/* Badge/Status */}
      <Skeleton className="w-20 h-8 rounded-full shrink-0" />
    </motion.div>
  );
}

// Grid skeleton with stagger animation
export function SkeletonGrid({
  count = 6,
  CardComponent = CourseCardSkeleton
}: {
  count?: number;
  CardComponent?: React.ComponentType;
}) {
  return (
    <motion.div
      className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
      variants={{
        hidden: { opacity: 0 },
        show: {
          opacity: 1,
          transition: { staggerChildren: 0.05 }
        }
      }}
      initial="hidden"
      animate="show"
    >
      {Array.from({ length: count }).map((_, i) => (
        <motion.div
          key={i}
          variants={{
            hidden: { opacity: 0, y: 20 },
            show: { opacity: 1, y: 0 }
          }}
        >
          <CardComponent />
        </motion.div>
      ))}
    </motion.div>
  );
}

// List skeleton with stagger animation
export function SkeletonList({
  count = 5,
  ItemComponent = ListItemSkeleton
}: {
  count?: number;
  ItemComponent?: React.ComponentType;
}) {
  return (
    <motion.div
      className="space-y-4"
      variants={{
        hidden: { opacity: 0 },
        show: {
          opacity: 1,
          transition: { staggerChildren: 0.08 }
        }
      }}
      initial="hidden"
      animate="show"
    >
      {Array.from({ length: count }).map((_, i) => (
        <motion.div
          key={i}
          variants={{
            hidden: { opacity: 0, x: -20 },
            show: { opacity: 1, x: 0 }
          }}
        >
          <ItemComponent />
        </motion.div>
      ))}
    </motion.div>
  );
}
