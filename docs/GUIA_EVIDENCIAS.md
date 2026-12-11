# Guía Paso a Paso para Registro de Evidencias (Evaluación 3)

Esta guía propone evidencias para los requisitos compartidos. La rúbrica completa no está disponible en el repositorio; confirma con ella la cantidad, formato y nombre exigidos.

---

## Presentación sugerida para las capturas
Para relacionar una acción con su respuesta, conviene usar **pantalla dividida** o mostrar simultáneamente:
1. **Lado Izquierdo (Navegador):** Debe verse claramente la **barra de direcciones (URL)** completa.
2. **Lado Derecho (Terminal PowerShell):** Debe observarse el **registro de Django (`runserver`)** con el método HTTP (`GET` o `POST`), la ruta procesada y el código de estado (`200` o `302`).

Como convención del proyecto, el documento final se puede llamar **`evidencias.pdf`** y debe estar guardado en la raíz del repositorio, junto al archivo `README.md`.

---

## Tabla de Capturas Paso a Paso

| N° | Aspecto a demostrar | URL en el Navegador | Acción a Realizar | Qué debe verse en el Terminal (Log de Django) |
|---|---|---|---|---|
| **1** | **Vista pública de bienvenida** | `http://127.0.0.1:8000/` | Abrir la raíz sin haber iniciado sesión. Redirige automáticamente a `/web/`. | `GET / 302` seguido de `GET /web/ 200` |
| **2** | **Protección de rutas privadas** | `http://127.0.0.1:8000/web/actividades/` | Intentar acceder a actividades sin sesión iniciada. | Redirección `GET /web/actividades/ 302` hacia `/web/ingresar/` |
| **3** | **Inicio de sesión (Login)** | `http://127.0.0.1:8000/web/ingresar/` | Ingresar con el usuario administrador o voluntario y enviar el formulario. | `POST /web/ingresar/ 302` hacia la vista de gestión |
| **4** | **Navegación general (Menú privado)** | `http://127.0.0.1:8000/web/` | Visualizar la bienvenida autenticada y el menú lateral "MI COMUNIDAD" con todas las secciones disponibles. | `GET /web/ 200` |
| **5** | **ListView (Entidad 1: Categorías)** | `http://127.0.0.1:8000/web/categorias/` | Visualizar el listado de categorías, buscador y botón "+ Crear registro". | `GET /web/categorias/ 200` |
| **6** | **CreateView (Entidad 1: Categorías)** | `http://127.0.0.1:8000/web/categorias/nuevo/` | Llenar el formulario con los campos (nombre, descripción) y presionar "Guardar". | `GET /web/categorias/nuevo/ 200` y al enviar `POST /web/categorias/nuevo/ 302` |
| **7** | **DetailView (Entidad 1: Categorías)** | `http://127.0.0.1:8000/web/categorias/<ID>/` | Mostrar la tarjeta de detalle con los datos registrados y los enlaces para editar o eliminar. | `GET /web/categorias/<ID>/ 200` |
| **8** | **UpdateView (Entidad 1: Categorías)** | `http://127.0.0.1:8000/web/categorias/<ID>/editar/` | Modificar un campo (ej. descripción) y presionar "Guardar cambios". | `GET /web/categorias/<ID>/editar/ 200` y al enviar `POST /web/categorias/<ID>/editar/ 302` |
| **9** | **DeleteView (Entidad 1: Categorías)** | `http://127.0.0.1:8000/web/categorias/<ID>/eliminar/` | Mostrar la pantalla de confirmación previa de eliminación y confirmar. | `GET /web/categorias/<ID>/eliminar/ 200` y al confirmar `POST /web/categorias/<ID>/eliminar/ 302` |
| **10** | **ListView (Entidad 2: Actividades)** | `http://127.0.0.1:8000/web/actividades/` | Visualizar el listado de actividades comunitarias disponibles. | `GET /web/actividades/ 200` |
| **11** | **CreateView (Entidad 2: Actividades)** | `http://127.0.0.1:8000/web/actividades/nuevo/` | Completar el formulario con widgets personalizados (fechas, cupos, selects) y guardar. | `GET /web/actividades/nuevo/ 200` y al enviar `POST /web/actividades/nuevo/ 302` |
| **12** | **DetailView (Entidad 2: Actividades)** | `http://127.0.0.1:8000/web/actividades/<ID>/` | Mostrar la ficha de la actividad comunitaria con su estado y relaciones. | `GET /web/actividades/<ID>/ 200` |
| **13** | **UpdateView (Entidad 2: Actividades)** | `http://127.0.0.1:8000/web/actividades/<ID>/editar/` | Cambiar cupos o título y guardar. | `GET /web/actividades/<ID>/editar/ 200` y al enviar `POST /web/actividades/<ID>/editar/ 302` |
| **14** | **DeleteView (Entidad 2: Actividades)** | `http://127.0.0.1:8000/web/actividades/<ID>/eliminar/` | Mostrar la advertencia de eliminación y confirmar. | `GET /web/actividades/<ID>/eliminar/ 200` y al confirmar `POST /web/actividades/<ID>/eliminar/ 302` |

---

## Generación y Ubicación del PDF
1. Pega cada una de las capturas en orden en un procesador de texto (Microsoft Word o Google Docs) colocando un título breve para cada una.
2. Exporta el archivo como **`evidencias.pdf`**.
3. Guarda el archivo directamente en la carpeta:
   `evidencias.pdf` junto a `manage.py` en la copia verificada de la rama `implementacion/voluntariados`.
4. Confirma y sube a Git:
   ```powershell
   git add evidencias.pdf
   git commit -m "Actualizar evidencias.pdf con flujo completo y bienvenida"
   git push origin implementacion/voluntariados
   ```

## Documentación REST

Agrega capturas de `/swagger/`, `/redoc/` y un CRUD autorizado de categorías desde Swagger.
Muestra el resultado guardado, modificado y eliminado, no solo formularios vacíos.
Incluye un rechazo por permisos o validación. Oculta contraseñas, cookies y cabeceras Authorization.
Estas son evidencias sugeridas, no requisitos adicionales atribuidos al profesor.
