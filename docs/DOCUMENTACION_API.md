# Documentación y verificación de la API

La revisión de [Evaluación 4](EVALUACION_4.md) añade comprobación efectiva de
permisos Django. Cada operación documenta el permiso requerido; un 403 puede
deberse a su ausencia aunque el usuario tenga el rol correcto. Los permisos por
perfil y organización siguen siendo obligatorios.

Se adapta la documentación enseñada en `baileytorch/IEI_N4_C1` (commit `eec4839`)
al dominio de voluntariados. Se conserva la aplicación `comunidad`, sus modelos,
migraciones, roles, validaciones e historial. No se incorpora el modelo de biblioteca.

## Qué se agregó

| Ruta | Uso |
|---|---|
| `/swagger/` | Consultar y ejecutar operaciones autorizadas desde Swagger UI. |
| `/redoc/` | Leer los recursos, parámetros y respuestas en ReDoc. |
| `/swagger.json` | Descargar el contrato Swagger/OpenAPI 2.0. |
| `/swagger.yaml` | Descargar el mismo contrato en YAML. |

`drf-yasg==1.21.18` y `swagger-spec-validator==3.0.4` están incluidos en requirements.txt.
El validador se declara por separado porque esta versión no ofrece el extra `validation`.
Se conserva
Django 4.2.30 con DRF 3.16.1 para la entrega local que usa MariaDB 10.4.32.
No se actualiza el motor de base de datos del estudiante. Django 4.2 ya no tiene
soporte: un despliegue público requiere planificar versiones mantenidas de ambos.

El esquema muestra los diez recursos operativos, auditoría de solo lectura,
filtros de actividades y auditoría, y `/api/actividades/indicadores/` con su respuesta
agregada real. Documenta campos, errores y permisos. Las respuestas de perfiles
no incluyen contraseña y PATCH acepta campos parciales. Las consultas del dominio
se omiten únicamente durante la introspección interna de drf-yasg.

Swagger y ReDoc son interfaces de documentación; no son dos estándares diferentes.
El contrato usado aquí es Swagger/OpenAPI 2.0, no OpenAPI 3.

## Actualizar una copia existente en Windows

Ejecuta los comandos en **PowerShell**, dentro de la carpeta que contiene manage.py.
Si desconoces la ubicación, localízala primero:

```powershell
Get-ChildItem -Path $env:USERPROFILE -Filter manage.py -Recurse -File -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
```

Entra con `Set-Location "RUTA_REAL_DE_LA_CARPETA"`, usando una ruta del resultado.
Comprueba qué copia estás utilizando:

```powershell
Test-Path .\manage.py
git remote get-url origin
git status --short --branch
git branch --show-current
```

El remoto debe corresponder a `anaantihu-ui/IEI_N4_C3`. Si hay cambios locales,
consérvalos y revisa su integración antes de actualizar: no uses reset --hard.
Con el árbol limpio:

```powershell
git fetch origin
git switch implementacion/voluntariados
git pull --ff-only origin implementacion/voluntariados
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py showmigrations
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Si no existe .venv, créalo con `py -3.12 -m venv .venv` antes de instalar.
Si el puerto está ocupado por otra copia, identifica esa terminal y detén allí
el servidor con Ctrl+C; no supongas que actualizar una carpeta actualiza otro proceso.

Las rutas nuevas no requieren migraciones de modelos. `migrate` aplica únicamente
las migraciones pendientes de la copia y base configuradas. Reutiliza tu .env.local;
no lo reemplaces por credenciales públicas. La guía de instalación explica SQL y phpMyAdmin.

## Probar Swagger

1. Abre `http://127.0.0.1:8000/swagger/` después de iniciar tu servidor.
2. Usa **Authorize** con tu cuenta Django administradora para probar categorías.
   No uses el usuario MariaDB `voluntariados_app`: son cuentas de sistemas distintos.
3. En POST `/api/categorias/`, selecciona **Try it out**, introduce
   `{"nombre":"Prueba Swagger","descripcion":"Datos ficticios"}` y pulsa **Execute**.
4. Conserva el ID devuelto (201); compruébalo con GET de detalle (200).
5. Usa PUT con nombre y descripción; luego PATCH solo con descripción (200).
6. Elimina esa categoría sin dependencias mediante DELETE (204) y verifica GET (404).
7. Cierra la autorización y prueba una cuenta voluntaria: no debe poder crear categorías.

También puedes usar **Django Login** en Swagger para autenticarte por sesión.
Las escrituras con sesión requieren CSRF; la página incluye el token y Swagger lo
envía en la cabecera correspondiente. No desactives CsrfViewMiddleware para resolver
un 403. Verifica sesión, token y permisos. Basic Auth se usa solo en localhost o HTTPS.

La documentación es pública, pero publica estructura y reglas, no registros privados.
AllowAny está limitado a las vistas del esquema. Los permisos existentes de la API
siguen vigentes. Un coordinador accede al ámbito de su organización; un voluntario,
a sus datos y actividades visibles. La auditoría no permite POST/PUT/PATCH/DELETE.

## Verificación reproducible

Desde la carpeta de manage.py:

```powershell
.\.venv\Scripts\python.exe manage.py test comunidad.test_schema -v 2
.\.venv\Scripts\python.exe manage.py test comunidad -v 2
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

Para ejecutar la suite con MariaDB, prepara exclusivamente `test_voluntariados`
mediante `scripts/permisos_pruebas.sql`. No ejecutes las pruebas sobre datos de entrega.
No hay consultas ni cambios a la base existente `incidencias`.

Los resultados ejecutados para esta entrega se registran al final de este documento
y en `docs/evidencias/documentacion-api-tests.txt`. Una prueba en SQLite no acredita
los bloqueos concurrentes de MariaDB ni la instalación de Windows.

## Pendiente en tu computador

- Comprobar la versión y conexión reales a MariaDB 10.4.32, y migraciones pendientes.
- Ejecutar la suite con MariaDB, incluidas las tres pruebas concurrentes.
- Abrir Swagger/ReDoc y comprobar sus estilos y el CRUD desde tu navegador.
- Capturar resultados y errores esperados sin mostrar contraseñas ni Authorization.

Las evidencias previas conservadas en el repositorio pertenecen a sus revisiones
respectivas. No se presentan como verificaciones nuevas de tu computador.

## Resultados anteriores: incorporación inicial de Swagger

La verificación de la integración posterior de grupos y auditoría está en
[INTEGRACION_LOCAL.md](INTEGRACION_LOCAL.md). Los resultados siguientes corresponden
a la revisión anterior con drf-yasg 1.21.11.

Entorno aislado Linux, Python 3.12.16, Django 4.2.30, DRF 3.16.1 y drf-yasg 1.21.11.
Revisión realizada sobre eed3373 y los cambios de documentación de esta entrega.

| Comprobación | Resultado observado |
|---|---|
| Suite completa, SQLite temporal | 70 descubiertas: 67 aprobadas, 3 omitidas por requerir MySQL/MariaDB. |
| Pruebas nuevas de documentación | 7 aprobadas: contrato válido, CRUD documentado, filtros, indicadores, privacidad, autenticación y CSRF. |
| check | Sin problemas detectados. |
| makemigrations --check --dry-run | Sin cambios de modelos pendientes de migración. |
| migrate y migrate --check | Aplicadas y sin pendientes en SQLite en memoria. |
| Esquema anónimo | Se genera sin consultas a la base del dominio ni advertencias de introspección. |
| Esquema autenticado | Válido para administrador, coordinador y voluntario; no contiene sus registros. |
| UI y archivos estáticos | Templates Swagger/ReDoc responden 200; CSS y JavaScript empaquetados localizados. |
| pip check, entorno de ejecución | Sin dependencias incompatibles. |
| scripts/verificar_entrega.py | Archivos, SQL, entorno público y exclusiones Git coherentes. |
| Conexión MariaDB en este entorno | No disponible: conexión a 127.0.0.1 rechazada; no se ejecutó la suite MariaDB. |

Se intentó además instalar todos los requirements en un entorno virtual vacío.
Esa instalación quedó bloqueada al compilar mysqlclient por falta de las bibliotecas
nativas de desarrollo MariaDB/MySQL y pkg-config correspondiente. El entorno no
permite instalar paquetes del sistema con apt. Es una limitación de esta máquina,
no se presenta la instalación limpia como aprobada. El README ya enumera los paquetes
necesarios en Ubuntu; Windows debe verificarse con su propio entorno virtual.
La nueva dependencia drf-yasg y su validador sí se instalaron en el entorno usado
para ejecutar las 70 pruebas.

Los clientes de pruebas verifican respuestas HTTP y persistencia. No ejecutan el
JavaScript de un navegador ni certifican la apariencia visual en el computador del
estudiante. Tampoco se ha reemplazado evidencias.pdf por capturas simuladas.
