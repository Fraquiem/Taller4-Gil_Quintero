from datetime import UTC, datetime
import re
from uuid import uuid4

import boto3

from app.config import settings

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg"}
ALLOWED_CONTENT_TYPES = {"image/png", "image/jpeg"}


def sanitize_path_fragment(value: str) -> str:
    sanitized = re.sub(r"[^a-zA-Z0-9._-]+", "_", value.strip())
    return sanitized.strip("._") or "unknown"


def get_s3_client():
    return boto3.client("s3", region_name=settings.aws_region)


def build_s3_key(username: str, filename: str) -> str:
    safe_username = sanitize_path_fragment(username)
    safe_filename = sanitize_path_fragment(filename)
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    random_suffix = uuid4().hex[:8]
    return f"users/{safe_username}/{timestamp}_{random_suffix}_{safe_filename}"


def upload_bytes_to_s3(file_bytes: bytes, content_type: str, s3_key: str) -> None:
    s3_client = get_s3_client()
    s3_client.put_object(
        Bucket=settings.s3_bucket_name,
        Key=s3_key,
        Body=file_bytes,
        ContentType=content_type,
    )


def build_presigned_url(s3_key: str) -> str:
    s3_client = get_s3_client()
    return s3_client.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": settings.s3_bucket_name, "Key": s3_key},
        ExpiresIn=settings.presigned_url_expires,
    )
