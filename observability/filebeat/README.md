# Filebeat para EKS

Los manifiestos de esta carpeta despliegan Filebeat 8.17.10 como DaemonSet en
`app-pagos`, con permisos de solo lectura y filtrado a pods `app=users-api`.

Antes de aplicarlos:

1. Configurar el endpoint privado real en `filebeat-configmap.yaml`.
2. Crear `elk-credentials` con `FILEBEAT_PASSWORD` usando el gestor de secretos
   aprobado. No guardar un Secret con credenciales en Git.
3. Revisar conectividad, versión de Elasticsearch y reglas de red.
4. Seguir el procedimiento documentado en [../README.md](../README.md).

No se necesitan permisos de lectura de Secrets para el ServiceAccount de
Filebeat. La contraseña del usuario `users-api-filebeat` se configura en
Elasticsearch al iniciar el stack ELK.
