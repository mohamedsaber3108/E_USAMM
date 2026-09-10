"""
Image Optimization Service for E-USAM Platform
Handles image resizing, thumbnail generation, and WebP conversion
"""

import os
from io import BytesIO
from PIL import Image
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.conf import settings

# Image size presets for different use cases
IMAGE_SIZES = {
    "thumbnail": (400, 225),  # 16:9 ratio, small
    "medium": (800, 450),  # 16:9 ratio, medium
    "large": (1200, 675),  # 16:9 ratio, large
    "card": (320, 180),  # Card thumbnail
    "avatar": (200, 200),  # Square avatar
    "cover": (1920, 1080),  # Hero/cover image
    "certificate": (1920, 1080),  # Certificate background
}

# Quality settings
WEBP_QUALITY = 85
JPEG_QUALITY = 85
THUMBNAIL_QUALITY = 80


def optimize_image(
    image_file,
    max_width=1200,
    max_height=675,
    quality=WEBP_QUALITY,
    format="WEBP",
    force_aspect_ratio=True,
):
    """
    Optimize an uploaded image:
    - Resize to max dimensions while maintaining aspect ratio
    - Convert to WebP format for better compression
    - Strip EXIF data for privacy and size

    Args:
        image_file: Django UploadedFile or ImageField
        max_width: Maximum width in pixels
        max_height: Maximum height in pixels
        quality: Compression quality (1-100)
        format: Output format ('WEBP', 'JPEG', 'PNG')
        force_aspect_ratio: If True, crop to exact dimensions

    Returns:
        ContentFile with optimized image
    """
    try:
        # Open the image
        if hasattr(image_file, "open"):
            img = Image.open(image_file)
        else:
            img = Image.open(image_file)

        # Convert RGBA to RGB if saving as JPEG
        if format == "JPEG" and img.mode in ("RGBA", "LA", "P"):
            # Create white background
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            background.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
            img = background
        elif img.mode not in ("RGB", "RGBA", "L"):
            img = img.convert("RGB")

        # Calculate new dimensions maintaining aspect ratio
        original_width, original_height = img.size

        if force_aspect_ratio:
            # Calculate target aspect ratio
            target_ratio = max_width / max_height
            original_ratio = original_width / original_height

            if original_ratio > target_ratio:
                # Image is wider - crop the sides
                new_width = int(original_height * target_ratio)
                left = (original_width - new_width) // 2
                img = img.crop((left, 0, left + new_width, original_height))
            elif original_ratio < target_ratio:
                # Image is taller - crop top/bottom
                new_height = int(original_width / target_ratio)
                top = (original_height - new_height) // 2
                img = img.crop((0, top, original_width, top + new_height))

        # Resize if needed
        if img.size[0] > max_width or img.size[1] > max_height:
            img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)

        # Save to buffer
        buffer = BytesIO()

        if format == "WEBP":
            img.save(buffer, format="WEBP", quality=quality, method=6)
        elif format == "JPEG":
            img.save(buffer, format="JPEG", quality=quality, optimize=True)
        else:
            img.save(buffer, format=format, optimize=True)

        buffer.seek(0)

        # Generate filename
        original_name = getattr(image_file, "name", "image")
        if "." in original_name:
            base_name = original_name.rsplit(".", 1)[0]
        else:
            base_name = original_name

        new_name = f"{base_name}.{format.lower()}"

        return ContentFile(buffer.read(), name=new_name)

    except Exception as e:
        print(f"Error optimizing image: {e}")
        return image_file


def generate_thumbnails(image_file, sizes=None, base_path=None):
    """
    Generate multiple thumbnail sizes from an image

    Args:
        image_file: Source image
        sizes: List of size names from IMAGE_SIZES
        base_path: Base path for saving thumbnails

    Returns:
        Dict of size_name -> ContentFile
    """
    if sizes is None:
        sizes = ["thumbnail", "medium"]

    thumbnails = {}

    try:
        # Open source image once
        if hasattr(image_file, "open"):
            img = Image.open(image_file)
        else:
            img = Image.open(image_file)

        # Convert to RGB if needed
        if img.mode not in ("RGB", "RGBA", "L"):
            img = img.convert("RGB")

        for size_name in sizes:
            if size_name not in IMAGE_SIZES:
                continue

            max_width, max_height = IMAGE_SIZES[size_name]

            # Create a copy for each thumbnail
            thumb_img = img.copy()

            # Calculate resize dimensions maintaining aspect ratio
            original_width, original_height = thumb_img.size
            target_ratio = max_width / max_height
            original_ratio = original_width / original_height

            if original_ratio > target_ratio:
                # Image is wider - crop the sides
                new_width = int(original_height * target_ratio)
                left = (original_width - new_width) // 2
                thumb_img = thumb_img.crop((left, 0, left + new_width, original_height))
            elif original_ratio < target_ratio:
                # Image is taller - crop top/bottom
                new_height = int(original_width / target_ratio)
                top = (original_height - new_height) // 2
                thumb_img = thumb_img.crop((0, top, original_width, top + new_height))

            # Resize
            thumb_img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)

            # Convert to RGB for WebP
            if thumb_img.mode == "RGBA":
                # Keep transparency for WebP
                pass
            elif thumb_img.mode != "RGB":
                thumb_img = thumb_img.convert("RGB")

            # Save as WebP
            buffer = BytesIO()
            thumb_img.save(buffer, format="WEBP", quality=THUMBNAIL_QUALITY, method=6)
            buffer.seek(0)

            # Generate filename
            original_name = getattr(image_file, "name", "image")
            if "." in original_name:
                base_name = original_name.rsplit(".", 1)[0]
            else:
                base_name = original_name

            if base_path:
                new_name = f"{base_path}/{size_name}.webp"
            else:
                new_name = f"{base_name}_{size_name}.webp"

            thumbnails[size_name] = ContentFile(buffer.read(), name=new_name)

        return thumbnails

    except Exception as e:
        print(f"Error generating thumbnails: {e}")
        return {}


def get_image_variants(image_field, sizes=None):
    """
    Get URLs for different image variants (for responsive images)

    Args:
        image_field: Django ImageField instance
        sizes: List of size names

    Returns:
        Dict of size_name -> URL
    """
    if sizes is None:
        sizes = ["thumbnail", "medium", "large"]

    variants = {}

    if not image_field:
        return variants

    # Get base URL and path
    try:
        base_url = image_field.url
        base_path = image_field.name

        # Check for existing WebP variants
        for size_name in sizes:
            if size_name in IMAGE_SIZES:
                # Try WebP variant first
                webp_path = base_path.rsplit(".", 1)[0] + f"_{size_name}.webp"
                # For now, just return the original URL
                # In production, you'd check if the variant exists
                variants[size_name] = base_url
    except Exception:
        pass  # URL construction is non-critical; return whatever variants were built

    return variants


class ImageProcessor:
    """
    Class-based image processor for more complex operations
    """

    def __init__(self, image_file):
        self.image_file = image_file
        self.image = None
        self._load_image()

    def _load_image(self):
        """Load image into memory"""
        try:
            if hasattr(self.image_file, "open"):
                self.image = Image.open(self.image_file)
            else:
                self.image = Image.open(self.image_file)
        except Exception as e:
            raise ValueError(f"Could not load image: {e}")

    def resize(self, width, height, maintain_aspect=True):
        """Resize the image"""
        if maintain_aspect:
            self.image.thumbnail((width, height), Image.Resampling.LANCZOS)
        else:
            self.image = self.image.resize((width, height), Image.Resampling.LANCZOS)
        return self

    def crop_center(self, width, height):
        """Crop from center of image"""
        original_width, original_height = self.image.size
        left = (original_width - width) // 2
        top = (original_height - height) // 2
        right = left + width
        bottom = top + height
        self.image = self.image.crop((left, top, right, bottom))
        return self

    def convert_to_webp(self, quality=WEBP_QUALITY):
        """Convert to WebP format"""
        if self.image.mode == "RGBA":
            pass  # WebP supports transparency
        elif self.image.mode != "RGB":
            self.image = self.image.convert("RGB")
        return self

    def save(self, format="WEBP", quality=WEBP_QUALITY):
        """Save and return ContentFile"""
        buffer = BytesIO()

        if format == "WEBP":
            self.image.save(buffer, format="WEBP", quality=quality, method=6)
        elif format == "JPEG":
            if self.image.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", self.image.size, (255, 255, 255))
                if self.image.mode == "P":
                    self.image = self.image.convert("RGBA")
                background.paste(
                    self.image,
                    mask=self.image.split()[-1] if self.image.mode == "RGBA" else None,
                )
                self.image = background
            self.image.save(buffer, format="JPEG", quality=quality, optimize=True)
        else:
            self.image.save(buffer, format=format, optimize=True)

        buffer.seek(0)

        original_name = getattr(self.image_file, "name", "image")
        if "." in original_name:
            base_name = original_name.rsplit(".", 1)[0]
        else:
            base_name = original_name

        return ContentFile(buffer.read(), name=f"{base_name}.{format.lower()}")


def process_course_thumbnail(image_file):
    """Process course thumbnail image"""
    return optimize_image(
        image_file, max_width=1200, max_height=675, quality=WEBP_QUALITY, format="WEBP"
    )


def process_course_cover(image_file):
    """Process course cover/hero image"""
    return optimize_image(
        image_file, max_width=1920, max_height=1080, quality=WEBP_QUALITY, format="WEBP"
    )


def process_avatar(image_file):
    """Process user avatar image"""
    return optimize_image(
        image_file,
        max_width=200,
        max_height=200,
        quality=WEBP_QUALITY,
        format="WEBP",
        force_aspect_ratio=True,
    )


def process_certificate_background(image_file):
    """Process certificate template background"""
    return optimize_image(
        image_file,
        max_width=1920,
        max_height=1080,
        quality=95,  # Higher quality for certificates
        format="WEBP",
    )
