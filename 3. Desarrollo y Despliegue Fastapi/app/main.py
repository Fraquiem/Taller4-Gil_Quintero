from fastapi import FastAPI
from mangum import Mangum

from app.api.routes.images import router as images_router
from app.config import settings
from app.database import Base, engine

app = FastAPI(title=settings.app_name, version=settings.app_version)
app.include_router(images_router)


@app.on_event("startup")
def init_database() -> None:
    """Crea tablas si no existen. No bloquea el arranque si la DB no está disponible."""
    try:
        Base.metadata.create_all(bind=engine)
    except Exception:
        # En Lambda, /health debe responder aunque RDS falle temporalmente (VPC, SG, etc.)
        pass


@app.get("/health", tags=["health"])
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


handler = Mangum(app)
