# Sistemas Operativos – Taller 4 – Gil Quintero

Informe de entrega del taller. El desarrollo del **punto 3** (API FastAPI, Docker, ECR y Lambda) se encuentra en [`3. Desarrollo y Despliegue Fastapi/`](3.%20Desarrollo%20y%20Despliegue%20Fastapi/).

| Recurso | Ubicación |
|---------|-----------|
| API FastAPI (S3 + RDS + Lambda) | [`3. Desarrollo y Despliegue Fastapi/`](3.%20Desarrollo%20y%20Despliegue%20Fastapi/) |
| Ejecución local y contenedor | [`3. Desarrollo y Despliegue Fastapi/README.md`](3.%20Desarrollo%20y%20Despliegue%20Fastapi/README.md) |
| Despliegue en AWS | [`3. Desarrollo y Despliegue Fastapi/README_AWS.md`](3.%20Desarrollo%20y%20Despliegue%20Fastapi/README_AWS.md) |
| Evidencias (capturas) | [`evidencias/`](evidencias/) |
| Punto 2 – aplicación en EC2 | [Fastapi-docker-test-SO](https://github.com/Fraquiem/Fastapi-docker-test-SO.git) |

---

# 1. Gestión de archivos en Amazon S3

Se creó el bucket `user-1034990076-ueia-so` para las prácticas iniciales con la consola y la CLI.

## B) Operaciones usando Bash / AWS CLI

- **Cargar y verificar que un archivo fue subido al contenedor:**

![Carga S3](evidencias/punto1/20260509175100.png)

- **Descargar el mismo archivo en una carpeta distinta del sistema:**

![Descarga S3](evidencias/punto1/20260509175656.png)

- **Cambios al manejar múltiples archivos:**

1. Uso de `--recursive` para procesar carpetas completas.
2. Diferencia entre `cp --recursive` (copia todo) y `sync` (solo archivos nuevos o modificados).

![cp recursive y sync](evidencias/punto1/20260509180739.png)

Con `sync` solo se trajeron los archivos nuevos; `Archivo_Prueba_1.txt` ya existía en la carpeta local.

## C) Operaciones usando boto3 (Python)

Pruebas realizadas en un notebook Python por celdas.

- **Carga y verificación con boto3:**

![boto3 upload](evidencias/punto1/20260509182434.png)

- **Descarga en otra carpeta:**

![boto3 download](evidencias/punto1/20260509182818.png)

- **Múltiples archivos:** en Boto3 se recorren rutas con bucles o se usa `S3Transfer` para paralelismo.

- **Prueba con tres archivos de texto:**

![boto3 tres archivos](evidencias/punto1/20260509183901.png)

---

# 2. Despliegue de aplicación FastAPI en Amazon EC2

Aplicación base del repositorio [Fastapi-docker-test-SO](https://github.com/Fraquiem/Fastapi-docker-test-SO.git).

- **Instancia EC2:**

![EC2](evidencias/punto2/20260520184045.png)

- **Clon del repositorio en la instancia:**

![git clone](evidencias/punto2/20260520184141.png)

- **Configuración del entorno:**

1. Instalación de dependencias Python:

![venv pip](evidencias/punto2/20260520184639.png)

2. Servicio `systemd` para Uvicorn:

```ini
[Unit]
Description=Instancia de Uvicorn para fastapi
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/home/ubuntu/Fastapi-docker-test-SO
Environment="PATH=/home/ubuntu/Fastapi-docker-test-SO/venv/bin"
ExecStart=/home/ubuntu/Fastapi-docker-test-SO/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000

[Install]
WantedBy=multi-user.target
```

3. Regla en el security group para el puerto 8000:

![SG 8000](evidencias/punto2/20260520185933.png)

4. Prueba desde la IP pública:

![curl IP](evidencias/punto2/20260520190749.png)

![FastAPI en navegador](evidencias/punto2/20260520190836.png)

---

# 3. Desarrollo y despliegue de una aplicación en FastAPI

Código, `Dockerfile`, scripts y documentación técnica: [`3. Desarrollo y Despliegue Fastapi/`](3.%20Desarrollo%20y%20Despliegue%20Fastapi/).

## a–b) Endpoints de la API

- **POST `/images`:** recibe `username` e imagen (PNG/JPG/JPEG). Valida el formato (`415` si no es válido), almacena el archivo en S3 bajo `users/{usuario}/` y registra metadatos en RDS.
- **GET `/images`:** consulta por `username` e `image_name`; devuelve URL prefirmada de S3 y `created_at`. Responde `404` con mensaje claro si el usuario o la imagen no existen.

## Infraestructura AWS (punto 3)

1. **Bucket S3** `punto3-emanuel-gil-taller4` (región `us-east-2`):

![Bucket S3](evidencias/punto3/20260521145210.png)

2. **RDS PostgreSQL** `database-punto3`:

![RDS](evidencias/punto3/20260521220926.png)

3. **Tabla `image_records`** creada desde DBeaver:

![Tabla](evidencias/punto3/20260521231921.png)

![Conexión DBeaver](evidencias/punto3/20260521231849.png)

## c) Contenerización

Imagen Docker basada en `public.ecr.aws/lambda/python:3.12`, con dependencias en `requirements.txt` y handler `app.main.handler` (FastAPI + Mangum). Se validó con `docker build` y ejecución local de Uvicorn.

## d) Publicación en Amazon ECR

Repositorio `fastapi-s3-rds-lambda`, imagen publicada con tag `latest` en `us-east-2`.

## e) Despliegue en AWS Lambda

Configuración aplicada:

- Función desde **imagen de contenedor** (ECR), handler `app.main.handler`.
- **Timeout 60 s** y **memoria 512 MB**.
- Variables de entorno: `S3_BUCKET_NAME`, `DATABASE_URL`, `PRESIGNED_URL_EXPIRES`.
- Rol IAM con `AWSLambdaBasicExecutionRole` y política S3 (`PutObject`, `GetObject`, `ListBucket`).
- Conectividad con RDS y acceso a S3 (detalle en [`README_AWS.md`](3.%20Desarrollo%20y%20Despliegue%20Fastapi/README_AWS.md)).
- **Function URL** pública para `/health`, `POST /images` y `GET /images`.

**Function URL:**

```text
https://pe45amuxcermy763qvu4dqwkya0sxokq.lambda-url.us-east-2.on.aws/
```

**POST `/images` (HTTP 201):**

![POST exitoso](evidencias/punto3/20260522185845.png)

**Registro en base de datos (DBeaver):**

![Verificación DBeaver](evidencias/punto3/20260522185848.png)

Ejemplo de invocación:

```bash
export FUNCTION_URL="https://pe45amuxcermy763qvu4dqwkya0sxokq.lambda-url.us-east-2.on.aws/"
curl -4 -sS -w "\nHTTP %{http_code}\n" -X POST "${FUNCTION_URL}images" \
  -F "username=emanuel" \
  -F "file=@arch-linux.png;type=image/png"
```

## f) Entrega del proyecto

**Repositorio:** https://github.com/Fraquiem/Taller4-Gil_Quintero

Este repositorio contiene:

- Código fuente del punto 3 (`app/`, `requirements.txt`)
- `Dockerfile` y `.dockerignore`
- Archivo de configuración de ejemplo (`.env.example`, sin credenciales)
- Documentación de ejecución y despliegue (`README.md`, `README_AWS.md` en el subproyecto)
- Informe del taller (este documento) y evidencias en [`evidencias/`](evidencias/)
