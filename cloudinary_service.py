import os
import logging
import asyncio
from typing import Optional

logger = logging.getLogger(__name__)


def _configure_cloudinary():
    import cloudinary
    cloudinary.config(
        cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
        api_key=os.getenv("CLOUDINARY_API_KEY"),
        api_secret=os.getenv("CLOUDINARY_API_SECRET"),
        secure=True
    )


class CloudinaryService:
    """Handle image and design file uploads to Cloudinary."""

    def __init__(self):
        _configure_cloudinary()

    async def upload_image(self, image_path: str, folder: str = "r10bot") -> Optional[str]:
        """
        Upload an image file to Cloudinary.
        Returns the secure URL or None on failure.
        """
        try:
            import cloudinary.uploader
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: cloudinary.uploader.upload(
                    image_path,
                    folder=folder,
                    resource_type="image"
                )
            )
            return result.get("secure_url")
        except Exception as e:
            logger.error(f"Cloudinary upload failed: {e}")
            return None

    async def upload_from_url(self, url: str, folder: str = "r10bot") -> Optional[str]:
        """Upload an image from a URL to Cloudinary."""
        try:
            import cloudinary.uploader
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: cloudinary.uploader.upload(
                    url,
                    folder=folder,
                    resource_type="image"
                )
            )
            return result.get("secure_url")
        except Exception as e:
            logger.error(f"Cloudinary URL upload failed: {e}")
            return None

    async def upload_bytes(self, image_bytes: bytes, filename: str, folder: str = "r10bot") -> Optional[str]:
        """Upload image bytes to Cloudinary."""
        try:
            import cloudinary.uploader
            import io
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: cloudinary.uploader.upload(
                    io.BytesIO(image_bytes),
                    folder=folder,
                    public_id=filename,
                    resource_type="image"
                )
            )
            return result.get("secure_url")
        except Exception as e:
            logger.error(f"Cloudinary bytes upload failed: {e}")
            return None

    async def list_images(self, folder: str = "r10bot") -> list:
        """List images in a Cloudinary folder."""
        try:
            import cloudinary.api
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: cloudinary.api.resources(
                    type="upload",
                    prefix=folder,
                    max_results=20
                )
            )
            return [r["secure_url"] for r in result.get("resources", [])]
        except Exception as e:
            logger.error(f"Cloudinary list failed: {e}")
            return []

    async def delete_image(self, public_id: str) -> bool:
        """Delete an image from Cloudinary."""
        try:
            import cloudinary.uploader
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: cloudinary.uploader.destroy(public_id)
            )
            return True
        except Exception as e:
            logger.error(f"Cloudinary delete failed: {e}")
            return False
