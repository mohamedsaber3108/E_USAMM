/**
 * Optimized Image Component
 * Provides lazy loading, blur placeholders, and responsive images
 */

import { useState, useEffect, useRef, useCallback } from "react";
import { motion } from "framer-motion";

interface OptimizedImageProps {
  src: string;
  alt: string;
  width?: number;
  height?: number;
  className?: string;
  placeholder?: "blur" | "skeleton" | "none";
  blurDataURL?: string;
  sizes?: string;
  priority?: boolean;
  quality?: number;
  objectFit?: "cover" | "contain" | "fill" | "none";
  objectPosition?: string;
  fallback?: string;
  onLoad?: () => void;
  onError?: () => void;
}

// Generate a simple blur placeholder
const generateBlurPlaceholder = (
  width: number = 10,
  height: number = 10,
): string => {
  // Create a simple SVG blur placeholder
  const svg = `
    <svg width="${width}" height="${height}" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" style="stop-color:#f0f0f0;stop-opacity:1" />
          <stop offset="100%" style="stop-color:#e0e0e0;stop-opacity:1" />
        </linearGradient>
      </defs>
      <rect width="100%" height="100%" fill="url(#gradient)" />
    </svg>
  `;
  return `data:image/svg+xml;base64,${btoa(svg)}`;
};

// Intersection Observer hook for lazy loading
function useIntersectionObserver(
  ref: React.RefObject<Element>,
  options: IntersectionObserverInit = {},
): boolean {
  const [isIntersecting, setIsIntersecting] = useState(false);

  useEffect(() => {
    const element = ref.current;
    if (!element) return;

    // If priority is set, load immediately
    if (options.rootMargin === "0px" && options.threshold === 0) {
      setIsIntersecting(true);
      return;
    }

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setIsIntersecting(true);
          observer.disconnect();
        }
      },
      {
        rootMargin: "50px",
        threshold: 0.01,
        ...options,
      },
    );

    observer.observe(element);

    return () => {
      observer.disconnect();
    };
  }, [ref, options.rootMargin, options.threshold]);

  return isIntersecting;
}

export function OptimizedImage({
  src,
  alt,
  width,
  height,
  className = "",
  placeholder = "blur",
  blurDataURL,
  sizes = "100vw",
  priority = false,
  quality = 85,
  objectFit = "cover",
  objectPosition = "center",
  fallback,
  onLoad,
  onError,
}: OptimizedImageProps) {
  const [isLoaded, setIsLoaded] = useState(false);
  const [hasError, setHasError] = useState(false);
  const [imageSrc, setImageSrc] = useState<string | null>(null);
  const imgRef = useRef<HTMLDivElement>(null);

  // Check if image should load (lazy loading)
  const shouldLoad = useIntersectionObserver(imgRef, {
    rootMargin: priority ? "0px" : "200px",
    threshold: 0,
  });

  // Generate srcset for responsive images
  const generateSrcSet = useCallback(
    (baseSrc: string): string => {
      // If the src already has query params, append to them
      const url = new URL(baseSrc, window.location.origin);
      const sizes = [320, 640, 960, 1280, 1920];

      return sizes
        .filter((w) => !width || w <= width)
        .map((w) => {
          const srcUrl = new URL(url.toString());
          srcUrl.searchParams.set("w", w.toString());
          srcUrl.searchParams.set("q", quality.toString());
          return `${srcUrl.toString()} ${w}w`;
        })
        .join(", ");
    },
    [quality, width],
  );

  // Handle image load
  const handleLoad = useCallback(() => {
    setIsLoaded(true);
    onLoad?.();
  }, [onLoad]);

  // Handle image error
  const handleError = useCallback(() => {
    setHasError(true);
    if (fallback) {
      setImageSrc(fallback);
    }
    onError?.();
  }, [fallback, onError]);

  // Load image when it should
  useEffect(() => {
    if ((shouldLoad || priority) && !imageSrc) {
      // Add quality parameter if not present
      let finalSrc = src;
      if (!src.includes("q=") && !src.startsWith("data:")) {
        const url = new URL(src, window.location.origin);
        url.searchParams.set("q", quality.toString());
        if (width) url.searchParams.set("w", width.toString());
        finalSrc = url.toString();
      }
      setImageSrc(finalSrc);
    }
  }, [shouldLoad, priority, imageSrc, src, quality, width]);

  // Generate placeholder
  const placeholderSrc =
    blurDataURL || generateBlurPlaceholder(width || 10, height || 10);

  // Object fit styles
  const objectFitStyles: React.CSSProperties = {
    objectFit,
    objectPosition,
  };

  return (
    <div
      ref={imgRef}
      className={`relative overflow-hidden ${className}`}
      style={{
        width: width ? `${width}px` : "100%",
        height: height ? `${height}px` : "auto",
        aspectRatio: width && height ? `${width}/${height}` : undefined,
      }}
    >
      {/* Placeholder */}
      {placeholder !== "none" && !isLoaded && (
        <div
          className={`absolute inset-0 ${
            placeholder === "blur" ? "blur-sm" : ""
          } bg-gray-200 dark:bg-gray-700 animate-pulse`}
          style={{
            backgroundImage:
              placeholder === "blur" ? `url(${placeholderSrc})` : undefined,
            backgroundSize: "cover",
            backgroundPosition: "center",
          }}
          aria-hidden="true"
        />
      )}

      {/* Main Image */}
      {imageSrc && !hasError && (
        <motion.img
          src={imageSrc}
          alt={alt}
          width={width}
          height={height}
          srcSet={generateSrcSet(src)}
          sizes={sizes}
          loading={priority ? "eager" : "lazy"}
          decoding="async"
          onLoad={handleLoad}
          onError={handleError}
          initial={{ opacity: 0 }}
          animate={{ opacity: isLoaded ? 1 : 0 }}
          transition={{ duration: 0.3 }}
          className={`w-full h-full transition-opacity duration-300`}
          style={objectFitStyles}
        />
      )}

      {/* Fallback */}
      {hasError && fallback && (
        <img
          src={fallback}
          alt={alt}
          width={width}
          height={height}
          className="w-full h-full"
          style={objectFitStyles}
        />
      )}

      {/* Error state */}
      {hasError && !fallback && (
        <div
          className="absolute inset-0 flex items-center justify-center bg-gray-200 dark:bg-gray-700"
          role="img"
          aria-label={`Failed to load: ${alt}`}
        >
          <svg
            className="w-12 h-12 text-gray-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={1.5}
              d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
            />
          </svg>
        </div>
      )}
    </div>
  );
}

// Avatar component with optimized image
interface AvatarProps {
  src?: string;
  alt: string;
  size?: "xs" | "sm" | "md" | "lg" | "xl";
  className?: string;
}

const AVATAR_SIZES = {
  xs: 24,
  sm: 32,
  md: 48,
  lg: 64,
  xl: 96,
};

export function OptimizedAvatar({
  src,
  alt,
  size = "md",
  className = "",
}: AvatarProps) {
  const sizePx = AVATAR_SIZES[size];
  const initials = alt
    .split(" ")
    .map((n) => n[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);

  return (
    <div
      className={`relative rounded-full overflow-hidden bg-gray-200 dark:bg-gray-700 ${className}`}
      style={{ width: sizePx, height: sizePx }}
    >
      {src ? (
        <OptimizedImage
          src={src}
          alt={alt}
          width={sizePx}
          height={sizePx}
          objectFit="cover"
          placeholder="none"
          priority={size === "lg" || size === "xl"}
        />
      ) : (
        <div
          className="w-full h-full flex items-center justify-center text-gray-600 dark:text-gray-300 font-medium"
          style={{ fontSize: sizePx * 0.4 }}
          aria-label={alt}
        >
          {initials}
        </div>
      )}
    </div>
  );
}

// Hero image component for large banner images
interface HeroImageProps {
  src: string;
  alt: string;
  height?: string;
  className?: string;
  overlay?: boolean;
  overlayOpacity?: number;
  children?: React.ReactNode;
}

export function HeroImage({
  src,
  alt,
  height = "400px",
  className = "",
  overlay = false,
  overlayOpacity = 0.5,
  children,
}: HeroImageProps) {
  return (
    <div
      className={`relative w-full overflow-hidden ${className}`}
      style={{ height }}
    >
      <OptimizedImage
        src={src}
        alt={alt}
        objectFit="cover"
        objectPosition="center"
        placeholder="blur"
        priority
        className="absolute inset-0"
      />
      {overlay && (
        <div
          className="absolute inset-0 bg-black"
          style={{ opacity: overlayOpacity }}
          aria-hidden="true"
        />
      )}
      {children && (
        <div className="absolute inset-0 flex items-center justify-center">
          {children}
        </div>
      )}
    </div>
  );
}

// Thumbnail grid component
interface ThumbnailGridProps {
  images: Array<{ src: string; alt: string; id?: string }>;
  columns?: 2 | 3 | 4;
  gap?: number;
  className?: string;
  onImageClick?: (index: number) => void;
}

export function ThumbnailGrid({
  images,
  columns = 3,
  gap = 4,
  className = "",
  onImageClick,
}: ThumbnailGridProps) {
  const gridCols = {
    2: "grid-cols-2",
    3: "grid-cols-2 md:grid-cols-3",
    4: "grid-cols-2 md:grid-cols-4",
  };

  return (
    <div className={`grid ${gridCols[columns]} gap-${gap} ${className}`}>
      {images.map((image, index) => (
        <div
          key={image.id || index}
          className="aspect-square cursor-pointer"
          onClick={() => onImageClick?.(index)}
          onKeyDown={(e) => e.key === "Enter" && onImageClick?.(index)}
          tabIndex={onImageClick ? 0 : undefined}
          role={onImageClick ? "button" : undefined}
          aria-label={`View ${image.alt}`}
        >
          <OptimizedImage
            src={image.src}
            alt={image.alt}
            objectFit="cover"
            className="rounded-lg hover:opacity-90 transition-opacity"
          />
        </div>
      ))}
    </div>
  );
}

export default OptimizedImage;
