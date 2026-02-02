"""S3 storage adapter."""
from typing import Optional

import boto3
from botocore.exceptions import ClientError

from app.config import get_settings
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class S3Adapter:
    """AWS S3 storage adapter."""

    def __init__(self):
        self._client = None

    @property
    def client(self):
        """Get S3 client (lazy initialization)."""
        if self._client is None:
            if not settings.aws_access_key_id:
                logger.warning("AWS credentials not configured")
                return None

            self._client = boto3.client(
                "s3",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region,
            )
        return self._client

    async def upload_file(
        self,
        file_content: bytes,
        key: str,
        content_type: str = "application/octet-stream",
    ) -> Optional[str]:
        """Upload file to S3 and return URL."""
        if not self.client:
            return None

        try:
            self.client.put_object(
                Bucket=settings.s3_bucket_name,
                Key=key,
                Body=file_content,
                ContentType=content_type,
            )

            # Return CloudFront or S3 URL
            return f"https://{settings.s3_bucket_name}.s3.{settings.aws_region}.amazonaws.com/{key}"

        except ClientError as e:
            logger.error("S3 upload error", key=key, error=str(e))
            return None

    async def download_file(self, key: str) -> Optional[bytes]:
        """Download file from S3."""
        if not self.client:
            return None

        try:
            response = self.client.get_object(
                Bucket=settings.s3_bucket_name,
                Key=key,
            )
            return response["Body"].read()

        except ClientError as e:
            logger.error("S3 download error", key=key, error=str(e))
            return None

    async def delete_file(self, key: str) -> bool:
        """Delete file from S3."""
        if not self.client:
            return False

        try:
            self.client.delete_object(
                Bucket=settings.s3_bucket_name,
                Key=key,
            )
            return True

        except ClientError as e:
            logger.error("S3 delete error", key=key, error=str(e))
            return False

    async def generate_presigned_url(
        self,
        key: str,
        expiration: int = 3600,
    ) -> Optional[str]:
        """Generate presigned URL for private file access."""
        if not self.client:
            return None

        try:
            url = self.client.generate_presigned_url(
                "get_object",
                Params={"Bucket": settings.s3_bucket_name, "Key": key},
                ExpiresIn=expiration,
            )
            return url

        except ClientError as e:
            logger.error("Presigned URL error", key=key, error=str(e))
            return None


# Singleton instance
s3_storage = S3Adapter()
