# Microservicio de Usuarios

Backend FastAPI para la gestión de usuarios de la aplicación de pagos, conforme a la especificación `Spec_Usuarios.md`.

## Requisitos

- Python 3.13+
- MariaDB 11.8.9 (o base de datos compatible con SQLAlchemy)
- Docker y Docker Compose (opcional)

## Configuración

1. Copia `.env.example` a `.env` y ajusta los valores.
2. Crea la base de datos `app_pagos_usuarios` en MariaDB.
3. Instala dependencias:

```bash
python -m pip install -r requirements.txt
```

## Ejecutar localmente

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

La documentación interactiva queda en:

- `http://localhost:8000/docs`
- `http://localhost:8000/redoc`

## Endpoints principales

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/users/me`
- `PUT /api/users/me`
- `GET /api/health`
- `GET /internal/users/{id_usuario}` (API Key de microservicio)

## Integración interna

Las solicitudes internas requieren la cabecera `X-API-Key`. El servicio de usuarios
asocia cada consumidor, sus huellas de API Key y permisos mediante
`INTERNAL_SERVICE_CREDENTIALS`.

La consulta interna requiere el permiso `users:read_status`. Las API Keys reales
no deben incluirse en el repositorio ni en esta configuración; solo deben
registrarse sus huellas SHA-256.

En Kubernetes, los consumidores autorizados llaman directamente al backend por
`http://users-api.app-pagos.svc.cluster.local:8000`. El gateway Nginx bloquea
`/internal` y `/internal/`.

`CORS_ORIGINS` debe contener los orígenes reales desde los que un navegador
consume la API; no es una lista de clientes autenticados. Si la infraestructura
central publica frontend y API bajo el mismo origen, no suele hacer falta
habilitar CORS adicional. La guía de [`k8s/README.md`](k8s/README.md) explica
el despliegue y la configuración para Windows 10 CMD y PowerShell.

## Variables de entorno

| Variable | Obligatoria | Descripción |
|---|---:|---|
| `DATABASE_URL` | Sí | URL SQLAlchemy de MariaDB; SQLite solo puede usarse fuera de producción |
| `JWT_SECRET_KEY` | Sí | Secreto usado para firmar JWT |
| `JWT_ALGORITHM` | Sí | Algoritmo JWT, normalmente `HS256` |
| `ACCESS_TOKEN_EXPIRE_HOURS` | Sí | Duración de los tokens JWT |
| `INTERNAL_SERVICE_CREDENTIALS` | Sí | JSON con consumidores, hashes SHA-256, permisos y estado |
| `CORS_ORIGINS` | Sí | Lista separada por comas de orígenes permitidos |
| `APP_ENV` | No | `development`, `test` o `production` |
| `SERVICE_NAME` | No | Nombre que aparece en los logs estructurados |
| `LOG_LEVEL` | No | Nivel de logging (`DEBUG`, `INFO`, `WARNING`, `ERROR` o `CRITICAL`) |

## Health checks

- `/api/live`: indica si el proceso FastAPI está vivo.
- `/api/ready`: verifica la conexión con la base de datos.
- `/api/health`: endpoint general compatible con instalaciones existentes.

## Pruebas

```bash
pytest -q
```

## Arquitectura

- FastAPI para la API REST
- SQLAlchemy + MariaDB para persistencia
- JWT para autenticación
- Argon2id para hashing de contraseñas
- Nginx como gateway de entrada
- Logs JSON a `stdout`, correlacionados con `X-Request-ID`

La integración ELK, Filebeat, despliegue privado y operación se documentan en
[observability/README.md](observability/README.md).
