# Evaluación 4: seguridad, autenticación, permisos y documentación

Esta revisión adapta la rama `implementacion/voluntariados` a los requisitos de
los documentos “Instrucciones_Evaluacion_04.pdf” y “Rúbrica_Evaluación_04.pdf”
facilitados por la estudiante. Es acumulativa: conserva modelos, migraciones,
API REST, CRUD web, auditoría, entorno y scripts SQL.

## Problema corregido

En 01c7e65 existían grupos y permisos almacenados, pero la autorización del CRUD
dependía del perfil. Se reprodujo que un coordinador sin `add_recurso` aún podía
crear recursos: POST web 302 y POST API 201 con persistencia real en SQLite temporal.

Ahora ambas entradas exigen el permiso Django correspondiente. La web utiliza
`PermissionRequiredMixin` junto con `LoginRequiredMixin`. La API aplica `Acceso`.
Las validaciones por perfil, propietario y organización siguen restringiendo la
operación: tener permiso de cambiar no permite modificar registros ajenos.

| Operación | Web | API | Ejemplo de permiso |
|---|---|---|---|
| Consulta | Lista y detalle | GET, HEAD y metadatos OPTIONS | `comunidad.view_recurso` |
| Crear | GET formulario y POST | POST | `comunidad.add_recurso` |
| Modificar | GET formulario y POST | PUT / PATCH | `comunidad.change_recurso` |
| Eliminar | GET confirmación y POST | DELETE | `comunidad.delete_recurso` |

La consulta anónima de los catálogos y actividades públicos existentes se mantiene.
Una cuenta autenticada necesita `view` para consultar por API; salir de sesión solo
permite ver el subconjunto público, nunca recursos privados, indicadores o auditoría.
La auditoría sigue siendo de solo lectura aunque se concedan permisos de escritura.

## Grupos y administración de permisos

- `/web/grupos/` es exclusivo de superusuarios. Permite CRUD de grupos personalizados,
  asignación de usuarios y edición de permisos, con registro de auditoría.
- Administradores, Coordinadores y Voluntarios son grupos del sistema. Sus nombres
  y usuarios se protegen; la pertenencia se sincroniza con el perfil. **Sus permisos
  sí pueden editarse** para conceder o retirar operaciones.
- Los permisos directos y los de todos los grupos se suman. Quitar una casilla no
  deniega la acción si el mismo permiso sigue concedido por otra vía.
- Crear un grupo por primera vez asigna sus permisos iniciales. Repetir migrate,
  iniciar sesión o cargar datos demo conserva los permisos de grupos ya existentes.
- Los permisos cambian el acceso en la siguiente solicitud, sin reiniciar el servidor
  ni cerrar la sesión. No se hacen cambios de roles mediante pertenencia manual.
- Los nuevos grupos Coordinadores incluyen `change_perfil` para editar el perfil propio.
  En una instalación existente, el administrador debe concederlo si lo necesita;
  la actualización respeta la configuración previa y no restaura permisos revocados.

Los superusuarios siempre tienen todos los permisos Django. Demuestra la denegación
con un coordinador o voluntario y administra permisos desde otra sesión.

## Matriz de implementación

| Criterio | Implementación / evidencia técnica |
|---|---|
| Proyecto acumulativo y funcionalidades previas | Modelos, migración inicial, diez CRUD REST/web, validaciones, auditoría e indicadores; suites existentes. |
| Login y logout | LoginView y LogoutView; logout solo POST con CSRF. |
| Protección y LoginRequiredMixin | EntidadMixin, AuditoriaWebMixin y AdminRequiredMixin; anónimo redirigido al login. |
| Sesiones | SessionMiddleware, AuthenticationMiddleware y SessionAuthentication; pruebas de renovación e invalidación de sesión. |
| PermissionRequiredMixin | Comprobación de permiso por operación en las CBV web. |
| Permisos CRUD y restricciones | Acceso en API y comprobaciones compartidas en web_services; concesión/revocación probadas con persistencia. |
| Grupos y usuarios en grupos | GrupoForm, CBV, señales y pertenencia automática por rol. |
| Administración de permisos | Edición por superusuario en /web/grupos/, efecto observable y auditado. |
| Variables, SECRET_KEY y credenciales BD | Configuración con python-decouple; .env/.env.example demo y .env.local privado. |
| .gitignore | Excluye .env.local, entorno virtual y archivos privados; verificador de entrega. |
| Swagger, ReDoc y OpenAPI | drf-yasg; JSON y YAML; permisos por operación, filtros, respuestas y validación del contrato. |
| PDF obligatorio | [evidencias.pdf](../evidencias.pdf) actualizado con capturas reales (E01–E22) en Windows y MariaDB 10.4.32; PDF previo en [evidencias-evaluacion3.pdf](evidencias/evidencias-evaluacion3.pdf). |
| Defensa individual | GUIA_DEFENSA.md: cinco preguntas nuevas y repaso acumulativo. |

La matriz identifica código y pruebas; no certifica una calificación ni que la
instalación del estudiante esté actualizada.

## Archivos principales

| Archivo | Cambio |
|---|---|
| `comunidad/access.py` | Nombre de permisos y valores iniciales de grupos sin restaurar revocaciones. |
| `comunidad/views.py` | Autorización CRUD de API por permisos Django antes de ejecutar operaciones. |
| `comunidad/web_services.py` | Permisos efectivos para menú, botones y operaciones compartidas. |
| `comunidad/web_views.py` | PermissionRequiredMixin y edición de permisos de grupos del sistema. |
| `comunidad/forms.py` | Permisos editables; nombre y miembros protegidos en grupos del sistema. |
| `comunidad/schema.py`, `drf/api_docs.py` | Documentación del permiso requerido por operación. |
| `comunidad/test_permisos.py` | Pruebas de revocación/concesión, ámbito, sesiones y CSRF. |

No cambian las tablas, SQL ni versiones de dependencias. No se genera una migración
vacía; `makemigrations --check --dry-run` debe informar que no hay cambios.

## Actualizar y verificar en Windows

1. Si tienes cambios locales, sigue primero el respaldo descrito en
   [INTEGRACION_LOCAL.md](INTEGRACION_LOCAL.md). No apliques un stash completo encima
   de la integración publicada. Conserva tus cambios pendientes de README/settings.
2. En PowerShell, dentro de la copia verificada y con el árbol de trabajo limpio:

   ```powershell
   Set-Location "C:\Users\Home\.gemini\antigravity\scratch\IEI_N4_C3"
   git status --short --branch
   git remote get-url origin
   git fetch origin
   git pull --ff-only origin implementacion/voluntariados
   git log -1 --oneline
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m pip check
   ```

3. Inicia MySQL en XAMPP. Apache se necesita si abres phpMyAdmin, no para el servidor
   Django. Conserva .env.local con tu configuración; nunca lo publiques.

   ```powershell
   .\.venv\Scripts\python.exe manage.py check
   .\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py showmigrations
   ```

4. Para pruebas MariaDB, concede únicamente los permisos de `scripts/permisos_pruebas.sql`
   sobre `test_voluntariados`. Django crea y elimina esa base durante los tests:
   debe estar reservada para pruebas, sin datos que conservar. No uses `incidencias`.

   ```powershell
   .\.venv\Scripts\python.exe manage.py test comunidad -v 2
   .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
   ```

5. Sigue [GUIA_EVIDENCIAS.md](GUIA_EVIDENCIAS.md) para demostrar permisos y generar
   el PDF. Cada captura debe mostrar la URL; acompaña el flujo con registros de
   consola/servidor visibles y no muestres contraseñas ni cookies.

## Comprobaciones de esta revisión

Revisión del 13 de diciembre de 2026, sobre 01c7e65 y los cambios de esta entrega.
Los resultados ejecutados se registran en [evaluacion4-tests.txt](evidencias/evaluacion4-tests.txt).
El entorno de verificación es Linux, Python 3.12.16, Django 4.2.30, DRF 3.16.1,
drf-yasg 1.21.18 y SQLite temporal. La comprobación en Windows y MariaDB 10.4.32
queda pendiente; los tests de bloqueo concurrente no se acreditan con SQLite.

| Comprobación ejecutada | Resultado observado |
|---|---|
| Suite completa | 98 pruebas: **95 aprobadas, 3 omitidas** por requerir MySQL/MariaDB. |
| Nuevas pruebas de permisos y sesiones | 15 aprobadas, incluyendo concesión y revocación efectiva en web/API. |
| check | Sin problemas detectados. |
| makemigrations --check --dry-run | No changes detected. |
| Migraciones en SQLite en memoria | Aplicadas; migrate --check sin pendientes. Repetir migrate conserva el permiso retirado. |
| Contrato YAML | HTTP 200, validación con swagger-spec-validator y permiso de creación documentado. |
| pip check | Sin dependencias incompatibles en el entorno de ejecución existente. |
| scripts/verificar_entrega.py | Archivos, SQL, entorno público y exclusiones coherentes. |

Las pruebas comprueban respuestas HTTP, persistencia, 403 sin cambios en datos,
auditoría, menú, restricciones de organización, login, logout, invalidación de sesión
y CSRF. No acreditan el JavaScript del navegador ni sustituyen capturas reales.
No se ha realizado una nueva instalación limpia ni accedido al XAMPP del estudiante.
El PDF anterior se conserva como referencia histórica en `docs/evidencias/evidencias-evaluacion3.pdf`.

## Verificación en Windows y MariaDB 10.4.32 (14 y 15 de diciembre de 2026)

Ejecución realizada en el equipo de entrega (`Windows PowerShell`, Python 3.11.9,
Django 4.2.30, MariaDB 10.4.32, base `voluntariados` y base aislada `test_voluntariados`):

- **Suite completa (`.\.venv\Scripts\python.exe manage.py test comunidad -v 2`):** **98 pruebas en 470.577 s — `OK` (0 omitidas)**, incluyendo las 3 pruebas de concurrencia (`ConcurrencyTests`) en MariaDB. Registro en [mariadb-evaluacion4-tests.txt](evidencias/mariadb-evaluacion4-tests.txt) y captura `E22` en [evidencias.pdf](../evidencias.pdf).
- **Evidencias manuales (`E01`–`E21` en `evidencias.pdf`):** conexión y arranque sin migraciones pendientes (`E01`), sesión de `coordinador_demo` y cierre de sesión (`E02`, `E11`), grupos y denegación `403` / restitución (`E03`–`E06`), CRUD web y REST de Recursos (`E07`–`E09`, `E13`–`E19`), auditoría conservada (`E10`), Swagger UI y ReDoc (`E12`, `E20`, `E21`).
