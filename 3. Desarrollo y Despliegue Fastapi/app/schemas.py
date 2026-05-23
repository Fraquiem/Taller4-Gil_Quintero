from datetime import datetime

from pydantic import BaseModel, Field


class UploadImageResponse(BaseModel):
    id: int
    username: str
    image_name: str
    s3_key: str
    created_at: datetime


class GetImageResponse(BaseModel):
    username: str
    image_name: str
    image_url: str
    created_at: datetime


class ErrorResponse(BaseModel):
    detail: str = Field(..., examples=["Imagen no encontrada para el usuario."])
