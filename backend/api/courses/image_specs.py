"""
Image Optimization Specs for E-USAM Platform
Uses django-imagekit to auto-generate WebP versions and responsive images
"""

from imagekit import ImageSpec, register
from imagekit.processors import ResizeToFill, ResizeToFit, Transpose
from imagekit.utils import get_field


class ThumbnailWebP(ImageSpec):
    """
    Course thumbnail - 16:9 ratio, WebP format
    Used for course cards in catalog
    """
    processors = [
        Transpose(),  # Auto-orient based on EXIF
        ResizeToFill(400, 225),  # 16:9 ratio
    ]
    format = 'WEBP'
    options = {
        'quality': 85,
        'method': 4,  # WebP encoding method (0-6, higher = better compression)
    }


class ThumbnailWebPRetina(ImageSpec):
    """
    Course thumbnail @2x for retina displays
    """
    processors = [
        Transpose(),
        ResizeToFill(800, 450),
    ]
    format = 'WEBP'
    options = {
        'quality': 85,
        'method': 4,
    }


class ThumbnailSmall(ImageSpec):
    """
    Small thumbnail for mobile cards
    """
    processors = [
        Transpose(),
        ResizeToFill(200, 113),
    ]
    format = 'WEBP'
    options = {
        'quality': 80,
        'method': 4,
    }


class CoverImageWebP(ImageSpec):
    """
    Course cover image - hero image for course detail page
    """
    processors = [
        Transpose(),
        ResizeToFit(1920, 600),
    ]
    format = 'WEBP'
    options = {
        'quality': 90,
        'method': 4,
    }


class CoverImageMobile(ImageSpec):
    """
    Course cover image for mobile
    """
    processors = [
        Transpose(),
        ResizeToFit(768, 400),
    ]
    format = 'WEBP'
    options = {
        'quality': 85,
        'method': 4,
    }


class CertificateBackgroundWebP(ImageSpec):
    """
    Certificate background image optimization
    """
    processors = [
        Transpose(),
        ResizeToFit(1920, 1080),
    ]
    format = 'WEBP'
    options = {
        'quality': 95,
        'method': 4,
    }


class AvatarThumbnail(ImageSpec):
    """
    User avatar thumbnail
    """
    processors = [
        Transpose(),
        ResizeToFill(150, 150),
    ]
    format = 'WEBP'
    options = {
        'quality': 85,
        'method': 4,
    }


class AvatarSmall(ImageSpec):
    """
    User avatar small (for comments, leaderboard)
    """
    processors = [
        Transpose(),
        ResizeToFill(48, 48),
    ]
    format = 'WEBP'
    options = {
        'quality': 80,
        'method': 4,
    }


# Register generators for use in templates
register.generator('courses:thumbnail', ThumbnailWebP)
register.generator('courses:thumbnail_retina', ThumbnailWebPRetina)
register.generator('courses:thumbnail_small', ThumbnailSmall)
register.generator('courses:cover', CoverImageWebP)
register.generator('courses:cover_mobile', CoverImageMobile)
register.generator('certificates:background', CertificateBackgroundWebP)
register.generator('users:avatar', AvatarThumbnail)
register.generator('users:avatar_small', AvatarSmall)