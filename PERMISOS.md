# Permisos de Agenda Centralizada v7

| Operación | Validador | Asesora | Responsable de distrito | Responsable de asesora | Administrador |
| --- | --- | --- | --- | --- | --- |
| Registrar, importar, cotejar y validar contactos | Sí | — | Solo alta por asistencia | — | Sí |
| Consultar originales, CURP y RFC | Sí | — | — | — | Sí |
| Consultar fichas habilitadas para llamar | — | Su distrito | — | — | Sí |
| Registrar resultados y agendar desde llamada | — | Su distrito | — | — | Sí |
| Consultar citas y su ubicación | — | Ficha de reagenda habilitada | Su distrito | Todos | Todos |
| Validar, cancelar, reagendar o dejar pendiente | — | Solo reagenda pendiente | Su distrito | Todos | Todos |
| Editar datos generales de una cita | — | Al agendar | — | Sí | Sí |
| Registrar asistencia o procesar listas | — | — | Su distrito | — | Sí |
| Mapa de sesiones realizadas | — | — | Su distrito | Todos | Todos |
| Ver y subir fotos de la cita | — | — | Su distrito | Todos | Todos |
| Ver y subir fotos del pase de asistencia y ejecutar OCR | — | — | Su distrito | — | Todos |
| Eliminar fotos visibles con confirmación | — | — | Propias | Propias de citas | Todas |
| Reporte diario y CSV de llamadas | Sí | — | — | Sí | Sí |
| Reporte ejecutivo, gráficas, PDF y CSV | — | — | — | Sí | Sí |
| Filtrar y editar cuentas | — | — | — | Asesoras y responsables de distrito | Todos |
| Crear usuarios o asignar distritos | — | — | — | — | Sí |
| Configurar distritos, secciones y horarios | — | — | — | — | Sí |
| Plantilla y preparación local de cumpleaños | — | — | — | — | Sí |
| Cambiar nombre o contraseña propios | Sí | Sí | Sí | Sí | Sí |

## Criterios de acceso

- El administrador es un superusuario activo de Django. El indicador de acceso al personal de Django por sí solo no otorga permisos de administrador.
- La asesora y el responsable de distrito requieren una asignación activa. Las consultas se limitan en el servidor antes de obtener cada objeto. Los enlaces anteriores del calendario y la API de escritura global quedan restringidos al administrador.
- El responsable de asesora puede modificar nombre, usuario, contraseña, estado y perfil dentro de las dos categorías operativas. El administrador cambia la asignación territorial y crea las cuentas.
- Solo una ficha validada con autorización de llamada, distrito activo y sin negativa en ese número entra en la lista de llamadas. Una reunión vigente excluye la ficha. Las reuniones dejadas por reagendar recuperan prioridad en su distrito.
- Los asistentes ingresan como contactos pendientes. El validador confirma sus datos. Los permisos de contacto se registran por separado.
- El administrador y el responsable de asesora pueden ver el historial de una cita. El responsable de distrito puede consultarlo dentro de su distrito. El validador consulta las cifras y los folios del reporte diario sin acceder a la edición de citas.
- La preparación de cumpleaños es local y no envía mensajes. Los enlaces a Google Maps y WhatsApp se abren solo por acción de quien usa la aplicación.

- Las galerías se vinculan a la cita. Al reasignarla, el acceso territorial se determina con el nuevo distrito. Las imágenes se sirven mediante rutas autenticadas que comprueban perfil, tipo y cita cada vez. Las fotos de asistencia no se adjuntan a los reportes.
