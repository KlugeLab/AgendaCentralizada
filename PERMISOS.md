# Permisos de Agenda Centralizada

La agenda es compartida. El distrito asignado queda preseleccionado en el calendario al iniciar sesión como usuario y se sugiere al registrar reuniones. Los filtros de pantalla no restringen el acceso a la información de otros distritos.

| Operación | Administrador | Usuario |
|---|:---:|:---:|
| Ver el calendario y los datos de contacto de todos los distritos | Sí | Sí |
| Registrar, editar y reasignar reuniones entre distritos | Sí | Sí |
| Cambiar el estado, cancelar o reactivar si hay disponibilidad | Sí | Sí |
| Exportar el CSV de reuniones e imprimir la lista del día | Sí | Sí |
| Eliminar reuniones de forma permanente | Sí | No |
| Administrar usuarios y distritos | Sí | No |
| Crear, editar y eliminar horarios o cambiar su estado en grupo | Sí | No |
| Consultar las gráficas y generar el reporte administrativo en CSV o PDF | Sí | No |

## Aplicación de las reglas

Django exige una sesión activa. Un administrador tiene el atributo `is_superuser`. El indicador `is_staff` y los permisos de modelo por sí solos no conceden ese rol. El acceso técnico a `/admin/` exige también las condiciones propias de Django. El formulario normal de alta crea usuarios sin permisos administrativos. Cada usuario puede editar su perfil local y cambiar su contraseña en `/perfil/`.

Las vistas comprueban los permisos con `eventos/permisos.py`. La API del panel comprueba el tipo de operación y el acceso al reporte en `eventos/panel.py`. Las solicitudes sin privilegios a operaciones administrativas devuelven HTTP 403. Las escrituras requieren POST y protección CSRF. La demostración privada aplica la misma matriz en el servidor para los dos perfiles de prueba. Su selector de perfiles únicamente funciona dentro de la cuenta propietaria de la demostración.

## Antes de usar datos reales

La matriz permite que ambas cuentas consulten y exporten nombres, domicilios, teléfonos y notas de cualquier distrito. Valora la necesidad de ese acceso antes de incorporar datos personales. Si necesitas separación por distrito, aplica filtros de autorización en las consultas, escrituras y exportaciones y actualiza las pruebas. El informe ejecutivo incluye solo cifras por fecha y distrito y excluye cancelaciones.

Usa las vistas de Agenda para reservar, editar o reactivar. El administrador técnico de Django permite operaciones internas que pueden omitir las comprobaciones de disponibilidad. Restringe su acceso. Para operación real, define controles de acceso, retención de datos, auditoría, copias de seguridad y protección frente a intentos de inicio de sesión reiterados.
