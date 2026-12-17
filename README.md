# Agenda Centralizada · v7

Una sola aplicación Django con calendario, gestión de contactos, llamadas, pase de asistencia, fotos privadas, mapa y reportes. En `.env` se elige la base de datos. El código, las pantallas y las migraciones son los mismos para ambos motores.

- [Cómo está organizado el código y por dónde empezar a leerlo](docs/ARQUITECTURA.md)
- [Permisos de los cinco perfiles](PERMISOS.md)
- [Variables disponibles](.env.example)
- [Cómo pasar una instalación existente a esta versión](#actualizar-una-instalación-existente)
- [Cómo generar datos de ejemplo](#probar-los-cinco-perfiles)

**Cambiar `DB_ENGINE` selecciona otra base.** Los registros y las cuentas permanecen en la base en que se crearon. `migrate` aplica los cambios de estructura al destino seleccionado. Si aparece una agenda vacía, verifica primero el destino con `python manage.py comprobar_bd` antes de importar o crear usuarios.

## Instalar en Windows

Necesitas Python con `venv` y `pip`. Como referencia se probó con Python 3.12 y Django 5.2. El repositorio incluye la interfaz compilada. Node.js solo hace falta si modificas los componentes de React.

En una instalación nueva, abre CMD en la carpeta donde está `manage.py`. Para empezar en SQLite, ejecuta lo siguiente.

~~~bat
setup.bat
run.bat
~~~

`setup.bat` crea `.venv`, instala las dependencias, genera `.env` con clave aleatoria si aún no existe, ejecuta las migraciones y reúne los archivos estáticos. Si falta un superusuario activo, solicita crear el primero. `run.bat` usa ese mismo entorno y abre el servicio local en [127.0.0.1:8000](http://127.0.0.1:8000/). En PowerShell, usa `.\setup.bat` y `.\run.bat`.

Para una **demostración con los cinco perfiles** sigue directamente la [instalación de prueba](#probar-los-cinco-perfiles). Esa ruta crea sus propias cuentas y necesita una base vacía.

### Elegir PostgreSQL desde el inicio

En un servidor PostgreSQL nuevo, con `psql` disponible, un administrador de la instancia puede ejecutar una sola vez el [script de alta](crear_base.sql).

~~~bat
psql -U postgres -d postgres -f crear_base.sql
~~~

El script crea el rol `agenda_app_local`, pide su contraseña y crea la base `agenda_local` a su nombre. Omite este paso si ya cuentas con la base y el usuario. En una carpeta nueva sin `.env`, con esos nombres y un servidor en `127.0.0.1:5432`, ejecuta lo siguiente.

~~~bat
setup.bat postgresql
run.bat
~~~

Introduce la contraseña **del rol de la aplicación**. Si usas otros nombres, servidor o puerto, genera primero `.env` con `python preparar_entorno.py --motor postgresql`, modifica sus campos y luego ejecuta `setup.bat`. Cuando ya existe `.env`, el instalador lo conserva incluso si le indicas otro motor.

## Elegir la base en .env

`.env` está al lado de `manage.py`. Para desarrollo, `python preparar_entorno.py` crea una clave de Django y activa `DEBUG=1`. Si prefieres copiar [la plantilla](.env.example), completa `SECRET_KEY` y ajusta `DEBUG` antes de arrancar. El proceso de Django da prioridad a variables del sistema sobre el archivo. Si el cambio parece no aplicarse, revisa la terminal y el servicio que lanza Django.

Puedes mantener ambos bloques y editar **una sola línea**. Este fragmento va dentro de tu `.env`, conservando la clave y el resto de opciones.

~~~dotenv
DB_ENGINE=sqlite
SQLITE_PATH=sqlite.db
SQLITE_TIMEOUT=20

DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=agenda_local
DB_USER=agenda_app_local
DB_PASSWORD=
DB_SSLMODE=prefer
~~~

| Destino | Cambio que debes hacer | Comportamiento |
| --- | --- | --- |
| SQLite | `DB_ENGINE=sqlite` | Usa `SQLITE_PATH`. Las rutas relativas parten de la carpeta de `manage.py`. La carpeta debe existir. Ignora los campos de PostgreSQL. |
| PostgreSQL | `DB_ENGINE=postgresql` | Completa los campos de conexión y la contraseña del rol. Ignora las opciones `SQLITE_*`. Ante un fallo de conexión se detiene. |

Detén el servidor antes de cambiar el archivo. En una consola con tu entorno virtual activo, verifica el destino y aplica las migraciones.

~~~bat
python manage.py comprobar_bd
python manage.py migrate --plan
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
~~~

En una SQLite nueva, `comprobar_bd` avisa que aún falta el archivo y evita crearlo durante el diagnóstico. Confirma la ruta, ejecuta `migrate` para inicializarla y repite `comprobar_bd`. En una base nueva también necesitarás `python manage.py createsuperuser` antes de iniciar sesión, salvo que hayas elegido la demostración.

La conexión se define en [agenda/base_datos.py](agenda/base_datos.py). Los únicos valores admitidos de `DB_ENGINE` son `sqlite` y `postgresql`. Un valor vacío o un error de escritura producen un mensaje de configuración. Para PostgreSQL se pueden ajustar `DB_SSLMODE`, `DB_SSLROOTCERT`, `DB_CONNECT_TIMEOUT` y `DB_CONN_MAX_AGE`. Para SQLite, `SQLITE_TIMEOUT` indica los segundos de espera de escritura.

### Si PostgreSQL rechaza la contraseña

El aviso `FATAL: la autentificación password falló` indica que PostgreSQL rechazó las credenciales del rol. El mensaje `No changes detected` de `makemigrations` solo informa sobre diferencias entre los modelos y las migraciones. Para diagnosticar la conexión prueba con los valores de tu archivo y deja que `psql` pida la contraseña.

~~~bat
psql -h 127.0.0.1 -p 5432 -U agenda_app_local -d agenda_local -W
~~~

Si falla también en `psql`, confirma el servidor, el rol y su contraseña con quien administra PostgreSQL. Si funciona, comprueba `DB_USER` y `DB_PASSWORD` en `.env` y las variables que hereda Django. En contraseñas con espacios o caracteres especiales utiliza comillas simples y escapa las barras invertidas y las comillas simples. El generador lo hace por ti. Reinicia y ejecuta `python manage.py comprobar_bd`.

## Actualizar una instalación existente

1. Detén el servicio y las tareas programadas. Respalda la base, el `.env` y, si existe, `fotos_privadas/`. Para SQLite, copia el archivo con la aplicación detenida. Para PostgreSQL, usa una copia recuperable, por ejemplo `pg_dump -Fc`. Ensaya la actualización sobre una copia.
2. Conserva tu `.env` y agrega una sola línea `DB_ENGINE=postgresql` para la v4 o `DB_ENGINE=sqlite` para la v7 local. En este último caso comprueba que `SQLITE_PATH` apunte a tu base existente. Al omitir la clave se reconocen los archivos anteriores por sus opciones `DB_*` de PostgreSQL o por el entorno local de SQLite. Conviene dejar la elección explícita.
3. En la carpeta del proyecto, con el entorno virtual que ya utilizas activado, ejecuta los comandos siguientes. Comprueba el destino mostrado antes de continuar.

~~~bat
python -m pip install -r requirements.txt
python manage.py comprobar_bd
python manage.py check
python manage.py migrate --plan
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py runserver 127.0.0.1:8000
~~~

4. Si vienes de la v4, revisa en **Administración → Usuarios** el rol y el distrito de cada cuenta antes de reabrir el acceso. Los superusuarios conservan la administración. La migración `0010` asigna **Asesora** a los perfiles anteriores. Una cuenta territorial requiere un distrito activo. Las citas antiguas conservan sus datos y el reporte de llamadas solo incluye llamadas registradas.
5. Comprueba algunas fechas y distritos conocidos y prueba una cita con un usuario de cada perfil. La v7 que ya tiene `0012` aplicada conserva el historial de migraciones. Para volver a la versión anterior si hubiera problemas, restaura el código y el respaldo correspondiente en conjunto.

**No ejecutes `makemigrations` para cambiar de motor.** Las migraciones se incluyen en Git. Mover los datos entre SQLite y PostgreSQL requiere una transferencia aparte con respaldo, verificación de registros, permisos y archivos. Si alternas entre pruebas y operación, utiliza directorios separados para que cada instalación conserve su carpeta `fotos_privadas/` y sus tareas. Comprueba el destino antes de reactivar el proceso de cumpleaños.

## Probar los cinco perfiles

Usa una carpeta de pruebas, sin `.env` previo y con una base vacía. Este ejemplo para CMD usa SQLite. Para PostgreSQL sustituye la línea del generador por `python preparar_entorno.py --motor postgresql` y configura una base de pruebas distinta antes de ejecutar `migrate`.

~~~bat
python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python preparar_entorno.py
python manage.py migrate
python manage.py datos_demo
python manage.py collectstatic --noinput
python manage.py runserver 127.0.0.1:8000
~~~

`datos_demo` exige `DEBUG=1` y comprueba que no existan cuentas, contactos o citas. Genera claves aleatorias y las muestra una vez en la terminal. El nombre anterior `ejemplos_sqlite` sigue disponible. La demostración incluye seis usuarios, 18 contactos, 18 llamadas, 117 reuniones en tres semanas alrededor de la fecha de instalación y una cita por reagendar.

| Cuenta | Perfil | Qué puedes probar |
| --- | --- | --- |
| `admin01` y `admin02` | Administrador | Calendario, cuentas, permisos, horarios y distritos |
| `validador01` | Validador | Importación, revisión de fichas y reporte diario |
| `asesora01` | Asesora | Cola de llamadas y programación en el distrito 1 |
| `distrito01` | Responsable de distrito | Seguimiento, pase de asistencia, mapa y fotos del distrito 1 |
| `coordinacion01` | Responsable de asesora | Reportes, edición de citas y supervisión de las cuentas permitidas |

La [guía de operación](docs/OPERACION.md) propone un recorrido con estas cuentas y explica los reportes, los mapas, las fotos, la carga de contactos y los borradores de cumpleaños. Los envíos automáticos de WhatsApp siguen desactivados.

## Pruebas y despliegue

Elige una instalación de pruebas. En SQLite se reserva `agenda-pruebas.sqlite3` junto a `manage.py`. En PostgreSQL usa una instancia aislada con permiso de creación de bases y un `DB_TEST_NAME` exclusivo y desechable. Django crea y elimina esa base durante las pruebas. El rol que crea `crear_base.sql` tiene `NOCREATEDB` para la operación ordinaria.

~~~bat
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test eventos
cd frontend
npm ci
npm run build
node --test
~~~

Para una instalación compartida recomiendo PostgreSQL por la concurrencia de escritura. SQLite facilita las pruebas en un solo equipo, pero serializa las escrituras. En un servidor Linux instala `requirements-production.txt`, usa un servidor de aplicaciones como Gunicorn con `agenda.wsgi:application` detrás de HTTPS, `DEBUG=0`, `ALLOWED_HOSTS` concretos y una clave privada distinta de la de desarrollo. Revisa `CSRF_TRUSTED_ORIGINS` y activa `TRUST_PROXY_SSL` solo cuando un proxy de confianza sustituya la cabecera. Ejecuta `collectstatic` y `python manage.py check --deploy` con la configuración real. El servidor de desarrollo se limita al equipo local.

Mantén las bases, los respaldos, las claves y las fotos fuera de Git y de los directorios públicos. Aplica permisos de acceso al directorio y prueba la restauración de las copias. El repositorio solo distribuye el código, los archivos estáticos y una plantilla de configuración.
