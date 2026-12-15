# Agenda Centralizada · Servidor local · Versión 4

El proyecto de esta carpeta ejecuta la agenda en tu propio servidor con Django, PostgreSQL y el panel de calendario compilado. El archivo de configuración de ejemplo deja vacíos SECRET_KEY y DB_PASSWORD. Cada instalación crea sus propios secretos. Se conservan las cinco migraciones originales y se agregan 0006 para el título opcional de reunión, 0007 para los distritos y 0008 para los turnos completos. La migración 0007 conserva las tablas, las asignaciones y los colores. Cambia los nueve nombres originales numerados a Distrito 1 hasta Distrito 9 cuando el nombre de destino está disponible. Revisa el respaldo si personalizaste alguno de esos nombres.

## Actualización desde la versión 3

Haz una copia de la base y de tu archivo .env. Coloca el nuevo código en una carpeta independiente, usa el mismo archivo de configuración privado con tu base actual y activa el entorno virtual correspondiente. Conserva las dependencias de producción en el servidor. En la carpeta de manage.py ejecuta lo siguiente.

```sh
python manage.py check
python manage.py migrate --plan
python manage.py collectstatic --noinput
```

Si la versión 3 tiene aplicada la migración 0008, el plan no mostrará migraciones nuevas de eventos. Reinicia la aplicación y abre **Administración → Reporte**. Para conservar la información evita ejecutar crear_base.sql en una instalación existente. Consulta el archivo LEEME.md de la raíz para conocer el cálculo del acumulado y las opciones del PDF.

## Actualización desde la versión 2

Respalda la base y el archivo de configuración. Instala el código de esta carpeta en el entorno local, conserva tu .env fuera de la carpeta pública y detén las escrituras durante la actualización. Desde el entorno virtual ejecuta los siguientes comandos.

```sh
python -m pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py collectstatic --noinput
```

Reinicia los procesos de la aplicación. Para una instalación ya operativa conserva las dependencias de producción del servidor. La migración 0008 habilita una sola vez las franjas de 17:00 a 18:00 y 19:00 a 20:00 y desactiva las demás sin borrar sus reuniones. Comprueba el filtro Activos. Puedes recuperar otros horarios de una hora en punto con el filtro Inactivos. Para restaurar exactamente el catálogo previo, usa el respaldo, ya que revertir la migración por sí sola no restaura el estado anterior.

## Instalación inicial

Se probó con Python 3.12 y PostgreSQL 16. Necesitas el cliente psql disponible en la terminal y un servicio PostgreSQL en ejecución. Ejecuta los comandos dentro de esta carpeta. El panel ya está compilado y se puede usar sin Node.js.

### Preparación en Ubuntu

Si estás preparando una VM nueva con Ubuntu y todavía no instalaste los paquetes de Python y PostgreSQL, puedes usar los siguientes comandos.

```sh
sudo apt update
sudo apt install python3 python3-venv python3-pip postgresql postgresql-client
sudo systemctl enable --now postgresql
```

En la terminal, entra en la carpeta **servidor-local** que contiene manage.py. Ejecuta una sola de las dos alternativas del paso 1. A continuación sigue el paso 2 para Windows o el 3 para Linux.

### 1. Preparar una base nueva

En Ubuntu con PostgreSQL local, si el administrador del sistema tiene acceso mediante la cuenta postgres, ejecuta desde una terminal interactiva lo siguiente.

```sh
sudo -u postgres psql -X -d postgres < crear_base.sql
```

En Windows, o si ya configuraste acceso TCP con contraseña para el administrador de PostgreSQL, usa esta alternativa.

```sh
psql -h 127.0.0.1 -U postgres -d postgres -f crear_base.sql
```

El script crea el rol agenda_app_local, solicita una contraseña nueva dos veces sin escribirla en el archivo y crea la base agenda_local. Si ya tienes una base destinada a este proyecto, omite el script, respáldala y verifica el nombre, el propietario y los permisos antes de migrarla. Nunca apuntes el entorno de pruebas a la base de operación.

### 2. Instalar en Windows

En PowerShell, ejecuta los siguientes comandos. El primer paso crea un entorno virtual, instala las dependencias, prepara el archivo .env, aplica las migraciones y reúne los archivos estáticos. Cuando lo solicite, escribe la contraseña nueva del rol que acabas de crear.

```powershell
.\setup.bat
.\.venv\Scripts\python.exe manage.py createsuperuser
.\run.bat
```

Elige un usuario y una contraseña de administración distintos de los del rol de PostgreSQL. Para los siguientes arranques de desarrollo basta con ejecutar run.bat.

### 3. Instalación alternativa en Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python preparar_entorno.py
python manage.py check
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Si la VM es remota, puedes probarla a través de una segunda terminal de tu equipo con `ssh -L 8000:127.0.0.1:8000 usuario@IP_DE_LA_VM`. Sustituye usuario e IP_DE_LA_VM por tus datos de acceso SSH y deja la sesión abierta mientras haces la prueba. El apartado **Preparación para el servidor** describe la operación en red.

Abre [Agenda Centralizada](http://127.0.0.1:8000/) y accede con la cuenta administradora que creaste. En Windows, si no activaste el entorno virtual, sustituye python por .\.venv\Scripts\python.exe en las instrucciones siguientes.

### Configuración manual

El inicializador crea .env para pruebas en la propia computadora con DEBUG=1, genera SECRET_KEY y conserva una configuración existente sin sobrescribirla. Para cambiar de base, puerto o usuario, edita .env antes de ejecutar migrate. Las variables del proceso tienen prioridad sobre el archivo. Si prefieres preparar la configuración a mano, copia .env.example, completa DB_PASSWORD y genera SECRET_KEY con un valor aleatorio largo. Las comillas simples permiten conservar espacios y el carácter #. Mantén los archivos de configuración fuera del repositorio y de la carpeta de estáticos.

## Alternativa para probar los dos roles

En una base desechable, con DEBUG=1 y las migraciones aplicadas, sustituye el paso de `createsuperuser` por el comando siguiente. Ejecútalo antes de crear usuarios o reuniones.

```sh
python manage.py cuentas_prueba --con-ejemplos
```

En Windows usa `.\.venv\Scripts\python.exe manage.py cuentas_prueba --con-ejemplos`. El comando imprime una sola vez las contraseñas aleatorias de admin.demo y usuario.demo. Mantén privada la salida. Si omites la opción --con-ejemplos, se crean solamente las dos cuentas. Con esa opción se incluyen cuatro reuniones para mañana y cuatro usuarios ficticios inactivos. Si ya creaste un superusuario propio, puedes ejecutar `python manage.py datos_ficticios` antes de crear otros usuarios o reuniones y luego crear un usuario de prueba en la interfaz.

## Prueba de operación

1. En Administración abre Distritos y añade uno con nombre y color. La instalación inicial incluye nueve distritos y dos horarios.
2. En Crear usuario completa nombre, distrito, usuario y ambas contraseñas. Verifica el nombre del color y el código hexadecimal. Se crean cuentas sin privilegios administrativos.
3. En Horarios marca dos registros y desactívalos juntos. Comprueba en el calendario que las franjas sin horario activo no abren un alta. Vuelve a activarlos y selecciona una franja libre de mañana. El teléfono requiere diez dígitos. Puedes elegir un distrito o dejar que se asigne uno libre.
4. Consulta la reunión y cambia su estado. Las canceladas son visibles en la lista del día. El sistema rechaza reservas simultáneas del mismo distrito. En Administración → Reporte prueba el PDF y el CSV con filtros de fechas y distrito.
5. Usa Cerrar sesión en la barra lateral para entrar con la otra cuenta. Al acceder como usuario, comprueba que solo su distrito se muestre seleccionado. El administrador ve todos. Comprueba los permisos descritos en PERMISOS.md. El menú de cuenta conserva el perfil y la vista clásica de /clasica/.

6. Registra una reunión futura y elimina el horario desde Administración → Horarios. Comprueba que la reunión conserva su hora y admite editar sus datos. Para suspender un horario temporalmente usa Desactivar. La eliminación libera el registro del catálogo y conserva la ocupación en las reuniones ya programadas.

## Preparación para el servidor

- Para operación en red utiliza un servidor de aplicaciones con HTTPS. El servidor de desarrollo se limita a 127.0.0.1. En Linux puedes instalar `python -m pip install -r requirements-production.txt` y ejecutar `gunicorn agenda.wsgi:application --bind 127.0.0.1:8000 --workers 3` detrás de un proxy inverso.
- Configura DEBUG=0, una SECRET_KEY nueva y privada, ALLOWED_HOSTS con los nombres de host concretos y CSRF_TRUSTED_ORIGINS con los orígenes HTTPS que correspondan. En este modo Django redirige a HTTPS. Activa TRUST_PROXY_SSL solo cuando tu proxy de confianza reescriba X-Forwarded-Proto y no permita acceso directo desde la red al servidor de aplicaciones.
- Para PostgreSQL en otra máquina configura DB_SSLMODE=verify-full, el nombre que aparezca en el certificado y DB_SSLROOTCERT según tu infraestructura. Define usuarios y contraseñas nuevos. Revisa los permisos del archivo .env y limita el acceso a las copias de seguridad.
- Ejecuta `python manage.py check --deploy` con tus valores reales. Se dejan apagadas las políticas HSTS para subdominios y precarga. Decide si proceden una vez comprobado el HTTPS de todos los servicios implicados. No habilites la precarga en un dominio interno de prueba solo para silenciar advertencias.
- La aplicación permite a los usuarios autenticados consultar y gestionar reuniones de todos los distritos. El filtro del calendario controla la vista. Los catálogos y el reporte consolidado requieren privilegios de administración. Si necesitas aislar distritos, define y prueba esos permisos antes de cargar datos de personas reales.
- El panel carga el conjunto de reuniones al abrirse y después de guardar. El reporte también actualiza los datos al entrar, al descargar y al pulsar la flecha circular. Para el calendario, recarga la página si otro operador hizo cambios. Para históricos grandes conviene paginar y filtrar por periodo en el servidor. Los bloqueos de PostgreSQL protegen las reservas concurrentes desde la aplicación. La administración técnica de Django queda reservada al personal responsable del sistema.

## Desarrollo y comprobaciones

La interfaz editable está en frontend. Para recompilarla, entra en esa carpeta con Node.js 22 o posterior y ejecuta `npm ci` y `npm run build`. Vuelve al directorio que contiene manage.py y ejecuta collectstatic si desplegarás en servidor.

Dentro de frontend, después de instalar las dependencias con `npm ci`, ejecuta `node --test reporte.test.mjs` para comprobar el cálculo de los indicadores, los intervalos, los porcentajes y la paginación del PDF.

Para las pruebas automáticas de Django usa una instancia PostgreSQL aislada y un rol de prueba con permiso de crear bases de datos. El rol ordinario del script de instalación carece de ese permiso. Configura DB_TEST_NAME con un nombre exclusivo para pruebas o deja que Django genere su nombre predeterminado.

```sh
python manage.py makemigrations --check --dry-run
python manage.py test eventos
```

Las sesiones de ChatGPT y los datos de la demostración privada quedan separados de la instalación local. Este paquete no importa la base SQLite ni las cuentas del archivo original. La migración de información histórica requeriría una extracción revisada y un procedimiento de validación independiente.
