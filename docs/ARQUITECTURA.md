# Cómo leer y modificar Agenda Centralizada

[Inicio](../README.md) · [Guía de operación](OPERACION.md) · [Matriz de permisos](../PERMISOS.md)

La agenda es una aplicación Django organizada en dos paquetes. [agenda/](../agenda/) configura el sitio. [eventos/](../eventos/) contiene los datos y las reglas del negocio. Las pantallas combinan plantillas HTML procesadas por Django y componentes de React que se ejecutan en el navegador. Ambos caminos utilizan la sesión de Django, los mismos modelos y una única conexión activa.

Para entender una función concreta, empieza por su URL. Busca la vista que la recibe, qué permiso exige, qué formulario valida los datos y qué modelos consulta. Al final identifica la plantilla o el componente que presenta el resultado.

## 1. Sigue una llamada que termina en cita

Este recorrido permite leer una operación desde la pantalla hasta la base. Usa las cuentas de [demostración](../README.md#probar-los-cinco-perfiles) y abre la cola de llamadas con `asesora01`.

~~~mermaid
flowchart TD
    A["La asesora abre una ficha"] --> B["Django comprueba perfil y distrito"]
    B --> C["La cola filtra los contactos habilitados"]
    C --> D["La asesora guarda el resultado"]
    D --> E{"¿Hay una cita?"}
    E -->|Sí| F["Comprobar turno y disponibilidad"]
    F -->|Ocupado| G["Mostrar el conflicto en la ficha"]
    F -->|Libre| H["Guardar reunión e historial"]
    E -->|No| I["Registrar el resultado de la llamada"]
    H --> I
    I --> J["Actualizar el reporte diario"]
~~~

1. [agenda/urls.py](../agenda/urls.py) delega las rutas con el prefijo `/gestion/` a [eventos/gestion/urls.py](../eventos/gestion/urls.py). Allí `llamadas/<int:pk>/` dirige la petición a `llamar(request, pk)`. El parámetro `pk` es el identificador del contacto en la base.
2. En [citas.py](../eventos/gestion/citas.py), los decoradores que preceden a `llamar` se ejecutan antes de la función. `@permitir(ASESORA)` identifica al usuario y su ámbito. `@escritura` abre una transacción para el envío del formulario. Ambos se definen en [acceso.py](../eventos/gestion/acceso.py).
3. [registro.py](../eventos/gestion/registro.py) construye la consulta `cola(distrito)`. Primero filtra por validación, permiso de contacto y distrito. Después prioriza reagendas, interés reciente y fecha de ingreso. Abrir el identificador de otro distrito desde la barra de direcciones tampoco da acceso a la ficha.
4. La lectura `GET` presenta [llamar.html](../templates/gestion/llamar.html). El envío `POST` incluye el resultado y un identificador de operación para reconocer reenvíos. `ResultadoForm` de [formularios.py](../eventos/gestion/formularios.py) revisa la llamada. `preparar_reserva` y `ReunionForm` de [forms.py](../eventos/forms.py) preparan y validan la cita a partir de la ficha autorizada.
5. [bloqueos.py](../eventos/bloqueos.py) coordina la consulta de disponibilidad y la escritura. [horarios.py](../eventos/horarios.py) calcula cruces por distrito y turno. Si hay conflicto, el operador puede corregir el horario. Si la reserva es válida, se guarda `Reunion` y se registra `CambioCita`. Una reagenda reutiliza la reunión pendiente.
6. `Llamada` conserva el resultado y la fecha acordada en ese momento. La vista `diario` de [vistas.py](../eventos/gestion/vistas.py) agrupa los folios por día de registro. El calendario utiliza la fecha de `Reunion`. De ahí que el mismo trabajo pueda aparecer el lunes en llamadas y el jueves en reuniones.

Para seguir este recorrido con un depurador, coloca puntos de interrupción en `llamar`, `preparar_reserva` y `ReunionForm.clean`. Usa la pestaña Red del navegador para distinguir el `GET` de consulta y el `POST` de guardado. Trabaja con datos ficticios para evitar que un registro de depuración contenga nombres o credenciales reales.

## 2. Archivos que arrancan el proyecto

| Archivo | Responsabilidad | Cuándo modificarlo |
| --- | --- | --- |
| [manage.py](../manage.py) | Selecciona `agenda.settings` y ejecuta comandos Django. | Casi nunca. Es el punto de entrada para `migrate`, `test` y `runserver`. |
| [.env.example](../.env.example) y [preparar_entorno.py](../preparar_entorno.py) | Plantilla de variables e inicializador privado para desarrollo. | Al añadir una opción configurable. Los valores reales quedan en `.env`, fuera de Git. |
| [agenda/settings.py](../agenda/settings.py) | Carga el entorno, habilita aplicaciones, sesiones, protección CSRF, WhiteNoise, plantillas y hora de Mérida. | Para cambios globales o de despliegue. |
| [agenda/base_datos.py](../agenda/base_datos.py) | Convierte las variables en un diccionario de conexión y valida el motor seleccionado. | Para cambiar opciones del controlador. El usuario selecciona el motor en `.env`. |
| [agenda/urls.py](../agenda/urls.py) | Asocia las direcciones web con las vistas. | Para un punto de entrada global. Las rutas operativas se declaran en [gestion/urls.py](../eventos/gestion/urls.py). |
| [wsgi.py](../agenda/wsgi.py) y [asgi.py](../agenda/asgi.py) | Exponen la aplicación a servidores WSGI y ASGI. | Al integrar el servidor de aplicaciones. |
| [requirements.txt](../requirements.txt) y [requirements-production.txt](../requirements-production.txt) | Dependencias de Python compartidas. El segundo incluye las primeras y agrega Gunicorn. | Al incorporar o actualizar paquetes. |
| [setup.bat](../setup.bat) y [run.bat](../run.bat) | Preparación y arranque local en Windows con `.venv`. | Para cambiar el proceso de instalación o el puerto local. |
| [crear_base.sql](../crear_base.sql) | Da de alta un rol y una base inicial en PostgreSQL desde `psql`. | Solo en instalaciones PostgreSQL nuevas. Las tablas de la agenda las crea Django. |
| [crear_limpia.py](../crear_limpia.py) | Copia el código y documentación a un directorio vecino sin la base y las fotos de la raíz. | Al cambiar el conjunto de carpetas que se distribuyen. Revisa las personalizaciones antes de compartir cualquier copia. |
| [.gitignore](../.gitignore) y [.gitattributes](../.gitattributes) | Excluyen archivos locales y definen el formato de línea de scripts de Windows y CSV. | Al añadir artefactos locales. Git sigue rastreando archivos que ya fueron versionados. |

Los archivos `__init__.py` permiten importar los directorios como paquetes de Python. [eventos/apps.py](../eventos/apps.py) conecta la eliminación de un registro de foto con el retiro del archivo una vez que la transacción se confirma.

## 3. Qué se guarda

En [eventos/models.py](../eventos/models.py), cada clase derivada de `models.Model` describe una entidad. Django traduce consultas de Python a SQL mediante su ORM. `ForeignKey` enlaza varias filas con una entidad y `OneToOneField` permite una sola ficha por usuario.

| Modelo | Qué representa | Relación importante |
| --- | --- | --- |
| `User` de Django y `Perfil` | Acceso, rol y distrito | El administrador es un superusuario activo. Los otros cuatro roles se almacenan en el perfil. |
| `Equipo` y `Seccion` | Distrito local y correspondencia electoral | El nombre histórico `Equipo` se mantiene para conservar relaciones. La interfaz muestra «Distrito». La búsqueda combina municipio y sección. |
| `Horario` y `Reunion` | Turno disponible y cita en el calendario | La cita guarda fecha, hora de fin, distrito y asistentes previstos. Puede conservarse aunque se retire el horario. |
| `Contacto` | Datos separados, interés, validación, autorizaciones y procedencia | `Reunion.contacto` identifica a quien originó la cita. `Contacto.asistencia` señala la reunión en la que se capturó un asistente. |
| `Llamada` y `CambioCita` | Folio registrado e historial de cambios | Una llamada puede terminar sin cita. Una cita puede tener varios cambios. |
| `FotoCita` | Identificador, reunión, galería, autor y referencia de archivo | La imagen se guarda en `fotos_privadas/`. Cada descarga pasa por una vista con permisos. |
| `Plantilla` y `Felicitacion` | Texto configurable y borrador del día | Se limita a un borrador por contacto y fecha. Los envíos automáticos están desactivados. |

### Cómo se aplican las migraciones

| Archivos en [eventos/migrations/](../eventos/migrations/) | Cambio |
| --- | --- |
| `0001` a `0008` | Historia de la v4. Reuniones, equipos, perfiles, estados, títulos, distritos y turnos completos. |
| [0009_turnos_sqlite.py](../eventos/migrations/0009_turnos_sqlite.py) | Conserva el nombre que ya conoce la v7. [expresiones.py](../eventos/expresiones.py) genera la suma de una hora en el dialecto de cada base. |
| [0010_gestion.py](../eventos/migrations/0010_gestion.py) | Añade el rol del perfil, contactos, llamadas, ubicación, seguimiento y cumpleaños. En una v4, revisa las asignaciones iniciales a Asesora. |
| [0011_distritos_locales.py](../eventos/migrations/0011_distritos_locales.py) | Carga el catálogo local de referencia por municipio y sección. Conviene revisar la vigencia del catálogo antes de usarlo en operación. |
| [0012_fotos_cita.py](../eventos/migrations/0012_fotos_cita.py) | Añade las referencias de fotos. Las imágenes permanecen en almacenamiento privado. |

Para ver tu punto de partida usa `python manage.py showmigrations eventos`. Si cambias un modelo, ejecuta `python manage.py makemigrations eventos`, revisa el archivo nuevo y pruébalo con ambos motores. Para instalar cambios que ya vienen con el proyecto, ejecuta `migrate`.

### Cómo se elige la conexión

`settings.py` carga `.env` con `override=False` e `interpolate=False`. Esto respeta las variables del sistema y conserva expresiones literales en contraseñas. La línea central del proyecto es la siguiente.

~~~python
DATABASES = {"default": configurar_base(BASE_DIR, os.environ, debug=DEBUG)}
~~~

- En SQLite, `BEGIN IMMEDIATE` reserva la escritura al abrir la transacción. El archivo predeterminado es `sqlite.db`.
- En PostgreSQL, `bloquear_agenda` usa `LOCK TABLE ... IN SHARE ROW EXCLUSIVE MODE` dentro de la transacción. Esto cubre incluso el primer intento de reservar un turno que todavía no tiene filas. La tabla de reuniones se bloquea para escrituras concurrentes de esta operación, incluso en distritos distintos. Mantén breves esas transacciones.
- El selector de motor se evalúa al arrancar cada proceso. Reinicia los procesos web tras cambiar `.env`. Las tareas que se lancen después leerán la nueva selección. `comprobar_bd` permite verificarla sin crear una SQLite vacía.

## 4. Dónde cambiar cada funcionalidad

| Objetivo | Archivos del servidor | Interfaz o prueba de referencia |
| --- | --- | --- |
| Autorizar una operación | [permisos.py](../eventos/permisos.py) para accesos generales y administración. [gestion/acceso.py](../eventos/gestion/acceso.py) para rol y distrito. | [PERMISOS.md](../PERMISOS.md) y [test_gestion.py](../eventos/test_gestion.py). Restringe también las rutas directas. |
| Modificar el calendario principal | [panel.py](../eventos/panel.py) ofrece `/api/agenda`. `datos` filtra la respuesta y `aplicar` procesa el tipo de acción. | [panel.html](../templates/panel.html), [main.jsx](../frontend/main.jsx), [Agenda.jsx](../frontend/Agenda.jsx) y [calendario.mjs](../frontend/calendario.mjs). |
| Ajustar vistas clásicas, exportaciones o catálogos | [views.py](../eventos/views.py), [forms.py](../eventos/forms.py), [horarios.py](../eventos/horarios.py) y [admin.py](../eventos/admin.py). | [templates/](../templates/), [partials/](../templates/partials/), [static/css/](../static/css/) y [test_panel.py](../eventos/test_panel.py). |
| Estilos de distrito y navegación | [colores.py](../eventos/colores.py) y [contexto.py](../eventos/contexto.py) exponen los colores a las plantillas. | [menu_navegacion.html](../templates/partials/menu_navegacion.html), [base.html](../templates/gestion/base.html), [gestion.css](../static/gestion.css) y [gestion.js](../static/gestion.js). |
| Usuarios por perfil, contactos, secciones | [gestion/vistas.py](../eventos/gestion/vistas.py) contiene `cuentas`, `cuenta`, `contactos` y `secciones`. [formularios.py](../eventos/gestion/formularios.py) valida las entradas. | [cuentas.html](../templates/gestion/cuentas.html), [contacto.html](../templates/gestion/contacto.html) y [secciones.html](../templates/gestion/secciones.html). |
| Leer Excel o CSV y sugerir identificadores parciales | [importacion.py](../eventos/gestion/importacion.py) procesa, resume y guarda. [datos.py](../eventos/gestion/datos.py) trata nombres, fechas, teléfonos, distrito y propuestas de CURP y RFC. | [importar.html](../templates/gestion/importar.html), [previa.html](../templates/gestion/previa.html) y [ejemplo_contactos.csv](../static/ejemplo_contactos.csv). |
| Reordenar llamadas o ajustar la reagenda | [registro.py](../eventos/gestion/registro.py) y [citas.py](../eventos/gestion/citas.py). | [llamar.html](../templates/gestion/llamar.html), [cita.html](../templates/gestion/cita.html) y [tests.py](../eventos/tests.py). |
| Registrar asistencia o transcribir una lista | `asistencia` en [citas.py](../eventos/gestion/citas.py) y `transcribir` en [lectura.py](../eventos/gestion/lectura.py). Tesseract es opcional. | [asistencia.html](../templates/gestion/asistencia.html) e [imprimir.html](../templates/gestion/imprimir.html). |
| Modificar el reporte de llamadas | `diario` en [vistas.py](../eventos/gestion/vistas.py). La URL es `/gestion/diario/`. | [diario.html](../templates/gestion/diario.html) y su exportación CSV. |
| Cambiar indicadores, gráficas o PDF | `/api/agenda?reporte=1` en [panel.py](../eventos/panel.py). Para la vista clásica revisa [views.py](../eventos/views.py). | [Reporte.jsx](../frontend/Reporte.jsx), [estadisticas.mjs](../frontend/estadisticas.mjs), [Graficas.jsx](../frontend/Graficas.jsx), [informe.mjs](../frontend/informe.mjs) y [test_reportes.py](../eventos/test_reportes.py). |
| Filtrar el mapa de sesiones | `mapa` en [campo.py](../eventos/gestion/campo.py) excluye citas canceladas, pendientes de reagenda o futuras. | [Mapa.jsx](../frontend/Mapa.jsx), [sesiones.mjs](../frontend/sesiones.mjs) y [Leaflet](../static/leaflet/). |
| Cambiar cámaras, galerías o límites | [campo.py](../eventos/gestion/campo.py) valida acceso y [archivos.py](../eventos/gestion/archivos.py) procesa las imágenes. | [Fotos.jsx](../frontend/Fotos.jsx), [galeria.html](../templates/gestion/galeria.html) y [test_campo.py](../eventos/test_campo.py). |

El administrador entra al calendario desde `/`. Para los demás perfiles, `panel.inicio` redirige a `/gestion/` y `gestion.vistas.inicio` selecciona contactos, llamadas, citas o reporte diario según corresponda. Los formularios de gestión suelen devolver HTML. El calendario y las galerías intercambian datos con el servidor mediante peticiones desde JavaScript.

## 5. Compilar y verificar

Los componentes editables están en [frontend/](../frontend/). [build.mjs](../frontend/build.mjs) usa esbuild para generar `static/panel.js` desde `main.jsx` y `static/campo.js` desde [campo.jsx](../frontend/campo.jsx). También prepara `panel.css` y `graficas.css`. Edita los fuentes de JSX y CSS correspondientes. Los archivos generados se reemplazan en cada compilación. `static/gestion.js`, `static/gestion.css` y `static/campo.css` se mantienen directamente.

Desde `frontend/` ejecuta `npm ci`, `npm run build` y `node --test`. [reporte.test.mjs](../frontend/reporte.test.mjs) comprueba cifras y PDF. [sesiones.test.mjs](../frontend/sesiones.test.mjs) verifica los filtros del mapa. Regresa a la raíz para `python manage.py collectstatic --noinput` si sirves archivos desde `staticfiles/`.

Desde la raíz ejecuta `python manage.py test eventos` en una instalación aislada. Para comprobar únicamente la selección de base y generación del entorno usa `python manage.py test eventos.test_base_datos eventos.test_entorno`. Las pruebas de [tests.py](../eventos/tests.py) simulan dos peticiones simultáneas al mismo turno, incluidas las que llegan por la pantalla de llamadas.

## 6. Comandos de administración

Django detecta cada módulo de [eventos/management/commands/](../eventos/management/commands/) como un comando. Se puede consultar la ayuda con `python manage.py help nombre_del_comando`.

| Comando | Efecto |
| --- | --- |
| `comprobar_bd` | Informa del destino y verifica el acceso. No muestra la contraseña ni crea tablas. |
| `datos_demo` | Genera cuentas y datos ficticios de los cinco perfiles en una base de prueba vacía. `ejemplos_sqlite` es un alias conservado por compatibilidad. |
| `cuentas_prueba` y `datos_ficticios` | Utilidades de la v4 para escenarios de prueba reducidos. Usa solo un método de carga inicial por instalación. |
| `cumpleanos` | Genera borradores locales para la fecha de Mérida. [programar_cumpleanos.bat](../programar_cumpleanos.bat) invoca el [script de PowerShell](../programar_cumpleanos.ps1) que registra la tarea de Windows. La tarea se instala por separado. |
