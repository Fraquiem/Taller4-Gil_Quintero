import os
from dataclasses import dataclass


@dataclass
class Settings:
    app_name: str = os.getenv("APP_NAME", "Image Storage API")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    aws_region: str = os.getenv("AWS_REGION", "us-east-2")
    s3_bucket_name: str = os.getenv("S3_BUCKET_NAME", "")
    presigned_url_expires: int = int(os.getenv("PRESIGNED_URL_EXPIRES", "3600"))
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:postgres@localhost:5432/images_db",
    )


settings = Settings()
