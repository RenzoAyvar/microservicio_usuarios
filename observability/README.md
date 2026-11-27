# Observabilidad con ELK

La aplicación escribe eventos JSON en `stdout`; ELK no es una dependencia de
ejecución y una caída de Elasticsearch no bloquea solicitudes. FastAPI genera
o valida `X-Request-ID`, devuelve esa cabecera y la incluye en los eventos.
Los valores entrantes deben contener entre 1 y 128 caracteres ASCII de
`A-Z`, `a-z`, `0-9`, `.`, `_`, `:`, `-`; otros valores se sustituyen por un
UUID. No se registran cuerpos, query strings, contraseñas, JWT ni API Keys.

## Arquitectura

- **Aplicación:** logs JSON a `stdout` y eventos HTTP/autenticación/seguridad.
- **EKS:** Filebeat 8.17.10 como DaemonSet, filtrado al namespace `app-pagos`
  y pods con etiqueta `app=users-api`.
- **EC2 (opcional, despliegue manual):** Elasticsearch y Kibana 8.17.10 en
  Docker Compose, con volumen persistente e índices con retención ILM de 7 días.
- **Red:** Filebeat usa el endpoint privado de Elasticsearch. Elasticsearch
  requiere autenticación y restricción de Security Group; Kibana queda ligado
  a `127.0.0.1` y debe usarse mediante túnel SSH/SSM autorizado.

No se ejecutó ni se debe inferir la creación de recursos AWS. La instancia,
VPC/subredes, Security Group, conectividad y costos deben ser aprobados y
preparados por el responsable de infraestructura.

## Iniciar ELK para pruebas o en una EC2 ya aprobada

Requisitos: Docker Compose v2 y una máquina con al menos 4 GiB de memoria
disponible. En Linux, configurar `vm.max_map_count=262144` para Elasticsearch.

1. Copiar `observability/elk/.env.example` a `observability/elk/.env` y fijar
   contraseñas aleatorias únicas para Elasticsearch, `kibana_system` y
   Filebeat. No reutilizar claves de aplicación ni guardar `.env` en Git.
2. Desde `observability/elk`, arrancar la pila:

   ```powershell
   docker compose up -d
   docker compose ps
   ```

   `setup.py` crea el usuario de escritura exclusivo de Filebeat y la política
   ILM `users-api-7d`; la contraseña administrativa de Kibana es la de
   `elastic`. La inicialización no modifica AWS.
3. En una EC2 autorizada, antes de arrancar, configurar
   `ELASTICSEARCH_BIND_IP` con la IP privada de esa instancia. Mantener
   `KIBANA_BIND_IP=127.0.0.1`. Limitar el puerto TCP 9200 en el Security Group
   únicamente al grupo de seguridad de los nodos EKS; nunca abrirlo a Internet.
   No se proporciona una IP ni reglas AWS inventadas en este repositorio.
4. Confirmar Elasticsearch con `docker compose logs elasticsearch` y
   `curl -u elastic http://127.0.0.1:9200/_cluster/health`. En EC2, reemplazar
   `127.0.0.1` por la IP privada configurada en `.env`; curl solicitará la
   contraseña. No imprimir ni copiar contraseñas a logs o tickets.
5. Acceder a Kibana solo por un túnel aprobado, por ejemplo una sesión SSH/SSM
   que reenvíe el puerto 5601 de la instancia a `localhost:5601`. No publicar
   Kibana en una IP pública.

Para apagar y retener datos:

```powershell
docker compose stop
```

Para reanudar, ejecutar `docker compose start`. `docker compose down` conserva
el volumen nombrado; no usar `down -v` salvo que se haya aprobado borrar los
logs persistidos.

## Integrar Filebeat en EKS

Preparación versionada únicamente; estos pasos cambian el clúster y requieren
la autorización operativa correspondiente. No se ejecutan automáticamente.

1. Sustituir `REPLACE_WITH_ELK_PRIVATE_DNS_OR_IP` en
   `observability/filebeat/filebeat-configmap.yaml` por el endpoint privado
   aprobado de Elasticsearch.
2. Crear el Secret `elk-credentials` en `app-pagos` con la clave
   `FILEBEAT_PASSWORD` igual a la contraseña de `users-api-filebeat` configurada
   para ELK. Usar el procedimiento seguro de gestión de secretos del entorno;
   no añadir valores reales a los manifiestos ni a la línea de comandos.
3. Validar conectividad privada y resolución DNS antes de desplegar.
4. Revisar RBAC y luego aplicar, de forma explícita, ConfigMap, RBAC y DaemonSet:

   ```powershell
   kubectl apply --dry-run=server -f observability/filebeat/filebeat-configmap.yaml
   kubectl apply --dry-run=server -f observability/filebeat/rbac.yaml
   kubectl apply --dry-run=server -f observability/filebeat/daemonset.yaml
   kubectl apply -f observability/filebeat/filebeat-configmap.yaml
   kubectl apply -f observability/filebeat/rbac.yaml
   kubectl apply -f observability/filebeat/daemonset.yaml
   kubectl rollout status daemonset/filebeat -n app-pagos
   ```

5. Verificar los pods y logs de Filebeat sin mostrar credenciales:

   ```powershell
   kubectl get pods -n app-pagos -l app=filebeat
   kubectl logs -n app-pagos -l app=filebeat --tail=100
   ```

El rol RBAC solo permite `get/list/watch` de pods, namespaces y nodos; no
permite leer Secrets. Los logs se filtran por namespace y etiqueta antes del
envío. El manifiesto de Filebeat es Linux/EKS; no se aplica al Compose local.

## Dashboards y consultas

Importar `observability/kibana/saved-objects.ndjson` desde **Stack
Management > Saved Objects > Import**. El archivo instala el Data View
`users-api-*` y los dashboards API y Seguridad con tablas filtradas por evento.
Usar `@timestamp` como campo de tiempo.

Dashboard **API** incluido:

- solicitudes completadas con método, endpoint, código, duración y
  `request_id`;
- respuestas con error (`status_code >= 400`).

Dashboard **Seguridad** incluido:

- eventos `authentication_failed`, `authorization_failed` y
  `service_authentication_failed`, filtrables por fecha y solicitud.

Para análisis agregados, añadir visualizaciones Lens en Kibana agrupadas por
`event`, `endpoint`, `status_code`, `level` y el campo numérico `duration_ms`;
por ejemplo total y serie temporal de solicitudes, distribución de códigos,
percentiles de latencia e inicios de sesión fallidos.

No crear visualizaciones con valores de credenciales, payloads, direcciones de
correo ni tokens. Los eventos de autenticación no contienen esos datos.

## Retención y costos

La política `users-api-7d` elimina los índices cuando superan 7 días. Para
cambiar el periodo, actualizar la política ILM en `observability/elk/setup.py`
y volver a ejecutar la inicialización de forma aprobada.

La EC2, discos, transferencia de red y snapshots pueden generar cargos incluso
si no se consultan logs. El Compose permite parar los contenedores, pero no
detiene ni elimina una instancia AWS. Revisar uso de volumen y costos; no
crear, ampliar ni borrar recursos AWS sin aprobación explícita.

## Solución de problemas

- **Filebeat no inicia:** revisar `kubectl logs`, ConfigMap, Secret y estado del
  DaemonSet; no mostrar el valor del Secret.
- **`connection refused` o timeout:** validar DNS/IP privada, puerto 9200,
  Security Group, ruta de red y que Elasticsearch esté healthy.
- **401 desde Elasticsearch:** confirmar que el Secret coincide con la
  contraseña del usuario dedicado `users-api-filebeat`.
- **No llegan eventos:** verificar etiqueta `app=users-api`, namespace
  `app-pagos`, paths de logs, parser JSON y patrón `users-api-*`.
- **No aparecen logs antiguos:** ILM elimina índices pasados los 7 días.
- **Elasticsearch no inicia:** revisar memoria disponible y `vm.max_map_count`;
  nunca borrar el volumen de datos como primer intento.

La aplicación continúa sirviendo solicitudes aunque Filebeat o ELK estén
indisponibles; los eventos permanecen sujetos a la rotación de logs del nodo.
