# Documentación del despliegue en AWS (punto 3)

Complemento técnico del informe en [`README.md`](../README.md). Describe la infraestructura y parámetros utilizados para la API en Lambda.

**Región:** `us-east-2` (US East – Ohio)

| Recurso | Identificador |
|---------|----------------|
| Bucket S3 | `punto3-emanuel-gil-taller4` |
| RDS PostgreSQL | `database-punto3` |
| ECR / Lambda | `fastapi-s3-rds-lambda` |
| Function URL | `https://pe45amuxcermy763qvu4dqwkya0sxokq.lambda-url.us-east-2.on.aws/` |

---

## S3

Bucket creado en `us-east-2` para almacenar imágenes con prefijo `users/{username}/`.

Evidencia: [`../evidencias/punto3/20260521145210.png`](../evidencias/punto3/20260521145210.png)

---

## RDS PostgreSQL

- Motor: PostgreSQL.
- Instancia: `database-punto3`.
- Tabla `image_records`: `id`, `username`, `image_name`, `s3_key`, `created_at`.

Evidencias: [`../evidencias/punto3/20260521220926.png`](../evidencias/punto3/20260521220926.png), [`20260521231921.png`](../evidencias/punto3/20260521231921.png).

La variable `DATABASE_URL` en Lambda usa el formato:

```text
postgresql+psycopg2://usuario:clave@endpoint:5432/postgres
```

(Las credenciales se configuran solo en la consola de Lambda, no en el repositorio.)

---

## ECR y contenedor Docker

- Imagen construida con el `Dockerfile` del proyecto (Python 3.12, FastAPI, Mangum).
- Repositorio ECR: `fastapi-s3-rds-lambda`, tag `latest`.
- Handler de la imagen: `app.main.handler`.

Comandos de referencia:

```bash
docker build -t fastapi-s3-rds-lambda .
aws ecr get-login-password --region us-east-2 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-2.amazonaws.com
docker tag fastapi-s3-rds-lambda:latest <ACCOUNT_ID>.dkr.ecr.us-east-2.amazonaws.com/fastapi-s3-rds-lambda:latest
docker push <ACCOUNT_ID>.dkr.ecr.us-east-2.amazonaws.com/fastapi-s3-rds-lambda:latest
```

---

## Lambda

| Parámetro | Valor |
|-----------|--------|
| Tipo | Imagen de contenedor (ECR) |
| Timeout | 60 s |
| Memoria | 512 MB |
| Auth Function URL | `NONE` (pública) |

**Variables de entorno:**

| Variable | Descripción |
|----------|-------------|
| `S3_BUCKET_NAME` | `punto3-emanuel-gil-taller4` |
| `DATABASE_URL` | Conexión SQLAlchemy a RDS |
| `PRESIGNED_URL_EXPIRES` | `3600` |

No se define `AWS_REGION` manualmente; Lambda inyecta la región automáticamente.

**Rol IAM:**

- `AWSLambdaBasicExecutionRole` (CloudWatch Logs).
- Política inline S3: `ListBucket` sobre el bucket; `GetObject` y `PutObject` sobre `arn:aws:s3:::punto3-emanuel-gil-taller4/*`.

**Conectividad:** la función accede a RDS y a S3 según la configuración de red de la cuenta (VPC/security groups o acceso público a RDS, según el diseño aplicado).

---

## Pruebas de la API desplegada

```bash
export FUNCTION_URL="https://pe45amuxcermy763qvu4dqwkya0sxokq.lambda-url.us-east-2.on.aws/"

curl -4 -sS "${FUNCTION_URL}health"

curl -4 -sS -w "\nHTTP %{http_code}\n" -X POST "${FUNCTION_URL}images" \
  -F "username=emanuel" \
  -F "file=@../arch-linux.png;type=image/png"

curl -4 -sS "${FUNCTION_URL}images?username=emanuel&image_name=arch-linux.png"
```

Evidencias de respuesta exitosa: [`../evidencias/punto3/20260522185845.png`](../evidencias/punto3/20260522185845.png) (POST 201) y [`20260522185848.png`](../evidencias/punto3/20260522185848.png) (datos en RDS).
