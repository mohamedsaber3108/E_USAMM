"""
Image optimization service for handling image uploads and processing.
Provides automatic resizing, WebP conversion, and thumbnail generation.
"""

import io
import os
from pathlib import Path
from typing import Optional, Tuple, List
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.conf import settings
from PIL import Image

# Try to import pillow-heif for HEIC support
try:
    from pillow_heif import register_heif_opener

    register_heif_opener()
    HEIC_SUPPORT = True
except ImportError:
    HEIC_SUPPORT = False


class ImageService:
    """
    Service for optimizing and processing images.

    Features:
    - Auto-resize uploaded images
    - Convert to WebP format
    - Generate thumbnails
    - Strip EXIF metadata for privacy
    - Optimize file size
    """

    # Image size presets
    SIZE_PRESETS = {
        "thumbnail": (150, 150),
        "small": (320, 240),
        "medium": (640, 480),
        "large": (1280, 960),
        "hero": (1920, 1080),
        "avatar": (200, 200),
        "certificate": (1200, 850),
    }

    # Allowed image formats
    ALLOWED_FORMATS = ["JPEG", "PNG", "GIF", "WEBP", "BMP"]

    # Maximum file size (10MB)
    MAX_FILE_SIZE = 10 * 1024 * 1024

    # Quality settings
    WEBP_QUALITY = 85
    JPEG_QUALITY = 85

    def __init__(self, storage=None):
        self.storage = storage or default_storage

    def process_upload(
        self,
        image_file,
        preset: str = "medium",
        convert_to_webp: bool = True,
        generate_thumbnails: bool = True,
        strip_metadata: bool = True,
    ) -> dict:
        """
        Process an uploaded image file.

        Args:
            image_file: The uploaded image file
            preset: Size preset to use
            convert_to_webp: Whether to convert to WebP format
            generate_thumbnails: Whether to generate thumbnails
            strip_metadata: Whether to strip EXIF metadata

        Returns:
            Dictionary with paths to processed images
        """
        # Validate the image
        self._validate_image(image_file)

        # Open the image
        img = Image.open(image_file)

        # Get original format
        original_format = img.format or "JPEG"

        # Convert RGBA to RGB if saving as JPEG
        if img.mode == "RGBA" and (not convert_to_webp or original_format == "JPEG"):
            # Create white background
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background

        # Get target size
        target_size = self.SIZE_PRESETS.get(preset, self.SIZE_PRESETS["medium"])

        # Resize the image
        img = self._resize_image(img, target_size)

        # Strip metadata if requested
        if strip_metadata:
            img = self._strip_metadata(img)

        # Determine output format
        output_format = "WEBP" if convert_to_webp else original_format
        if output_format == "JPEG":
            output_format = "JPEG"

        # Generate base filename
        base_name = Path(image_file.name).stem
        base_name = self._sanitize_filename(base_name)

        # Save main image
        main_path = self._save_image(
            img, f"{base_name}.{output_format.lower()}", output_format
        )

        result = {
            "original": image_file.name,
            "main": main_path,
            "format": output_format.lower(),
            "width": img.width,
            "height": img.height,
        }

        # Generate thumbnails if requested
        if generate_thumbnails:
            result["thumbnails"] = self._generate_thumbnails(
                img, base_name, output_format
            )

        return result

    def _validate_image(self, image_file) -> None:
        """Validate the uploaded image file."""
        # Check file size
        if hasattr(image_file, "size"):
            if image_file.size > self.MAX_FILE_SIZE:
                raise ValueError(
                    f"Image file too large. Maximum size is {self.MAX_FILE_SIZE // (1024*1024)}MB"
                )

        # Try to open and verify it's an image
        try:
            img = Image.open(image_file)
            img.verify()
            # Re-open after verify (verify closes the file)
            image_file.seek(0)
        except Exception as e:
            raise ValueError(f"Invalid image file: {str(e)}")

    def _resize_image(
        self,
        img: Image.Image,
        target_size: Tuple[int, int],
        maintain_aspect_ratio: bool = True,
    ) -> Image.Image:
        """Resize an image to the target size."""
        if maintain_aspect_ratio:
            # Calculate aspect ratio
            aspect_ratio = img.width / img.height
            target_aspect = target_size[0] / target_size[1]

            if aspect_ratio > target_aspect:
                # Image is wider than target
                new_width = target_size[0]
                new_height = int(target_size[0] / aspect_ratio)
            else:
                # Image is taller than target
                new_height = target_size[1]
                new_width = int(target_size[1] * aspect_ratio)

            # Only resize if the image is larger than target
            if img.width > new_width or img.height > new_height:
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        else:
            # Crop to exact size
            img = self._crop_to_size(img, target_size)

        return img

    def _crop_to_size(
        self, img: Image.Image, target_size: Tuple[int, int]
    ) -> Image.Image:
        """Crop an image to the exact target size (center crop)."""
        # Calculate crop dimensions
        aspect_ratio = img.width / img.height
        target_aspect = target_size[0] / target_size[1]

        if aspect_ratio > target_aspect:
            # Image is wider, crop width
            new_width = int(img.height * target_aspect)
            left = (img.width - new_width) // 2
            img = img.crop((left, 0, left + new_width, img.height))
        else:
            # Image is taller, crop height
            new_height = int(img.width / target_aspect)
            top = (img.height - new_height) // 2
            img = img.crop((0, top, img.width, top + new_height))

        return img.resize(target_size, Image.Resampling.LANCZOS)

    def _strip_metadata(self, img: Image.Image) -> Image.Image:
        """Strip EXIF metadata from image."""
        # Create a new image without metadata
        data = list(img.getdata())
        new_img = Image.new(img.mode, img.size)
        new_img.putdata(data)
        return new_img

    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for safe storage."""
        # Remove extension if present
        filename = Path(filename).stem
        # Replace spaces and special characters
        filename = "".join(c if c.isalnum() or c in "-_" else "_" for c in filename)
        # Limit length
        return filename[:100]

    def _save_image(
        self, img: Image.Image, filename: str, format: str, path: Optional[str] = None
    ) -> str:
        """Save an image to storage."""
        # Prepare image data
        buffer = io.BytesIO()

        save_kwargs = {
            "format": format,
            "optimize": True,
        }

        if format == "WEBP":
            save_kwargs["quality"] = self.WEBP_QUALITY
            save_kwargs["method"] = 4  # Good balance of speed/compression
        elif format == "JPEG":
            save_kwargs["quality"] = self.JPEG_QUALITY
            save_kwargs["progressive"] = True
        elif format == "PNG":
            save_kwargs["optimize"] = True

        img.save(buffer, **save_kwargs)
        buffer.seek(0)

        # Generate storage path
        if path:
            full_path = path
        else:
            upload_dir = getattr(settings, "IMAGE_UPLOAD_DIR", "uploads/images")
            full_path = f"{upload_dir}/{filename}"

        # Save to storage
        saved_path = self.storage.save(full_path, ContentFile(buffer.read()))

        return saved_path

    def _generate_thumbnails(
        self, img: Image.Image, base_name: str, format: str
    ) -> dict:
        """Generate thumbnails of various sizes."""
        thumbnails = {}
        thumbnail_sizes = ["thumbnail", "small"]

        for size_name in thumbnail_sizes:
            size = self.SIZE_PRESETS[size_name]

            # Create a copy and resize
            thumb = img.copy()
            thumb = self._resize_image(thumb, size)

            # Save thumbnail
            thumb_filename = f"{base_name}_{size_name}.{format.lower()}"
            thumb_path = self._save_image(thumb, thumb_filename, format)

            thumbnails[size_name] = {
                "path": thumb_path,
                "width": thumb.width,
                "height": thumb.height,
            }

        return thumbnails

    def create_responsive_images(
        self,
        image_file,
        sizes: Optional[List[str]] = None,
        convert_to_webp: bool = True,
    ) -> dict:
        """
        Create responsive images for srcset.

        Args:
            image_file: The uploaded image file
            sizes: List of size presets to generate
            convert_to_webp: Whether to convert to WebP

        Returns:
            Dictionary with paths to all responsive images
        """
        if sizes is None:
            sizes = ["small", "medium", "large"]

        # Validate and open
        self._validate_image(image_file)
        img = Image.open(image_file)

        # Handle RGBA
        if img.mode == "RGBA":
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background

        # Strip metadata
        img = self._strip_metadata(img)

        base_name = self._sanitize_filename(Path(image_file.name).stem)
        output_format = "WEBP" if convert_to_webp else "JPEG"

        result = {"format": output_format.lower(), "sizes": {}}

        for size_name in sizes:
            if size_name not in self.SIZE_PRESETS:
                continue

            size = self.SIZE_PRESETS[size_name]

            # Create resized copy
            resized = img.copy()
            resized = self._resize_image(resized, size)

            # Save
            filename = f"{base_name}_{size_name}.{output_format.lower()}"
            path = self._save_image(resized, filename, output_format)

            result["sizes"][size_name] = {
                "path": path,
                "width": resized.width,
                "height": resized.height,
                "descriptor": f"{resized.width}w",
            }

        return result

    def get_image_info(self, image_file) -> dict:
        """Get information about an image file."""
        self._validate_image(image_file)
        img = Image.open(image_file)

        return {
            "width": img.width,
            "height": img.height,
            "format": img.format,
            "mode": img.mode,
            "size_bytes": image_file.size if hasattr(image_file, "size") else None,
        }

    def optimize_existing(self, image_path: str, convert_to_webp: bool = True) -> dict:
        """
        Optimize an existing image file.

        Args:
            image_path: Path to the existing image
            convert_to_webp: Whether to convert to WebP

        Returns:
            Dictionary with paths to optimized images
        """
        # Open the existing file
        with self.storage.open(image_path, "rb") as f:
            img = Image.open(f)
            img.load()

        # Get original info
        original_size = img.size
        original_format = img.format or "JPEG"

        # Handle RGBA
        if img.mode == "RGBA" and not convert_to_webp:
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background

        # Strip metadata
        img = self._strip_metadata(img)

        # Determine output format
        output_format = "WEBP" if convert_to_webp else original_format

        # Generate new filename
        base_name = self._sanitize_filename(Path(image_path).stem)
        new_filename = f"{base_name}_optimized.{output_format.lower()}"

        # Save optimized
        new_path = self._save_image(img, new_filename, output_format)

        return {
            "original_path": image_path,
            "optimized_path": new_path,
            "format": output_format.lower(),
            "width": img.width,
            "height": img.height,
        }


# Singleton instance
_image_service = None


def get_image_service() -> ImageService:
    """Get the image service singleton."""
    global _image_service
    if _image_service is None:
        _image_service = ImageService()
    return _image_service


# Convenience functions
def process_upload(image_file, **kwargs) -> dict:
    """Process an uploaded image."""
    return get_image_service().process_upload(image_file, **kwargs)


def create_responsive_images(image_file, **kwargs) -> dict:
    """Create responsive images for srcset."""
    return get_image_service().create_responsive_images(image_file, **kwargs)


def optimize_image(image_path: str, **kwargs) -> dict:
    """Optimize an existing image."""
    return get_image_service().optimize_existing(image_path, **kwargs)
