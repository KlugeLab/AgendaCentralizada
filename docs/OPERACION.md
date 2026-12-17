# Guía de operación

[Instalación y cambio de base](../README.md) · [Permisos](../PERMISOS.md) · [Código](ARQUITECTURA.md)

Los nombres de las cuentas del recorrido corresponden a una instalación de pruebas creada con `python manage.py datos_demo`. Los datos son ficticios. Las fechas se calculan respecto a la semana en que se ejecuta el comando.

## Recorrido de prueba

1. Con asesora01 abre la primera ficha, marcada como «Reagendar». Elige un día futuro y un horario libre de 17 a 18 o de 19 a 20 horas. Guarda el resultado de la llamada. Para simular una llamada no necesitas pulsar el marcador.
2. Entra con distrito01. Abre Citas, selecciona la misma fecha y consulta la cita. Al usar «Dejar pendiente» se libera el horario y la ficha vuelve al inicio de la lista de la asesora si sigue habilitada. Si la cita se llevó a cabo, registra asistentes y selecciona «Validar cita».
3. Entra con validador01 y filtra Contactos por revisión pendiente. Completa la información de un asistente y revisa la sección. Usa Mérida y 309 para hacer una prueba del distrito 1. Puedes dejar la CURP y el RFC sin llenar.
4. Con coordinacion01 abre Reporte diario. Compara el folio de la llamada y la fecha que se acordó. Abre Reporte ejecutivo para ver las gráficas y exportar a PDF o CSV.
5. Con admin01 entra en Administración → Usuarios para asignar perfiles y distritos. Desde Contactos también puedes abrir Secciones y Cumpleaños.

## Interpretar los reportes

| Informe | Fecha que utiliza | Qué cuenta |
| --- | --- | --- |
| Diario de llamadas | Día en que se registró el resultado de la llamada | Folios, llamadas con cita y reagendas. La fecha acordada se conserva en el detalle. |
| Ejecutivo | Fecha programada de cada reunión | Sesiones, distribución por distrito, asistentes previstos por día y acumulados en el intervalo. |
| Mapa | Fecha de las sesiones realizadas | Sesiones validadas que ya comenzaron. Las que carecen de coordenadas se agrupan en «Sin ubicación». |

Una cita registrada el lunes para celebrarse el jueves cuenta en las llamadas del lunes y en la agenda del jueves. Si se valida y ya llegó su hora, el mapa la incluye el jueves. El total previsto suma la estimación de cada reunión. Para revisar los nombres capturados, entra al pase de asistencia.

## Mapa de sesiones

Abre **Mapa de sesiones** en el menú de reportes. En el calendario del administrador está en Administración. Puedes abrir el [mapa local](http://127.0.0.1:8000/gestion/mapa/). El responsable de distrito consulta su propio distrito. La coordinación de asesoras y el administrador pueden filtrar por cualquiera.

- El mapa considera citas validadas con estado interno `realizada` y hora de inicio ya transcurrida en Mérida. Se excluyen las canceladas, las pendientes de reagendar y las inasistencias.
- Usa los dos límites de fecha, los botones Hoy, 7 días, 30 días o Todo y el filtro de distrito. Los límites son inclusivos. Al abrir se muestran los últimos 30 días. El dato de asistentes previstos suma lo planeado en esas sesiones, aunque falte la ubicación.
- Toca un punto para ver datos de la sesión y abrir la cita o Google Maps. El número de un marcador indica que hay varias sesiones en las mismas coordenadas. Usa los folios para cambiar entre ellas.
- Para ubicar las faltantes, abre **Sin ubicación** y selecciona **Agregar ubicación**. En el lugar de la cita puedes usar el GPS. Desde otro sitio captura latitud y longitud en grados decimales. Revisa el punto, pulsa **Guardar ubicación** y vuelve al mapa. No se calcula una ubicación aproximada desde el distrito, la sección o la dirección.
- El visor usa Leaflet 1.9.4, incluido con su licencia en `static/leaflet`. El navegador solicita las calles de la zona visible a [OpenStreetMap](https://www.openstreetmap.org/copyright). Se necesita conexión para esa capa. La aplicación coloca los puntos sobre el mapa localmente. Al abrir Google Maps se le entrega la ubicación elegida. Para una instalación de mayor volumen revisa la [política de uso de mapas](https://operations.osmfoundation.org/policies/tiles/) y configura un proveedor adecuado.

## Fotos en citas y pase de asistencia

1. Abre **Citas**, entra en una cita y busca **Fotos de la cita**. Para fotografiar una lista, entra en **Registrar asistencia** y usa **Fotos de asistencia**. Cada galería es independiente.
2. Elige **Abrir cámara**, autoriza el acceso y pulsa **Tomar foto**. Puedes cambiar entre cámaras compatibles o cerrar la cámara. Solo se solicita video, sin micrófono. La vista en vivo necesita [HTTPS o el entorno local](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia). Una dirección HTTP de la red local puede impedir el uso de la cámara. Si no se abre, usa el selector de imágenes o la cámara del dispositivo cuando esté disponible.
3. **Subir fotos** admite JPG, PNG o WebP de hasta 16 MB por archivo. Selecciona hasta cuatro por envío y diez por galería. Revisa las vistas previas, quita cualquier imagen incorrecta y pulsa **Guardar foto** o **Guardar fotos** antes de salir. Las imágenes se ajustan a un máximo de 2304 píxeles por lado y se guardan en JPEG de hasta 2 MB sin los metadatos EXIF. Para una lista manuscrita comprueba que el texto siga siendo legible.
4. Toca una foto guardada para ampliarla o descargarla. El autor con acceso vigente y el administrador tienen la opción de eliminar con confirmación. Las fotos se vinculan a la cita, incluso si se cambia la fecha. Las citas canceladas o por reagendar no permiten subir fotos nuevas.
5. La foto de asistencia no da de alta personas por sí sola. En una foto guardada de esa galería puedes usar **Extraer texto** si tienes Tesseract instalado. Revisa el resultado y guárdalo para validación. Si solo necesitas transcribir y descartar el escaneo, usa la carga temporal del apartado **Escanear lista**.

**Privacidad y copias de seguridad.** Limita las imágenes a lo necesario y cuenta con autorización. Evita capturar documentos, teléfonos o personas ajenas a la reunión. La carpeta `fotos_privadas` se crea al guardar la primera imagen, junto a `manage.py`, en ambos motores. El acceso se valida en el servidor en cada solicitud. No publiques esa carpeta, no le asignes una URL estática y restringe las copias de seguridad. Evita exponer el directorio del proyecto mediante un servidor de archivos. Ajusta el límite del proxy al tamaño total de las imágenes que admita tu instalación. Define quién debe conservar las fotos y por cuánto tiempo.

## Importar contactos

Entra con el validador o el administrador. Selecciona Contactos → Importar Excel o CSV → Revisar archivo. Comprueba los totales, luego pulsa Confirmar importación. Se comprueba la identidad del archivo y del usuario durante 15 minutos. Si la vista previa vence debes repetirla.

- Se admite Excel .xlsx o CSV de hasta 8 MB y 10,000 filas por carga. Para archivos antiguos .xls, guarda una copia en formato .xlsx. En CSV se admiten UTF-8 y Windows-1252, con coma, tabulador o punto y coma. Hay un ejemplo descargable en la pantalla de importación.
- AMIGAS SI identifica a quienes indicaron interés. AMIGAS (NO) conserva la información de quienes no desean contacto. En CSV la columna Interés admite Sí, No o vacío. La negativa bloquea ese celular incluso si hay una segunda ficha con autorización.
- Se conservan los valores de las columnas reconocidas, la pestaña y el número de fila para cotejo. Se leen los celulares numéricos de Excel sin aplicar formatos de fecha. Los números inválidos o ambiguos quedan para revisión.
- Cada fila entra sin validar y con autorizaciones desmarcadas. El interés en una cita no otorga permiso para enviar felicitaciones. Anota la referencia de la autorización correspondiente al canal.
- Los campos admiten Nombre completo o Nombres, Primer apellido, Segundo apellido, Celular, Dirección, Sección electoral, Municipio, Fecha de nacimiento, Fecha de registro, Registrado por, Distrito, Interés, CURP y RFC. Para fechas de texto utiliza AAAA-MM-DD o DD/MM/AAAA.
- Al dividir un nombre completo se proponen los últimos dos elementos como apellidos cuando hay al menos tres. Revisa nombres compuestos, orden invertido y apellidos únicos. Los identificadores parciales se actualizan al editar la ficha. El signo ? marca lo desconocido. Son estimaciones que el validador debe cotejar con documentos. El sistema no consulta RENAPO ni SAT, no calcula la homoclave y no deduce sexo o lugar de nacimiento del domicilio.
- La firma de cada fila incluye hoja, posición y datos reconocidos. Volver a cargar el mismo archivo omite las filas idénticas. Reordenar filas o editar valores puede producir fichas nuevas. Revisa los avisos de teléfono repetido antes de aprobarlas. No se fusionan personas únicamente por compartir número.

## Secciones electorales

La referencia inicial procede del [anexo 3b del acuerdo INE/CG874/2022 publicado por el IEPAC](https://iepac.mx/public/geografia-electoral/2022/Anexo_3b_YUC_Descriptivo_Distritos_locales_Cabeceras.pdf). Contiene 1,141 correspondencias para 21 distritos locales. Para Mérida se incluyen 487 secciones de los distritos 1 a 9. Estos nueve se habilitan inicialmente. El resto se puede activar en Distritos.

La referencia es de noviembre de 2022 y puede haber secciones nuevas o modificadas. Contrasta los casos dudosos con el [sistema de consulta del INE](https://cartografia.ine.mx/sige8/estadisticos-Geoelectorales). El administrador puede buscar o actualizar el municipio y la sección en Secciones, indicando fuente y fecha. Los contactos cuyo distrito cambie vuelven a revisión. Las reuniones ya agendadas mantienen su asignación hasta que se revisen.

## Llamadas y citas

- Llamar abre el marcador de un dispositivo compatible. Abrir chat en WhatsApp aparece con autorización de ese canal y abre un enlace manual sin mensaje prellenado. En una computadora, la llamada debe iniciarse dentro de una aplicación que permita llamadas. La agenda no marca automáticamente ni verifica que se haya producido una conversación.
- El registro explícito del resultado crea el folio de llamada. El reporte diario agrupa por la fecha de captura en Mérida y distingue citas nuevas y reagendadas. El detalle conserva la fecha convenida aunque la reunión se mueva o se cancele.
- La prioridad es por reagendar, interés reciente durante los últimos 30 días incluyendo hoy y resto por orden de ingreso. Cuando falta la fecha original se usa la fecha de alta. Los resultados «Volver a llamar» y «Sin respuesta» conservan la ficha e indican la última llamada. «Número incorrecto» retira la ficha para revisión.
- «Por confirmar» ocupa horario. «Dejar pendiente» libera el espacio y lo devuelve a la asesora bajo las condiciones de validación y autorización del distrito. «Validada» equivale al estado realizada en los reportes. El total de asistentes previstos es una suma de previsiones por sesión, distinto del registro nominal de asistencia.
- Abre la ficha para buscar la dirección en Google Maps. Guarda las coordenadas manualmente o pulsa Usar mi ubicación desde el lugar de la cita. El GPS necesita permiso del navegador y acceso mediante HTTPS o localhost. Al abrir el mapa se comunica la dirección o el punto seleccionado a Google. La agenda no hace seguimiento continuo.

## Registro de asistencia y OCR

El responsable registra asistentes con el teléfono, tableta o computadora. La captura individual permite solo el nombre. Todas las altas pasan a validación. Para papel, abre Lista para imprimir en la ficha, imprime a tamaño carta y captura una imagen nítida. Desde Registrar asistencia puedes subir archivos PNG, JPG o PDF de hasta 8 MB, 20 megapíxeles por imagen o cuatro páginas por PDF.

El OCR requiere instalar Tesseract en el equipo donde corre Django. Es opcional para las demás funciones. Se busca en PATH o en la ruta normal de Windows. Si hace falta, define TESSERACT_CMD en .env con la ruta completa al ejecutable y reinicia el servidor. Instala el idioma español. El código usa inglés como alternativa cuando no encuentra español.

En Ubuntu puedes instalar el motor y su idioma con el siguiente comando.

~~~sh
sudo apt install tesseract-ocr tesseract-ocr-spa
~~~

El procesamiento es local. Se probó con texto impreso de muestra en JPG, PNG y PDF. No se incluye un modelo especializado para manuscritos. Revisa todos los renglones, quita encabezados y numeración, y separa columnas cuando haga falta. También puedes pegar la lista a mano. El formato opcional por línea es «Nombres | Primer apellido | Segundo apellido | Celular | Sí o No». Puedes omitir las dos últimas columnas. Si deseas indicar interés sin teléfono, deja vacía la cuarta columna. Confirma la revisión y guarda. La entrada temporal de «Escanear lista» se descarta después de la lectura. Si capturaste una imagen mediante «Guardar foto», se conserva en su galería hasta que la retires.

## Cumpleaños a las 08:00

En Cumpleaños el administrador modifica la plantilla y puede usar la variable {nombre}. El proceso solo prepara borradores de contactos validados con fecha coincidente, distrito activo y autorizaciones de WhatsApp y de felicitación. La negativa de contacto tiene prioridad. El proceso evita repetir un borrador para una misma persona y fecha. El 29 de febrero solo coincide en años bisiestos. El envío está desactivado. No hay credenciales de Meta, servicios de mensajería ni llamadas automáticas.

Para preparar los borradores de hoy en Windows, desde la carpeta de la instalación correspondiente ejecuta lo siguiente.

~~~bat
.venv\Scripts\python.exe manage.py cumpleanos
~~~

Para programar el proceso, ejecuta una sola vez programar_cumpleanos.bat desde la instalación que deba trabajar a diario. Registra una tarea a las 08:00, hora de la computadora, para el usuario con sesión iniciada. Comprueba que el equipo esté en horario de Mérida. Revisa el resultado en Programador de tareas. El instalador general no registra la tarea. Cada ejecución lee el motor actualmente configurado en `.env` y las variables de su proceso.

Si Windows impide ejecutar el script, configura el Programador de tareas con un desencadenador diario a las 08:00. El programa será la ruta absoluta a .venv\Scripts\python.exe, los argumentos serán manage.py cumpleanos y la carpeta de inicio será la que contiene manage.py. Verifica el primer resultado con «Ejecutar». Para retirarla, elimina la tarea cuyo nombre empieza por AgendaCentralizada-Cumpleanos.

En un servidor Linux con hora de Mérida puedes usar cron. Ajusta la ruta del ejemplo.

~~~sh
0 8 * * * cd /srv/AgendaCentralizada && .venv/bin/python manage.py cumpleanos
~~~
