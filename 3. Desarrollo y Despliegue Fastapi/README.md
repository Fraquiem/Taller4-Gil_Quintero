# FastAPI + S3 + RDS (Taller 4)

Parte del repositorio **[Taller 4 – Gil Quintero](../README.md)** (informe completo en el README de la raíz).

Ejecutar comandos desde esta carpeta.

API construida con FastAPI para:
- subir imágenes por usuario (`POST /images`) a Amazon S3,
- registrar metadata en Amazon RDS (PostgreSQL),
- consultar imagen por usuario y nombre (`GET /images`) y devolver URL prefirmada.

## Estructura

```text
app/
  api/routes/images.py
  services/s3_service.py
  config.py
  database.py
  main.py
  models.py
  schemas.py
Dockerfile
README.md
README_AWS.md
```

## Requisitos

- Python 3.11+ (recomendado 3.12)
- Docker
- PostgreSQL (local o RDS)
- Credenciales AWS configuradas (`aws configure` o variables `AWS_ACCESS_KEY_ID`, etc.)
- Bucket S3 creado

## Variables de entorno

Usa `.env.example` como referencia:

- `APP_NAME`
- `APP_VERSION`
- `AWS_REGION`
- `S3_BUCKET_NAME`
- `PRESIGNED_URL_EXPIRES`
- `DATABASE_URL` (formato SQLAlchemy para PostgreSQL)

Ejemplo:

```bash
export AWS_REGION=us-east-2
export S3_BUCKET_NAME=punto3-emanuel-gil-taller4
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/images_db"
export PRESIGNED_URL_EXPIRES=3600
```

## Ejecutar local (sin Docker)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API disponible en:
- `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`

## Ejecutar con Docker

### 1) Build

```bash
docker build -t fastapi-s3-rds-lambda .
```

### 2) Run (modo FastAPI local en contenedor)

> Este `Dockerfile` está preparado para Lambda (CMD `app.main.handler`), por eso para pruebas HTTP locales se sobreescribe entrypoint.

```bash
docker run --rm --entrypoint python \
  -p 8010:8000 \
  -e AWS_REGION=us-east-2 \
  -e S3_BUCKET_NAME=punto3-emanuel-gil-taller4 \
  -e DATABASE_URL="postgresql+psycopg2://postgres:postgres@host.docker.internal:5432/images_db" \
  fastapi-s3-rds-lambda \
  -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 3) Pruebas rápidas

```bash
curl http://localhost:8010/health
```

## Endpoints

## `POST /images`

Recibe `multipart/form-data`:
- `username`: string
- `file`: archivo PNG/JPG/JPEG

### Validaciones
- Extensiones permitidas: `.png`, `.jpg`, `.jpeg`
- Content-Type permitido: `image/png`, `image/jpeg`
- Si el formato no es válido: `415 Unsupported Media Type`

### Ejemplo

```bash
curl -X POST "http://localhost:8010/images" \
  -F "username=emanuel" \
  -F "file=@/ruta/imagen.jpg;type=image/jpeg"
```

## `GET /images`

Query params:
- `username`
- `image_name`

Respuesta:
- URL prefirmada
- fecha de almacenamiento (`created_at`)

Ejemplo:

```bash
curl "http://localhost:8010/images?username=emanuel&image_name=imagen.jpg"
```

Errores esperados:
- `404 Usuario no existe.`
- `404 Imagen no encontrada para el usuario.`

## Evidencias

Las capturas del despliegue y las pruebas en AWS están en [`../evidencias/`](../evidencias/) y en el informe [`../README.md`](../README.md).
