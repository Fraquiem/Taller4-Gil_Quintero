from pathlib import Path

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import ImageRecord
from app.schemas import GetImageResponse, UploadImageResponse
from app.services.s3_service import (
    ALLOWED_CONTENT_TYPES,
    ALLOWED_EXTENSIONS,
    build_presigned_url,
    build_s3_key,
    sanitize_path_fragment,
    upload_bytes_to_s3,
)

router = APIRouter(prefix="/images", tags=["images"])


@router.post(
    "",
    response_model=UploadImageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_image(
    username: str = Form(..., min_length=1),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> UploadImageResponse:
    if not settings.s3_bucket_name:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="La variable S3_BUCKET_NAME no está configurada.",
        )

    filename = file.filename or ""
    extension = Path(filename).suffix.lower()
    content_type = (file.content_type or "").lower()

    if extension not in ALLOWED_EXTENSIONS or content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Formato inválido. Solo se permiten PNG, JPG o JPEG.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo recibido está vacío.",
        )

    safe_filename = sanitize_path_fragment(filename)
    s3_key = build_s3_key(username=username, filename=safe_filename)

    try:
        upload_bytes_to_s3(file_bytes=file_bytes, content_type=content_type, s3_key=s3_key)
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code", "ClientError")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al subir a S3 ({error_code}). Revisa IAM del rol Lambda y S3_BUCKET_NAME.",
        ) from exc
    except BotoCoreError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo conectar a S3. Si Lambda está en VPC, agrega NAT Gateway o VPC endpoint para S3.",
        ) from exc

    try:
        image_record = ImageRecord(
            username=username.strip(),
            image_name=safe_filename,
            s3_key=s3_key,
        )
        db.add(image_record)
        db.commit()
        db.refresh(image_record)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al guardar en RDS. Revisa DATABASE_URL, VPC y security groups.",
        ) from exc

    return UploadImageResponse(
        id=image_record.id,
        username=image_record.username,
        image_name=image_record.image_name,
        s3_key=image_record.s3_key,
        created_at=image_record.created_at,
    )


@router.get("", response_model=GetImageResponse)
def get_image(
    username: str = Query(..., min_length=1),
    image_name: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
) -> GetImageResponse:
    username_clean = username.strip()
    image_name_clean = sanitize_path_fragment(image_name)

    user_exists = db.scalar(
        select(ImageRecord.id).where(ImageRecord.username == username_clean).limit(1)
    )
    if not user_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no existe.",
        )

    image_record = db.scalar(
        select(ImageRecord).where(
            ImageRecord.username == username_clean,
            ImageRecord.image_name == image_name_clean,
        )
    )
    if not image_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Imagen no encontrada para el usuario.",
        )

    try:
        image_url = build_presigned_url(image_record.s3_key)
    except (ClientError, BotoCoreError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al generar URL prefirmada de S3. Revisa permisos s3:GetObject.",
        ) from exc

    return GetImageResponse(
        username=image_record.username,
        image_name=image_record.image_name,
        image_url=image_url,
        created_at=image_record.created_at,
    )
