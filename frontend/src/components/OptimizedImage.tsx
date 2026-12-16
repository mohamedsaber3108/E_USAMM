/**
 * OptimizedImage Component
 * Provides lazy loading, blur placeholders, and responsive images
 * Similar patterns to Next.js Image component but for Vite/React
 */

import { useState, useEffect, useRef, useCallback } from 'react';
import { cn } from '@/lib/utils';
import { useSaveData } from '@/lib/dataSaver';

// Image size presets matching backend
export const IMAGE_SIZES = {
  thumbnail: { width: 400, height: 225 },
  medium: { width: 800, height: 450 },
  large: { width: 1200, height: 675 },
  card: { width: 320, height: 180 },
  avatar: { width: 200, height: 200 },
  cover: { width: 1920, height: 1080 },
} as const;

export type ImageSize = keyof typeof IMAGE_SIZES;

interface OptimizedImageProps {
  src: string;
  alt: string;
  size?: ImageSize;
  width?: number;
  height?: number;
  className?: string;
  containerClassName?: string;
  priority?: boolean; // If true, load immediately without lazy loading
  placeholder?: string; // Blur placeholder URL or base64
  fallback?: string; // Fallback image if load fails
  objectFit?: 'cover' | 'contain' | 'fill' | 'none';
  onLoad?: () => void;
  onError?: () => void;
}

// Generate a simple blur placeholder
const generateBlurPlaceholder = (width: number = 40, height: number = 40): string => {
  // Simple SVG-based placeholder
  const svg = `
    <svg width="${width}" height="${height}" xmlns="http://www.w3.org/2000/svg">
      <rect width="100%" height="100%" fill="#f0f0f0"/>
      <rect width="100%" height="100%" fill="url(#gradient)"/>
      <defs>
        <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" style="stop-color:#e0e0e0;stop-opacity:1" />
          <stop offset="100%" style="stop-color:#f5f5f5;stop-opacity:1" />
        </linearGradient>
      </defs>
    </svg>
  `;
  return `data:image/svg+xml;base64,${btoa(svg)}`;
};

// Default fallback image
const DEFAULT_FALLBACK = generateBlurPlaceholder(400, 225);

export function OptimizedImage({
  src,
  alt,
  size = 'medium',
  width,
  height,
  className,
  containerClassName,
  priority: priorityProp = false,
  placeholder,
  fallback,
  objectFit = 'cover',
  onLoad,
  onError,
}: OptimizedImageProps) {
  // WT-22: with Save data on, nothing loads eagerly; images wait until they are near the screen.
  const saveData = useSaveData();
  const priority = priorityProp && !saveData;
  const [isLoaded, setIsLoaded] = useState(false);
  const [hasError, setHasError] = useState(false);
  const [isInView, setIsInView] = useState(priority);
  const imgRef = useRef<HTMLDivElement>(null);

  // Get dimensions from size preset or use provided values
  const dimensions = IMAGE_SIZES[size] || IMAGE_SIZES.medium;
  const finalWidth = width || dimensions.width;
  const finalHeight = height || dimensions.height;

  // Intersection Observer for lazy loading
  useEffect(() => {
    if (priority) return;

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setIsInView(true);
            observer.disconnect();
          }
        });
      },
      {
        rootMargin: '50px', // Start loading 50px before entering viewport
        threshold: 0.01,
      }
    );

    if (imgRef.current) {
      observer.observe(imgRef.current);
    }

    return () => observer.disconnect();
  }, [priority]);

  // Handle image load
  const handleLoad = useCallback(() => {
    setIsLoaded(true);
    onLoad?.();
  }, [onLoad]);

  // Handle image error
  const handleError = useCallback(() => {
    setHasError(true);
    onError?.();
  }, [onError]);

  // Generate WebP variant URL if possible
  const getOptimizedSrc = (originalSrc: string): string => {
    if (!originalSrc) return '';
    
    // If already a WebP or external URL, return as-is
    if (originalSrc.includes('.webp') || originalSrc.startsWith('http')) {
      return originalSrc;
    }
    
    // Try to use WebP variant
    const basePath = originalSrc.split('.').slice(0, -1).join('.');
    const webpSrc = `${basePath}.webp`;
    
    return webpSrc;
  };

  const imageSrc = hasError ? (fallback || DEFAULT_FALLBACK) : src;
  const blurPlaceholder = placeholder || generateBlurPlaceholder(finalWidth / 10, finalHeight / 10);

  return (
    <div
      ref={imgRef}
      className={cn(
        'relative overflow-hidden bg-gray-100',
        containerClassName
      )}
      style={{
        width: finalWidth,
        height: finalHeight,
      }}
    >
      {/* Blur placeholder */}
      {!isLoaded && (
        <div
          className="absolute inset-0 animate-pulse"
          style={{
            backgroundImage: `url(${blurPlaceholder})`,
            backgroundSize: 'cover',
            backgroundPosition: 'center',
            filter: 'blur(10px)',
            transform: 'scale(1.1)', // Prevent blur edges from showing
          }}
          aria-hidden="true"
        />
      )}

      {/* Main image */}
      {isInView && (
        <picture>
          {/* WebP source for browsers that support it */}
          <source
            srcSet={getOptimizedSrc(imageSrc)}
            type="image/webp"
          />
          {/* Fallback to original format */}
          <img
            src={imageSrc}
            alt={alt}
            width={finalWidth}
            height={finalHeight}
            loading={priority ? 'eager' : 'lazy'}
            decoding="async"
            onLoad={handleLoad}
            onError={handleError}
            className={cn(
              'transition-opacity duration-300',
              objectFit === 'cover' && 'object-cover',
              objectFit === 'contain' && 'object-contain',
              objectFit === 'fill' && 'object-fill',
              objectFit === 'none' && 'object-none',
              isLoaded ? 'opacity-100' : 'opacity-0',
              className
            )}
            style={{
              width: '100%',
              height: '100%',
            }}
          />
        </picture>
      )}
    </div>
  );
}

// Responsive image component with srcset
interface ResponsiveImageProps extends Omit<OptimizedImageProps, 'width' | 'height'> {
  sizes?: string; // e.g., "(max-width: 768px) 100vw, 50vw"
  srcSet?: Array<{ src: string; width: number }>;
}

export function ResponsiveImage({
  src,
  alt,
  sizes = '100vw',
  srcSet,
  ...props
}: ResponsiveImageProps) {
  const [isLoaded, setIsLoaded] = useState(false);
  const [hasError, setHasError] = useState(false);
  const [isInView, setIsInView] = useState(props.priority || false);
  const imgRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (props.priority) return;

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setIsInView(true);
            observer.disconnect();
          }
        });
      },
      { rootMargin: '50px', threshold: 0.01 }
    );

    if (imgRef.current) {
      observer.observe(imgRef.current);
    }

    return () => observer.disconnect();
  }, [props.priority]);

  // Generate srcSet if not provided
  const generateSrcSet = (): string => {
    if (srcSet) {
      return srcSet.map(s => `${s.src} ${s.width}w`).join(', ');
    }
    
    // Auto-generate from size presets
    return Object.values(IMAGE_SIZES)
      .filter(s => s.width <= 1200)
      .map(s => {
        const basePath = src.split('.').slice(0, -1).join('.');
        return `${basePath}_${s.width}w.webp ${s.width}w`;
      })
      .join(', ');
  };

  return (
    <div ref={imgRef} className="relative overflow-hidden">
      {isInView && (
        <img
          src={src}
          srcSet={generateSrcSet()}
          sizes={sizes}
          alt={alt}
          loading={props.priority ? 'eager' : 'lazy'}
          decoding="async"
          onLoad={() => setIsLoaded(true)}
          onError={() => setHasError(true)}
          className={cn(
            'w-full h-auto transition-opacity duration-300',
            isLoaded ? 'opacity-100' : 'opacity-0',
            props.className
          )}
        />
      )}
    </div>
  );
}

// Avatar component with optimized loading
interface AvatarImageProps {
  src?: string;
  alt: string;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  className?: string;
  fallbackText?: string; // Initials to show if no image
}

const AVATAR_SIZES = {
  sm: 32,
  md: 48,
  lg: 64,
  xl: 96,
} as const;

export function AvatarImage({
  src,
  alt,
  size = 'md',
  className,
  fallbackText,
}: AvatarImageProps) {
  const [hasError, setHasError] = useState(false);
  const dimension = AVATAR_SIZES[size];

  if (!src || hasError) {
    return (
      <div
        className={cn(
          'rounded-full bg-primary/10 flex items-center justify-center text-primary font-medium',
          className
        )}
        style={{ width: dimension, height: dimension }}
      >
        {fallbackText || alt.charAt(0).toUpperCase()}
      </div>
    );
  }

  return (
    <OptimizedImage
      src={src}
      alt={alt}
      size="avatar"
      width={dimension}
      height={dimension}
      className={cn('rounded-full', className)}
      containerClassName="rounded-full overflow-hidden"
      fallback={fallbackText ? undefined : undefined}
      onError={() => setHasError(true)}
    />
  );
}

// Course thumbnail component
interface CourseThumbnailProps {
  src?: string;
  alt: string;
  size?: 'card' | 'medium' | 'large';
  className?: string;
}

export function CourseThumbnail({
  src,
  alt,
  size = 'medium',
  className,
}: CourseThumbnailProps) {
  const [hasError, setHasError] = useState(false);

  if (!src || hasError) {
    return (
      <div
        className={cn(
          'bg-gray-100 flex items-center justify-center',
          className
        )}
        style={{
          width: '100%',
          aspectRatio: '16/9',
        }}
      >
        <svg
          className="w-12 h-12 text-gray-300"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
          />
        </svg>
      </div>
    );
  }

  return (
    <OptimizedImage
      src={src}
      alt={alt}
      size={size}
      className={className}
      containerClassName="w-full aspect-video"
      onError={() => setHasError(true)}
    />
  );
}

export default OptimizedImage;