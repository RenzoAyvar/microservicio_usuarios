# SPEC-06 — Integración de Observabilidad Centralizada con ELK Stack

**Proyecto:** Microservicio de Usuarios — App Pagos  
**Repositorio:** `RenzoAyvar/microservicio_usuarios`  
**Versión:** 1.0  
**Estado:** Propuesto  
**Prioridad:** Media-Alta  
**Tipo:** Observabilidad, DevOps y monitoreo de aplicaciones

---

## 1. Información general

El proyecto Microservicio de Usuarios actualmente dispone de una API REST desarrollada con FastAPI, persistencia de datos en MariaDB, autenticación JWT, autenticación de servicios internos y despliegue mediante Docker y Kubernetes sobre Amazon EKS.

Se requiere incorporar un sistema de observabilidad centralizada basado en ELK Stack (Elasticsearch, Logstash y Kibana), que permita recopilar, almacenar, consultar, analizar y visualizar los registros generados por el microservicio y su infraestructura de ejecución.

La integración deberá permitir identificar errores, analizar solicitudes HTTP, monitorear eventos de autenticación, visualizar el comportamiento del servicio y facilitar el diagnóstico de problemas sin modificar la funcionalidad de negocio existente.

### 1.1. Objetivo

Implementar un sistema de gestión y análisis centralizado de logs mediante ELK Stack, integrado con el microservicio de usuarios desplegado en Kubernetes sobre AWS EKS, proporcionando visibilidad sobre eventos de aplicación, solicitudes HTTP, errores y eventos de seguridad.

### 1.2. Alcance

El sistema deberá contemplar:

- Generación de logs estructurados en formato JSON.
- Registro de solicitudes HTTP y sus tiempos de respuesta.
- Registro de errores y excepciones de la aplicación.
- Registro de eventos relevantes de autenticación y seguridad.
- Recolección de logs de los contenedores Kubernetes.
- Envío centralizado de logs a Elasticsearch.
- Consulta, filtrado y análisis de logs desde Kibana.
- Creación de dashboards de observabilidad.
- Retención configurable de registros.
- Despliegue de ELK en infraestructura AWS independiente del clúster EKS.
- Comunicación privada entre EKS y la infraestructura ELK.

---

## 2. Tecnologías

| Tecnología | Función |
|---|---|
| Python 3.13+ | Lenguaje del microservicio |
| FastAPI | Framework de API |
| SQLAlchemy | ORM |
| MariaDB | Persistencia de datos |
| Docker | Contenedorización |
| Kubernetes | Orquestación |
| Amazon EKS | Kubernetes administrado |
| Amazon EC2 | Servidor de ELK |
| Elasticsearch | Almacenamiento, indexación y búsqueda de logs |
| Kibana | Visualización, consultas y dashboards |
| Filebeat | Recolección y transporte de logs |
| Docker Compose | Despliegue de ELK en EC2 |
| Pytest | Pruebas automatizadas |
| AWS VPC / Security Groups | Conectividad privada y control de acceso |

### 2.1. Componentes ELK

**Elasticsearch**

Responsable del almacenamiento, indexación y búsqueda de registros. Los logs serán organizados mediante índices o data streams que permitan consultar la información por servicio, fecha, nivel de severidad y tipo de evento.

**Kibana**

Interfaz web utilizada para consultar logs, aplicar filtros, analizar errores y visualizar métricas derivadas de los registros.

**Logstash**

Componente opcional para futuras ampliaciones. En la implementación inicial no será obligatorio, dado que Filebeat podrá enviar los logs directamente a Elasticsearch.

**Filebeat**

Agente de recolección instalado en Kubernetes, responsable de recopilar logs de contenedores y enviarlos a Elasticsearch.

---

## 3. Arquitectura propuesta

### 3.1. Arquitectura general

```text
                     USUARIO / CLIENTE API
                              |
                              v
                     API Gateway / Nginx
                              |
                              v
                 +-------------------------+
                 |     Amazon EKS         |
                 |     app-pagos          |
                 |                         |
                 |  +-------------------+  |
                 |  |   users-api        |  |
                 |  |   FastAPI          |  |
                 |  |                   |  |
                 |  | JSON Logging      |  |
                 |  +---------+---------+  |
                 |            |            |
                 |       stdout/stderr     |
                 |            |            |
                 |  +---------v---------+  |
                 |  |    Filebeat       |  |
                 |  |    DaemonSet      |  |
                 |  +---------+---------+  |
                 +------------|------------+
                              |
                    Red privada AWS
                              |
                              v
                 +-------------------------+
                 |      Amazon EC2        |
                 |                         |
                 |    Docker Compose       |
                 |                         |
                 |  +-------------------+  |
                 |  |  Elasticsearch    |  |
                 |  +-------------------+  |
                 |                         |
                 |  +-------------------+  |
                 |  |     Kibana        |  |
                 |  +-------------------+  |
                 +-------------------------+
```

### 3.2. Flujo de procesamiento

1. El usuario o servicio consumidor realiza una solicitud HTTP al microservicio.
2. FastAPI procesa la solicitud.
3. El sistema genera registros estructurados en JSON.
4. Los logs son emitidos a `stdout` o `stderr`.
5. Kubernetes almacena los logs de los contenedores en sus archivos de registro.
6. Filebeat recopila los logs mediante un DaemonSet.
7. Filebeat añade metadatos de Kubernetes a los eventos.
8. Filebeat transmite los registros hacia Elasticsearch mediante comunicación privada.
9. Elasticsearch indexa y almacena los eventos.
10. Kibana permite consultar y visualizar los registros.

### 3.3. Distribución de infraestructura

**Amazon EKS**

- Microservicio de usuarios.
- MariaDB.
- Configuración de Kubernetes existente.
- Filebeat como DaemonSet.
- Configuración y credenciales de integración ELK.

**Amazon EC2**

- Elasticsearch.
- Kibana.
- Docker.
- Docker Compose.
- Volumen persistente para almacenamiento de Elasticsearch.

La integración no deberá requerir que Elasticsearch o Kibana se ejecuten como pods dentro del clúster EKS.

---

## 4. Requisitos funcionales

### RF-01 — Logging estructurado

El microservicio deberá generar registros estructurados en formato JSON.

Cada registro deberá incluir, cuando corresponda:

- Timestamp.
- Nivel de severidad.
- Nombre del servicio.
- Ambiente de ejecución.
- Tipo de evento.
- Mensaje.
- Identificador de solicitud.
- Método HTTP.
- Endpoint.
- Código de respuesta HTTP.
- Duración de la solicitud.
- Identificador de usuario, cuando sea necesario y permitido.
- Información de excepción, cuando exista.

Ejemplo:

```json
{
  "@timestamp": "2026-11-27T19:30:00Z",
  "level": "INFO",
  "service": "microservicio-usuarios",
  "environment": "development",
  "event": "http_request_completed",
  "request_id": "req-7f32a1",
  "method": "POST",
  "endpoint": "/api/auth/login",
  "status_code": 200,
  "duration_ms": 135
}
```

Los logs deberán ser legibles tanto para humanos como para sistemas de procesamiento automatizado.

### RF-02 — Registro de solicitudes HTTP

El sistema deberá registrar las solicitudes HTTP recibidas por FastAPI.

Los registros deberán incluir:

- Método HTTP.
- Ruta o endpoint.
- Código de respuesta.
- Tiempo de procesamiento.
- Identificador de solicitud.
- Fecha y hora.
- Resultado de la solicitud.

Se deberá permitir identificar solicitudes exitosas, errores del cliente y errores del servidor.

### RF-03 — Identificador de correlación

Cada solicitud HTTP deberá disponer de un identificador de correlación (`request_id`).

El sistema deberá:

- Generar un identificador cuando el cliente no proporcione uno.
- Aceptar un identificador entrante válido según las reglas establecidas.
- Propagar el identificador durante el procesamiento de la solicitud.
- Incluirlo en los registros relacionados.
- Devolverlo en la respuesta HTTP mediante una cabecera de correlación.

La cabecera propuesta será:

`X-Request-ID`

### RF-04 — Registro de eventos de autenticación

El sistema deberá registrar eventos relevantes relacionados con autenticación.

Se contemplarán los siguientes eventos:

- Inicio de sesión exitoso.
- Inicio de sesión fallido.
- Registro de usuario.
- Token inválido.
- Token expirado.
- Solicitud no autorizada.
- Solicitud autenticada.

Los eventos deberán permitir identificar cuándo ocurrió el evento, su tipo y el resultado.

No se deberá almacenar información sensible relacionada con las credenciales del usuario.

### RF-05 — Registro de eventos de seguridad

El sistema deberá registrar eventos relacionados con seguridad y autorización.

Se contemplarán:

- Accesos rechazados.
- Fallos de autenticación.
- Fallos de autorización.
- Intentos de acceso a endpoints internos.
- Validaciones de API Key fallidas.
- Consumidores de servicios internos deshabilitados.
- Solicitudes que incumplan los permisos requeridos.

Los registros deberán permitir diferenciar eventos de seguridad de errores funcionales.

### RF-06 — Registro de errores y excepciones

El sistema deberá registrar errores y excepciones de la aplicación.

Se contemplarán:

- Errores HTTP 4xx relevantes.
- Errores HTTP 5xx.
- Errores de validación.
- Errores de conexión con MariaDB.
- Errores de ejecución.
- Excepciones no controladas.

Los registros de errores deberán incluir información suficiente para diagnosticar el problema sin revelar secretos ni datos sensibles.

### RF-07 — Recolección de logs Kubernetes

Filebeat deberá desplegarse en Kubernetes utilizando el patrón DaemonSet.

Deberá:

- Recopilar logs de contenedores.
- Leer los registros disponibles en los nodos Kubernetes.
- Añadir metadatos de Kubernetes.
- Identificar namespace, pod, container y nodo.
- Permitir la identificación del microservicio `users-api`.
- Enviar los registros a Elasticsearch.

La configuración inicial deberá enfocarse en los logs de la aplicación del namespace `app-pagos`, evitando la recolección indiscriminada de logs de todo el clúster cuando no sea necesaria.

### RF-08 — Centralización de logs en Elasticsearch

El sistema deberá centralizar los registros recopilados en Elasticsearch.

Los logs deberán poder organizarse mediante campos que permitan identificar:

- Servicio.
- Namespace.
- Ambiente.
- Fecha.
- Nivel de severidad.
- Tipo de evento.
- Endpoint.
- Código HTTP.
- Identificador de solicitud.

El sistema deberá permitir búsquedas y filtrados sin necesidad de acceder directamente a los nodos Kubernetes.

### RF-09 — Consulta y análisis en Kibana

Kibana deberá permitir:

- Consultar registros.
- Filtrar por rango de fechas.
- Filtrar por servicio.
- Filtrar por nivel de severidad.
- Filtrar por endpoint.
- Filtrar por código HTTP.
- Filtrar por identificador de solicitud.
- Buscar errores.
- Analizar eventos de autenticación.
- Revisar registros de un pod específico.
- Consultar registros relacionados con una solicitud.

### RF-10 — Dashboard de observabilidad de API

Se deberá implementar un dashboard que permita visualizar el comportamiento del microservicio.

El dashboard deberá incluir, cuando los datos estén disponibles:

- Total de solicitudes.
- Solicitudes por endpoint.
- Distribución de códigos HTTP.
- Solicitudes exitosas.
- Solicitudes fallidas.
- Errores HTTP 4xx.
- Errores HTTP 5xx.
- Evolución de errores en el tiempo.
- Tiempo de respuesta de solicitudes.
- Eventos de autenticación.

Las visualizaciones deberán construirse utilizando los datos recopilados en Elasticsearch.

### RF-11 — Dashboard de seguridad

Se deberá implementar un dashboard dedicado a eventos de seguridad.

Deberá permitir visualizar:

- Inicios de sesión exitosos.
- Inicios de sesión fallidos.
- Solicitudes no autorizadas.
- Tokens inválidos o expirados.
- Fallos de autenticación de servicios internos.
- Fallos de validación de API Keys.
- Eventos de acceso a rutas internas.

El dashboard no deberá exponer contraseñas, tokens ni claves de autenticación.

### RF-12 — Retención de logs

El sistema deberá permitir configurar el tiempo de retención de los registros.

La configuración inicial propuesta será:

- Retención inicial: 7 días.
- Periodo configurable.
- Eliminación automática de registros vencidos.
- Uso de políticas de gestión del ciclo de vida de índices (ILM) o mecanismo equivalente.

La retención deberá evitar un crecimiento indefinido del almacenamiento.

### RF-13 — Configuración de integración

La configuración de ELK deberá ser parametrizable mediante variables de entorno, archivos de configuración y Kubernetes Secrets, según corresponda.

Se deberán configurar, como mínimo:

- URL o dirección de Elasticsearch.
- Puerto de comunicación.
- Usuario de integración.
- Credenciales de autenticación.
- Ambiente de ejecución.
- Nombre del servicio.
- Configuración de Filebeat.
- Parámetros de retención.
- Configuración de logging.

### RF-14 — Gestión de fallos de logging

El microservicio deberá continuar funcionando cuando ELK no se encuentre disponible.

La indisponibilidad de Elasticsearch, Kibana o Filebeat no deberá impedir:

- Registro de usuarios.
- Inicio de sesión.
- Consulta de perfiles.
- Validación de JWT.
- Autenticación de servicios internos.
- Acceso a MariaDB.
- Procesamiento normal de solicitudes HTTP.

El sistema de logging deberá priorizar el funcionamiento de la aplicación y evitar bloquear las solicitudes por problemas de observabilidad.

### RF-15 — Logs de infraestructura y contenedores

El sistema deberá permitir visualizar los logs generados por los contenedores del microservicio.

Los logs deberán proporcionar información para investigar:

- Reinicios de contenedores.
- Errores de ejecución.
- Fallos de inicialización.
- Problemas de conexión.
- Errores de configuración.
- Problemas de disponibilidad del microservicio.

La integración inicial se enfocará en los logs de aplicación y contenedores recopilados por Filebeat. La monitorización avanzada de métricas de infraestructura podrá incorporarse posteriormente.

---

## 5. Modelo de datos de logs

Los logs no deberán almacenarse en MariaDB. Serán administrados por Elasticsearch.

### 5.1. Campos mínimos

| Campo | Descripción |
|---|---|
| `@timestamp` | Fecha y hora del evento |
| `level` | Nivel de severidad |
| `service` | Nombre del microservicio |
| `environment` | Ambiente de ejecución |
| `event` | Tipo de evento |
| `message` | Descripción del evento |
| `request_id` | Identificador de correlación |
| `method` | Método HTTP |
| `endpoint` | Endpoint solicitado |
| `status_code` | Código HTTP |
| `duration_ms` | Duración de la solicitud |
| `user_id` | Identificador del usuario, si aplica y es seguro |
| `namespace` | Namespace Kubernetes |
| `pod` | Pod que generó el evento |
| `container` | Contenedor |
| `node` | Nodo Kubernetes |

### 5.2. Niveles de severidad

| Nivel | Uso |
|---|---|
| DEBUG | Información detallada de desarrollo |
| INFO | Eventos normales del sistema |
| WARNING | Situaciones anormales que no impiden la operación |
| ERROR | Errores de operación |
| CRITICAL | Fallos críticos que comprometen la operación |

El nivel de logging deberá ser configurable según el ambiente.

---

## 6. Seguridad

### RS-01 — Protección de información sensible

Los logs no deberán almacenar:

- Contraseñas.
- Contraseñas en texto plano.
- Hashes de contraseñas.
- JWT completos.
- Access tokens.
- API Keys.
- Secretos de Kubernetes.
- Credenciales de MariaDB.
- Variables de entorno sensibles.
- Información bancaria.
- Datos personales innecesarios.

### RS-02 — Acceso a Elasticsearch

El acceso a Elasticsearch deberá estar restringido.

- Elasticsearch no deberá exponerse públicamente.
- Se deberá utilizar autenticación.
- La comunicación deberá realizarse mediante red privada.
- Se deberá limitar el acceso mediante Security Groups.
- Se deberán evitar puertos abiertos indiscriminadamente.

### RS-03 — Acceso a Kibana

Kibana no deberá quedar expuesto libremente a Internet.

El acceso deberá realizarse mediante un mecanismo controlado, como:

- Túnel SSH.
- AWS Systems Manager Session Manager.
- VPN.
- Acceso limitado por IP, cuando corresponda.

### RS-04 — Credenciales

Las credenciales de ELK no deberán almacenarse en el repositorio.

Se deberán utilizar:

- Variables de entorno.
- Kubernetes Secrets.
- Archivos `.env` locales excluidos de Git.
- Mecanismos seguros de administración de secretos AWS, cuando corresponda.

### RS-05 — Separación de responsabilidades

El sistema de observabilidad no deberá modificar:

- La autenticación JWT existente.
- La autorización del usuario.
- La autenticación de servicios internos.
- El mecanismo de API Keys.
- Los permisos `users:read_status`.
- La lógica de negocio.
- El esquema de MariaDB.

### RS-06 — Protección de endpoints internos

La integración ELK no deberá modificar ni exponer los endpoints internos existentes.

Las rutas `/internal/` deberán mantener sus controles de autenticación, autorización y restricciones actuales.

---

## 7. Requisitos no funcionales

### RNF-01 — Disponibilidad de aplicación

La indisponibilidad de ELK no deberá provocar la indisponibilidad del microservicio de usuarios.

### RNF-02 — Rendimiento

La integración de logging deberá tener un impacto mínimo sobre el tiempo de procesamiento de las solicitudes HTTP.

### RNF-03 — Escalabilidad

La arquitectura deberá permitir ampliar posteriormente la cantidad de servicios monitoreados, ambientes y fuentes de logs.

### RNF-04 — Mantenibilidad

La configuración de logging deberá estar separada de la lógica de negocio.

Los componentes deberán poder configurarse, actualizarse y mantenerse independientemente.

### RNF-05 — Compatibilidad

La implementación deberá ser compatible con:

- Python 3.13+.
- FastAPI.
- Docker.
- Kubernetes.
- Amazon EKS.
- MariaDB.
- Arquitectura actual del microservicio.

### RNF-06 — Gestión de costos

La solución deberá priorizar una arquitectura de bajo costo para un ambiente de laboratorio.

Se deberá:

- Utilizar ELK autogestionado.
- Evitar servicios administrados de pago adicionales inicialmente.
- Mantener Elasticsearch y Kibana fuera del clúster EKS.
- Permitir apagar la EC2 cuando no se utilice.
- Configurar retención limitada.
- Evitar almacenamiento indefinido de logs.
- Evitar la creación automática de recursos AWS de pago sin autorización explícita.

### RNF-07 — Observabilidad

Los registros deberán permitir reconstruir el contexto de una solicitud utilizando el identificador de correlación.

### RNF-08 — Seguridad de infraestructura

La infraestructura ELK deberá utilizar configuraciones seguras y no deberá permitir acceso público no autorizado a Elasticsearch ni a Kibana.

### RNF-09 — Pruebas

Los cambios deberán contar con pruebas automatizadas que permitan verificar la generación de logs, correlación de solicitudes y funcionamiento de la aplicación ante fallos del sistema de logging.

---

## 8. Fuera de alcance

La primera implementación no contempla:

- Modificar la funcionalidad del microservicio de usuarios.
- Modificar el esquema de MariaDB.
- Cambiar la autenticación JWT.
- Cambiar la autenticación de servicios internos.
- Reemplazar API Keys por otro mecanismo.
- Incorporar frontend de administración.
- Implementar SIEM avanzado.
- Implementar detección automática de amenazas mediante reglas avanzadas.
- Incorporar machine learning para detección de anomalías.
- Desplegar Elasticsearch dentro de EKS.
- Implementar Logstash obligatorio.
- Implementar tracing distribuido con Jaeger u OpenTelemetry.
- Incorporar Prometheus y Grafana en esta especificación.
- Crear recursos AWS de pago sin autorización.
- Exponer Kibana o Elasticsearch públicamente.
- Monitorear todos los servicios de AWS de la cuenta.

---

## 9. Criterios de aceptación

### AC-01 — Logs JSON

El microservicio genera logs estructurados en JSON y estos incluyen los campos mínimos definidos en RF-01.

### AC-02 — Registro HTTP

Las solicitudes HTTP generan eventos que incluyen método, endpoint, código de respuesta y duración.

### AC-03 — Correlación

Cada solicitud dispone de un `request_id`, el cual aparece en los registros asociados y se devuelve en la cabecera `X-Request-ID`.

### AC-04 — Eventos de autenticación

Se registran correctamente eventos de login exitoso, login fallido, registro de usuario y fallos de autenticación.

### AC-05 — Eventos de seguridad

Se registran eventos relevantes de acceso no autorizado, fallos de autenticación interna y validación de API Keys.

### AC-06 — Protección de secretos

Los logs no contienen contraseñas, JWT completos, API Keys, secretos, credenciales de bases de datos ni información sensible innecesaria.

### AC-07 — Recolección Kubernetes

Filebeat se encuentra desplegado como DaemonSet y recopila logs del microservicio `users-api`.

### AC-08 — Envío a Elasticsearch

Los registros recopilados por Filebeat llegan a Elasticsearch y son indexados correctamente.

### AC-09 — Consulta Kibana

Los logs pueden consultarse desde Kibana, permitiendo filtrarlos por servicio, fecha, severidad, endpoint y `request_id`.

### AC-10 — Dashboard API

Se dispone de un dashboard que permite visualizar solicitudes, errores HTTP, distribución de códigos de respuesta y tiempos de respuesta.

### AC-11 — Dashboard de seguridad

Se dispone de un dashboard que permite visualizar eventos de autenticación y seguridad.

### AC-12 — Retención

El sistema elimina automáticamente los registros que superen el periodo de retención configurado.

### AC-13 — Tolerancia a fallos

Cuando ELK se encuentra indisponible, el microservicio continúa procesando solicitudes normalmente.

### AC-14 — Seguridad de red

El acceso a Elasticsearch y Kibana se encuentra restringido y no existe exposición pública no autorizada.

### AC-15 — Compatibilidad

Las pruebas existentes del microservicio continúan funcionando y no se alteran los contratos API existentes.

### AC-16 — Despliegue reproducible

La infraestructura ELK puede desplegarse y configurarse mediante archivos de configuración versionados y procedimientos documentados.

### AC-17 — Gestión de costos

El despliegue no crea recursos AWS de pago automáticamente sin autorización expresa.

---

## 10. Orden de implementación

### Fase 1 — Logging estructurado en FastAPI

- Implementar configuración centralizada de logging.
- Definir formato JSON.
- Definir niveles de severidad.
- Definir campos estándar.
- Implementar `request_id`.
- Implementar middleware HTTP.
- Registrar tiempos de respuesta.
- Añadir pruebas automatizadas.

### Fase 2 — Eventos de negocio y seguridad

- Registrar login exitoso.
- Registrar login fallido.
- Registrar registro de usuario.
- Registrar errores de JWT.
- Registrar fallos de autorización.
- Registrar fallos de API Keys.
- Registrar eventos internos relevantes.
- Revisar protección de información sensible.

### Fase 3 — Infraestructura ELK

- Preparar Docker Compose.
- Desplegar Elasticsearch.
- Desplegar Kibana.
- Configurar autenticación.
- Configurar volúmenes persistentes.
- Configurar límites de recursos.
- Configurar retención.
- Verificar acceso privado.
- Documentar procedimientos de inicio y apagado.

### Fase 4 — Integración Kubernetes

- Crear manifiestos de Filebeat.
- Configurar Filebeat como DaemonSet.
- Configurar RBAC mínimo necesario.
- Configurar acceso a logs de contenedores.
- Configurar metadatos Kubernetes.
- Configurar destino Elasticsearch.
- Crear Secrets y ConfigMaps requeridos.
- Aplicar manifiestos.
- Verificar recolección de logs.

### Fase 5 — Dashboards Kibana

- Crear Data View.
- Crear dashboard de API.
- Crear dashboard de seguridad.
- Crear visualizaciones HTTP.
- Crear visualizaciones de errores.
- Crear visualizaciones de autenticación.
- Crear filtros por servicio, fecha y request ID.

### Fase 6 — Retención y optimización

- Configurar ILM.
- Configurar retención inicial de 7 días.
- Validar almacenamiento.
- Validar uso de memoria.
- Ajustar configuración de Elasticsearch.
- Verificar comportamiento ante indisponibilidad de ELK.
- Evaluar límites de recursos.

### Fase 7 — Pruebas y documentación

- Ejecutar pruebas Pytest.
- Validar Docker Compose.
- Validar manifiestos Kubernetes.
- Verificar logs en Kibana.
- Verificar dashboards.
- Verificar seguridad.
- Documentar arquitectura.
- Documentar despliegue.
- Documentar apagado de infraestructura.
- Documentar solución de problemas.

---

## 11. Estructura de archivos propuesta

La implementación deberá adaptarse a la estructura real del repositorio.

```text
microservicio_usuarios/
│
├── app/
│   ├── logging_config.py
│   ├── middleware/
│   │   └── request_logging.py
│   └── ...
│
├── tests/
│   ├── test_logging.py
│   ├── test_request_logging.py
│   └── ...
│
├── observability/
│   ├── elk/
│   │   ├── docker-compose.yml
│   │   ├── .env.example
│   │   ├── elasticsearch/
│   │   │   └── config/
│   │   └── kibana/
│   │       └── config/
│   │
│   └── filebeat/
│       ├── filebeat.yml
│       ├── daemonset.yaml
│       ├── configmap.yaml
│       ├── rbac.yaml
│       └── README.md
│
├── k8s/
│   ├── fastapi.yaml
│   ├── configmap.yaml
│   ├── secrets.yaml
│   └── ...
│
├── docs/
│   └── observability/
│       ├── architecture.md
│       ├── deployment.md
│       ├── dashboards.md
│       ├── troubleshooting.md
│       └── cost-management.md
│
└── README.md
```

Los archivos existentes deberán conservarse y modificarse solamente cuando sea necesario para la integración.

---

## 12. Resultado esperado

Al finalizar la implementación, el microservicio de usuarios deberá contar con un sistema de observabilidad centralizado capaz de recopilar y analizar registros generados durante su ejecución.

El sistema permitirá:

- Visualizar el comportamiento del microservicio.
- Identificar errores HTTP.
- Detectar excepciones.
- Analizar tiempos de respuesta.
- Consultar solicitudes específicas mediante `request_id`.
- Investigar eventos de autenticación.
- Analizar eventos de seguridad.
- Consultar logs de Kubernetes.
- Centralizar registros en Elasticsearch.
- Crear dashboards de monitoreo en Kibana.
- Administrar la retención de registros.
- Mantener la operación de la aplicación ante fallos de ELK.

La solución deberá integrarse con la arquitectura existente de AWS EKS y permitir un despliegue independiente de la infraestructura ELK, manteniendo un enfoque de seguridad, bajo costo y facilidad de mantenimiento.

---

## 13. Trazabilidad de requisitos

| Requisito | Criterios de aceptación |
|---|---|
| RF-01 Logging estructurado | AC-01 |
| RF-02 Registro HTTP | AC-02 |
| RF-03 Correlación | AC-03 |
| RF-04 Eventos de autenticación | AC-04 |
| RF-05 Eventos de seguridad | AC-05 |
| RF-06 Registro de errores | AC-02, AC-05 |
| RF-07 Recolección Kubernetes | AC-07 |
| RF-08 Centralización Elasticsearch | AC-08 |
| RF-09 Consulta Kibana | AC-09 |
| RF-10 Dashboard API | AC-10 |
| RF-11 Dashboard seguridad | AC-11 |
| RF-12 Retención | AC-12 |
| RF-13 Configuración integración | AC-16 |
| RF-14 Gestión de fallos | AC-13 |
| RF-15 Logs infraestructura | AC-07, AC-09 |
| RS-01 Protección información sensible | AC-06 |
| RS-02 Acceso Elasticsearch | AC-14 |
| RS-03 Acceso Kibana | AC-14 |
| RS-04 Gestión credenciales | AC-06, AC-14 |
| RS-05 Separación responsabilidades | AC-15 |
| RS-06 Protección endpoints internos | AC-15 |
| RNF-01 Disponibilidad | AC-13 |
| RNF-02 Rendimiento | AC-13, AC-15 |
| RNF-03 Escalabilidad | AC-16 |
| RNF-04 Mantenibilidad | AC-16 |
| RNF-05 Compatibilidad | AC-15 |
| RNF-06 Gestión de costos | AC-17 |
| RNF-07 Observabilidad | AC-03, AC-09 |
| RNF-08 Seguridad infraestructura | AC-14 |
| RNF-09 Pruebas | AC-15, AC-16 |

---

## 14. Restricciones de implementación

1. No eliminar ni reemplazar funcionalidades existentes.
2. No modificar contratos de API existentes.
3. No modificar el modelo de datos MariaDB.
4. No almacenar logs de aplicación en MariaDB.
5. No almacenar secretos dentro del repositorio.
6. No exponer Elasticsearch ni Kibana públicamente.
7. No desplegar ELK dentro de EKS en la primera implementación.
8. No instalar Logstash como requisito obligatorio de la primera fase.
9. No crear recursos AWS de pago sin autorización explícita.
10. Mantener las pruebas existentes y añadir nuevas pruebas para logging.
11. Utilizar versiones compatibles y explícitamente fijadas de los componentes ELK.
12. Documentar los procedimientos de despliegue, operación, apagado y recuperación.
13. Mantener la arquitectura del microservicio de usuarios y la autenticación de servicios internos.
14. Los cambios deberán ser incrementales y verificables por fase.

---

## 15. Definición de terminado (Definition of Done)

El SPEC-06 se considerará completado cuando:

- [ ] El microservicio genera logs JSON.
- [ ] Las solicitudes HTTP se registran correctamente.
- [ ] Existe un identificador de correlación.
- [ ] Se registran eventos de autenticación.
- [ ] Se registran eventos de seguridad.
- [ ] Se registran errores y excepciones.
- [ ] Se validó que no se filtren secretos.
- [ ] ELK puede desplegarse de forma reproducible.
- [ ] Elasticsearch recibe logs de la aplicación.
- [ ] Filebeat funciona en Kubernetes.
- [ ] Kibana permite consultar los logs.
- [ ] Existe un dashboard de API.
- [ ] Existe un dashboard de seguridad.
- [ ] Existe una política de retención.
- [ ] Se verificó el comportamiento cuando ELK está indisponible.
- [ ] Las pruebas automatizadas pasan.
- [ ] Los manifiestos Kubernetes están validados.
- [ ] Se documentó el procedimiento de despliegue.
- [ ] Se documentó el procedimiento de apagado para controlar costos.
- [ ] No se crearon recursos AWS de pago sin autorización.
- [ ] No se alteraron funcionalidades existentes del microservicio.

**Fin del SPEC-06.**