# Integración de cambios locales — 11 de diciembre de 2026

Este documento conserva el registro de la integración de 01c7e65. La revisión
posterior de [Evaluación 4](EVALUACION_4.md) aplica los permisos Django al CRUD y
permite editar los permisos de los grupos reservados, conservando nombre y usuarios.
Los resultados y comportamientos descritos aquí corresponden a la integración anterior.

Se integraron los cambios recibidos en `revision-local.txt` y `signals.py`,
reconstruidos sobre eed3373, con la documentación API publicada en 994f14f.
Se mantiene la aplicación `comunidad` de voluntariados.

## Resultado y archivos

| Archivo | Responsabilidad |
|---|---|
| `comunidad/access.py` | Roles y grupos reservados; permisos Django y pertenencia según el perfil. |
| `comunidad/signals.py` | Sincronizar grupos al guardar usuarios, perfiles y organizaciones; preparar cuentas existentes tras migrate. |
| `comunidad/apps.py` | Registrar esas señales al iniciar Django. |
| `comunidad/forms.py` | Formulario de grupos personalizados y campos de incidencias según el rol. |
| `comunidad/web_views.py` | CBV para CRUD de grupos con auditoría y consulta de eventos de solo lectura. |
| `comunidad/web_services.py` | Menú por rol y reutilización de filtros/permisos de la API en la web. |
| `comunidad/web_urls.py` | Rutas `/web/grupos/` y `/web/auditoria/`. |
| `comunidad/admin.py` | Inspección global del dominio y grupos solo para superusuarios; cambios de grupos por la web. |
| `comunidad/management/commands/crear_demo.py` | Preparar también los grupos de las cuentas de demostración. |
| `comunidad/test_grupos.py` | Trece pruebas de grupos, permisos, auditoría y filtros web. |
| `drf/urls.py` | Añadir `/swagger.yaml` al contrato JSON y a Swagger/ReDoc existentes. |
| `requirements.txt` | drf-yasg 1.21.18 y el validador de contratos declarado por separado. |

La documentación Swagger del parche y la ya publicada se consolidan en una sola
configuración. Se conservan las protecciones de introspección sin consultas al dominio,
los indicadores con su respuesta real, las contraseñas solo de entrada y PATCH parcial.

Los grupos reservados **Administradores**, **Coordinadores** y **Voluntarios** reflejan
`is_superuser` o `Perfil.rol`; no se renombran ni eliminan desde la web.
Cambiar un grupo manualmente no eleva el rol. Desactivar una cuenta, quitar el rol
administrador, modificar un perfil o desactivar su organización actualiza su grupo.
Los grupos personalizados conservan su CRUD para administradores; sus permisos
complementarios no reemplazan los controles por rol y organización de la plataforma.

La auditoría web reutiliza las restricciones de la API: el coordinador ve el ámbito
permitido de su organización y el voluntario no accede. Los eventos no se editan
ni se borran. Los parámetros de filtro inválidos devuelven 400, no un error 500.

No cambian los modelos ni las migraciones. Ejecutar `migrate`, incluso sin nuevas
migraciones, prepara los grupos y sincroniza las cuentas existentes mediante post_migrate.

## Verificado realmente

Ejecutado en un entorno Linux aislado del asistente con Python 3.12.16,
Django 4.2.30, DRF 3.16.1, drf-yasg 1.21.18 y SQLite temporal.

| Comprobación | Resultado |
|---|---|
| Suite completa | 83 pruebas: 80 aprobadas y 3 omitidas por requerir MySQL/MariaDB. |
| Grupos y auditoría nuevos | 13 pruebas aprobadas: CRUD, cambios de rol, restricciones, aislamiento y recuperación de grupos existentes. |
| Documentación API existente | 7 pruebas aprobadas con la nueva versión de drf-yasg. |
| check | Sin problemas. |
| makemigrations --check --dry-run | Sin cambios. |
| migrate y migrate --check | Aplicadas sin pendientes en SQLite en memoria; tres grupos creados. |
| `/swagger.yaml` | HTTP 200 y contrato válido con swagger-spec-validator. |
| pip check | Sin dependencias incompatibles en el entorno utilizado. |
| scripts/verificar_entrega.py | Archivos, entorno público, SQL y exclusiones Git coherentes. |

Salida de la suite: [integracion-local-tests.txt](evidencias/integracion-local-tests.txt).
Los clientes de pruebas verifican HTTP, permisos y persistencia, no el JavaScript
ni la apariencia visual de un navegador. La nueva dependencia se instaló en el
entorno existente; no se acredita una instalación completa desde cero.

**Pendiente en Windows:** instalar requirements, comprobar MariaDB 10.4.32,
ejecutar migrate, probar la suite MariaDB y revisar visualmente las páginas.
No se accedió al computador del estudiante ni se modificó su base `incidencias`.
Las evidencias MariaDB de otras revisiones se conservan como históricas.

## Actualizar una copia con cambios locales

El parche recibido no incluía los cambios locales de `README.md` y `drf/settings.py`
ni el PDF sin seguimiento. Su contenido no se ha revisado. Deben conservarse para
compararlos; no sobrescribas settings ni publiques credenciales para resolverlo.

1. Detén el servidor Django con Ctrl+C **en la terminal donde está ejecutándose**.
   Para guardar cambios con Git no necesitas encender XAMPP.
2. En otra terminal PowerShell, entra en la copia que verificaste:

   ```powershell
   Set-Location "C:\Users\Home\.gemini\antigravity\scratch\IEI_N4_C3"
   git status --short --branch
   git remote get-url origin
   ```

3. Confirma la rama `implementacion/voluntariados` y el remoto `anaantihu-ui/IEI_N4_C3`.
   Guarda los cambios y archivos nuevos en un respaldo **local de Git**:

   ```powershell
   git stash push --include-untracked -m "respaldo-local-antes-integracion"
   git stash list -1
   git status --short --branch
   ```

   Verifica que aparezca el respaldo y que ya no haya archivos M o ?? antes de seguir.
   Los archivos ignorados, como `.env.local` y `.venv`, permanecen donde están.
   El stash no se publica al hacer push. No lo borres: conserva README, settings
   y los archivos nuevos que requieren revisión posterior.

4. Con el árbol limpio, actualiza. Si algún comando falla, detente y revisa su mensaje;
   no uses reset --hard ni force para continuar.

   ```powershell
   git fetch origin
   git pull --ff-only origin implementacion/voluntariados
   git log -1 --oneline
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m pip check
   ```

   Si no existe ese intérprete, crea `.venv` con `py -3.12 -m venv .venv` primero.
   No hagas `stash pop` automáticamente: el código recibido ya está integrado y
   aplicarlo entero volvería a introducir duplicados y conflictos.

5. Conserva y compara por separado los cambios que no estaban en el parche.
   Este comando solo muestra diferencias, no aplica nada:

   ```powershell
   git --no-pager diff HEAD 'stash@{0}' -- README.md drf/settings.py
   ```

   No compartas esa salida si muestra claves. La configuración privada debe quedar
   en `.env.local`. Si el PDF estaba en el respaldo de archivos nuevos, recupera
   únicamente ese archivo con:

   ```powershell
   git restore --source='stash@{0}^3' -- crear_base_datos.pdf
   ```

   Estos comandos suponen que no has creado otro stash después del paso 3.
   El respaldo se mantiene disponible; revisa README/settings antes de dar por
   terminada la integración de tu copia local.

6. Inicia **MySQL** desde XAMPP para Django y **Apache** si usarás phpMyAdmin.
   Reutiliza tu configuración privada local y ejecuta:

   ```powershell
   .\.venv\Scripts\python.exe manage.py check
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py showmigrations
   .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
   ```

7. Abre `/web/ingresar/`, inicia sesión como administrador y visita `/web/grupos/`,
   `/web/auditoria/`, `/swagger/` y `/redoc/` en `http://127.0.0.1:8000`.
   Para las pruebas MariaDB prepara únicamente `test_voluntariados` según
   `scripts/permisos_pruebas.sql` y después ejecuta `manage.py test comunidad`.
   No ejecutes scripts de recreación o borrado sobre bases existentes.

Solicita revisión de las capturas de Git, migraciones y páginas sin mostrar claves;
solo esos resultados permiten confirmar que la actualización funciona en tu equipo.
