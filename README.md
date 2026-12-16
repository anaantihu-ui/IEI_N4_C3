# Plataforma de Voluntariados y Actividades Comunitarias

Proyecto de Programación Backend: API REST para organizaciones sociales, actividades,
voluntarios, coordinadores, inscripciones, asistencia, recursos e incidencias.
Desarrollado con Django y Django REST Framework, mediante ModelViewSet y Router.
Incluye historial de cambios, permisos por organización, filtros e indicadores.

## Evaluación 4: autenticación, permisos y documentación

La web utiliza `LoginRequiredMixin` y `PermissionRequiredMixin`. La API también
comprueba los permisos Django `view`, `add`, `change` y `delete`. Se exige tanto
el permiso asignado como el rol y el ámbito de organización correspondiente.
Retirar un permiso bloquea la operación con 403; volver a concederlo la habilita
en la siguiente solicitud. Los grupos se administran en `/web/grupos/`.

- [Implementación, verificaciones y pasos de actualización](docs/EVALUACION_4.md).
- [Capturas obligatorias y preparación del PDF](docs/GUIA_EVIDENCIAS.md).
- [Cinco preguntas para la defensa individual](GUIA_DEFENSA.md).

El PDF [evidencias.pdf](evidencias.pdf) reúne las capturas reales de la Evaluación 4
(E01–E22) y la ejecución completa de las 98 pruebas sobre MariaDB 10.4.32 en Windows
([registro](docs/evidencias/mariadb-evaluacion4-tests.txt)). El PDF anterior de la
Evaluación 3 se conserva en [evidencias-evaluacion3.pdf](docs/evidencias/evidencias-evaluacion3.pdf).

## Evaluación 3: interfaz web

La plataforma ahora incluye formularios HTML y CRUD mediante ListView, DetailView,
CreateView, UpdateView y DeleteView para las diez entidades operativas.

- Web: `http://127.0.0.1:8000/web/ingresar/`.
- API REST: `http://127.0.0.1:8000/api/`.
- Swagger: `http://127.0.0.1:8000/swagger/`.
- ReDoc: `http://127.0.0.1:8000/redoc/`.
- Esquema JSON: `http://127.0.0.1:8000/swagger.json`.
- Esquema YAML: `http://127.0.0.1:8000/swagger.yaml`.
- Grupos: `http://127.0.0.1:8000/web/grupos/` (administrador).
- Auditoría: `http://127.0.0.1:8000/web/auditoria/` (administrador y coordinador, solo lectura).
- [Guía para documentar y probar la API](docs/DOCUMENTACION_API.md).
- [Integración de grupos, auditoría y actualización con cambios locales](docs/INTEGRACION_LOCAL.md).
- La raíz `/` redirige a la bienvenida pública `/web/`. La web usa la misma base y reglas que la API.
- Consulta [la guía de Evaluación 3](docs/EVALUACION_3.md) para archivos, rutas,
  permisos, demostración y pruebas.

Esta implementación se entrega en **implementacion/voluntariados**. La rama
`main` conserva otra versión y no contiene estas mismas rutas.

## Obtener esta implementación

```powershell
git clone --branch implementacion/voluntariados https://github.com/anaantihu-ui/IEI_N4_C3.git
cd IEI_N4_C3
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Requisitos: Python 3.11 o 3.12 y MariaDB 10.4.32 (también MySQL 8.0).
Esta entrega local utiliza Django 4.2.30, compatible con MariaDB 10.4.
Django 5.2 requiere MariaDB 10.5 o superior. Django 4.2 terminó su soporte
el 7 de abril de 2026: para desplegar en producción, actualizar primero
el servidor de base de datos y volver a una versión mantenida de Django.
Ver [guía Windows y phpMyAdmin](docs/INSTALACION_WINDOWS.md). En Ubuntu, antes de instalar las
librerías Python: `sudo apt install python3-venv python3-dev default-libmysqlclient-dev build-essential pkg-config`.

## Base de datos y entorno

1. Inicia MySQL y ejecuta los scripts SQL como administrador (por ejemplo desde phpMyAdmin):
   - `sql/01_crear_base_datos.sql`: crea la base de datos `voluntariados`.
   - `sql/02_crear_usuario_permisos.sql`: crea el usuario `voluntariados_app` y asigna permisos.
   *(También se conserva `crear_base_datos.sql` en la raíz para compatibilidad con scripts de verificación).*
2. El `.env` y `.env.example` entregados coinciden con los scripts: conexión TCP a 127.0.0.1:3306.
   Para esta demostración académica local, ambos archivos tienen configurado `DJANGO_DEBUG=True`
   para facilitar la visualización inmediata de los estilos CSS y depuración en el entorno del estudiante.
   **Nota de seguridad:** `DEBUG=True` es exclusivo para desarrollo y demostración local; en un entorno
   de producción real debe establecerse estrictamente en `False`.
3. Las tablas se crean con Django:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Abre http://127.0.0.1:8000/web/ para la bienvenida pública y http://127.0.0.1:8000/web/ingresar/ para iniciar sesión.
La API REST continúa disponible bajo http://127.0.0.1:8000/api/.

La consigna exige incluir `.env`. Para datos privados, copia `.env.example` a
`.env.local` y el SQL a `crear_base_datos_local.sql`; cambia las contraseñas en
ambos archivos. Están excluidos de Git. Genera tu propia `DJANGO_SECRET_KEY` con:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

`settings.py` lee las claves con python-decouple. Las variables del sistema tienen
prioridad; si existe `.env.local`, reemplaza la lectura de `.env`. Una copia local
antigua puede apuntar a otra base: revísala al actualizar el proyecto.

El SQL conserva la contraseña de un usuario ya existente. Si la conexión falla,
comprueba su contraseña localmente; no vuelve a poner una contraseña pública.
Solo concede permisos sobre `voluntariados` y no toca `incidencias`. Además,
settings.py rechaza un DB_NAME distinto de voluntariados y un DB_TEST_NAME
distinto de test_voluntariados. No hay cambio automático a SQLite si falla MySQL.

## Datos para practicar

Con las migraciones aplicadas y tu superusuario creado:

```powershell
python manage.py crear_demo --administrador TU_NOMBRE_DE_SUPERUSUARIO
```

El comando pide una contraseña para `coordinador_demo` y `voluntario_demo`. Crea
una organización ficticia de Temuco, categoría, ubicación, actividad futura y recurso.
Al repetirlo conserva las cuentas y registros existentes; no cambia sus contraseñas.
Para ejecución automatizada se puede usar `DEMO_PASSWORD` y `--noinput`.
No carga información real. Si la actividad demo ya pasó, crea una nueva por la API.

## Endpoints y permisos

Con sesión o Basic Auth se requiere el permiso Django de cada operación, además
de las reglas de la tabla. La consulta anónima de organizaciones activas, categorías
y actividades públicas continúa disponible; no incluye indicadores ni auditoría.

Cada entidad operativa tiene GET de lista/detalle, POST, PUT, PATCH y DELETE.
Los permisos y las reglas de integridad pueden rechazar una operación; el CRUD
no autoriza a borrar registros históricos con dependencias.

| Ruta bajo `/api/` | Quién consulta | Quién modifica |
|---|---|---|
| `organizaciones/` | Público: organizaciones activas | Administrador |
| `categorias/` | Público | Administrador |
| `perfiles/` | Administrador o el propio titular | Administrador crea/elimina; titular actualiza sus datos y contraseña |
| `ubicaciones/` | Administrador y coordinador de la organización | Administrador y coordinador de la organización |
| `actividades/` | Público: publicadas y públicas; miembros: internas; coordinador: sus borradores | Administrador y coordinador de la organización |
| `inscripciones/` | Administrador, coordinador de la actividad o voluntario titular | Los mismos, según las reglas de inscripción |
| `asistencias/` | Administrador, coordinador de la actividad o voluntario titular | Administrador y coordinador de la actividad |
| `recursos/` | Administrador y coordinador de la organización | Los mismos |
| `asignaciones/` | Administrador y coordinador de la actividad | Los mismos |
| `incidencias/` | Administrador, coordinador de la actividad o reportante | Participante reporta; coordinador gestiona resolución |
| `auditoria/` | Administrador; coordinador consulta su organización, sin historiales de perfiles | Solo lectura; generación automática |

Administrador significa una cuenta Django con `is_superuser=True`. Los demás
roles están en `Perfil`. El administrador crea cuentas mediante `/api/perfiles/`,
con `username`, `password`, `rol` y, para coordinadores, `organizacion`.
Las contraseñas usan el hash de Django y no aparecen en respuestas ni auditorías.
La API no expone un campo para convertir una cuenta en superusuario.

Los permisos directos y los de todos los grupos se suman. Los grupos del sistema
conservan su nombre y su asignación automática por rol; el administrador puede
editar sus permisos. `migrate`, el login y la carga demo no reponen permisos que
se hayan retirado de un grupo existente. Un superusuario tiene todos los permisos:
usa una cuenta coordinadora o voluntaria para demostrar restricciones.

En Postman usa Basic Auth con una cuenta Django; en el navegador usa la sesión
iniciada en `/api-auth/login/`. Fuera del entorno local debe utilizarse HTTPS.
El administrador Django permite inspeccionar entidades del dominio; sus escrituras
se realizan por la API para conservar validaciones y auditoría.

## Ejemplo de CRUD

Con el superusuario, crea una categoría que todavía no use ninguna actividad:

```http
POST /api/categorias/
Content-Type: application/json

{"nombre":"Apoyo educativo","descripcion":"Actividades de aprendizaje"}
```

La respuesta 201 devuelve un `id`. Usando ese identificador:

| Método y ruta | Cuerpo | Resultado esperado |
|---|---|---|
| GET `/api/categorias/` | Sin cuerpo | 200, lista paginada |
| GET `/api/categorias/ID/` | Sin cuerpo | 200, detalle |
| PUT `/api/categorias/ID/` | `{"nombre":"Educación comunitaria","descripcion":"Descripción completa"}` | 200 |
| PATCH `/api/categorias/ID/` | `{"descripcion":"Descripción corregida"}` | 200 |
| DELETE `/api/categorias/ID/` | Sin cuerpo | 204 si no tiene dependencias |
| GET `/api/categorias/ID/` | Sin cuerpo, después del borrado | 404 |

Para inscribirte con `voluntario_demo`, consulta `/api/actividades/` y envía:

```json
{"actividad": 1}
```

A `/api/inscripciones/`. Reemplaza 1 por el ID real; el voluntario se infiere de la
sesión. Para cancelar antes del inicio: PATCH `/api/inscripciones/ID/` con
`{"estado":"cancelada"}`. Repetir el POST no crea una inscripción duplicada.

## Búsquedas e indicadores

- `/api/actividades/?search=Temuco&estado=publicada&ordering=inicio`
- `/api/actividades/?organizacion=1&categoria=1&desde=2026-12-01T00:00:00Z&hasta=2027-01-01T00:00:00Z`
- `/api/actividades/indicadores/` (administrador o coordinador).
- `/api/auditoria/?entidad=actividad&objeto_id=1`

Las listas se paginan en bloques de 50; usa `?page=2`. Los indicadores incluyen
actividad por estado, inscripciones recientes y por mes, voluntarios distintos,
asistencias, horas, ocupación, recursos en uso e incidencias pendientes. Los filtros
aplicados a actividades delimitan también los indicadores. Un coordinador solo
obtiene indicadores de su propia organización.

## Validación y pruebas

Para MySQL, ejecuta también `scripts/permisos_pruebas.sql` como administrador.
Autoriza la creación y eliminación de `test_voluntariados`, separada de la base
normal. No concede permisos globales. Luego:

```powershell
python scripts/verificar_entrega.py
python manage.py check --database default
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test --noinput -v 2
```

Alternativa SQLite, seleccionada explícitamente:

```powershell
$env:DB_ENGINE="sqlite"
python manage.py migrate
python manage.py test --noinput -v 2
Remove-Item Env:DB_ENGINE
```

Las pruebas concurrentes requieren MySQL porque SQLite no ofrece los mismos
bloqueos de filas. Consulta los resultados reales en [docs/VERIFICACION.md](docs/VERIFICACION.md).

## Para qué sirve cada archivo

| Archivo | Función |
|---|---|
| `manage.py` | Ejecuta los comandos Django: migrate, test, createsuperuser y runserver. |
| `requirements.txt` | Fija las dependencias de esta entrega compatible con MariaDB 10.4. |
| `.env` / `.env.example` | Valores públicos ficticios exigidos por la evaluación. |
| `.env.local` | Configuración privada de tu computador; no se entrega por Git. |
| `.gitignore` | Excluye claves privadas, entorno virtual y bases SQLite locales. |
| `crear_base_datos.sql` | Crea voluntariados y concede permisos limitados al usuario de aplicación. |
| `scripts/permisos_pruebas.sql` | Autoriza solo la base desechable de pruebas. |
| `drf/settings.py` | Lee variables, configura MariaDB, apps, autenticación y paginación. |
| `drf/urls.py` | Conecta API, web, documentación e inicio de sesión. |
| `drf/api_docs.py` | Publica Swagger, ReDoc y el contrato JSON solo de la API. |
| `comunidad/schema.py` | Describe permisos, filtros, errores y respuesta de indicadores. |
| `comunidad/test_schema.py` | Valida el contrato, las rutas y la privacidad al documentar. |
| `comunidad/models.py` | Define entidades, relaciones y restricciones de la base. |
| `comunidad/migrations/0001_initial.py` | Instrucciones versionadas que crean tablas y restricciones. |
| `comunidad/serializers.py` | Convierte JSON y valida datos y reglas de negocio. |
| `comunidad/access.py` | Funciones comunes de roles, visibilidad y autorización. |
| `comunidad/views.py` | CRUD con transacciones, bloqueos, auditoría e indicadores. |
| `comunidad/urls.py` | Router que asigna rutas a cada ViewSet. |
| `comunidad/admin.py` | Consulta administrativa del dominio; escrituras mediante API. |
| `comunidad/tests.py` | Pruebas CRUD, permisos, reglas, auditoría y concurrencia. |
| `comunidad/management/commands/crear_demo.py` | Genera datos ficticios para practicar. |
| `scripts/verificar_entrega.py` | Revisa archivos, coherencia SQL/.env y exclusiones Git. |
| `drf/asgi.py` / `drf/wsgi.py` | Puntos de entrada del servidor para ejecutar Django. |
| `comunidad/apps.py` / `__init__.py` | Registro de la aplicación y paquetes Python. |
| `docs/INSTALACION_WINDOWS.md` | Pasos en phpMyAdmin, PowerShell, pruebas y capturas. |
| `docs/VERIFICACION.md` | Resultados comprobados y limitaciones de esta revisión. |
| `GUIA_DEFENSA.md` | Cinco preguntas y respuestas para la defensa individual. |

## Archivos para la evaluación

- Modelo y migración: `comunidad/models.py`, `comunidad/migrations/0001_initial.py`.
- API: `comunidad/serializers.py`, `comunidad/views.py`, `comunidad/urls.py`, `drf/urls.py`.
- Conexión: `crear_base_datos.sql`, `.env`, `drf/settings.py`.
- Reglas y diseño: [docs/MODELO_Y_REGLAS.md](docs/MODELO_Y_REGLAS.md).
- Preguntas de preparación: [GUIA_DEFENSA.md](GUIA_DEFENSA.md).

Entrega el enlace de la rama que contiene esta implementación y su commit, o
integra el PR antes de entregar el enlace de `main`. Demuestra las operaciones
por API en tu equipo y responde las cinco preguntas individuales.
