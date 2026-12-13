# Cinco preguntas para Evaluación 4

Son preguntas de práctica; el docente puede formular otras.

1. **¿Qué diferencia hay entre autenticación y autorización?**
   La autenticación comprueba quién soy mediante mi cuenta. La autorización decide
   qué puedo hacer. `LoginRequiredMixin` exige iniciar sesión y
   `PermissionRequiredMixin` comprueba el permiso Django de la operación.
   Además, el proyecto limita los registros por rol y organización.

2. **¿Cómo funcionan los grupos y los permisos CRUD?**
   `view` permite consultar, `add` crear, `change` modificar y `delete` eliminar.
   Django suma los permisos directos y los de los grupos del usuario. Por ejemplo,
   si un coordinador pierde `comunidad.add_recurso` y no lo recibe por otra vía,
   el formulario y el POST de la API devuelven 403. Volver a asignarlo permite
   crear, pero solo en su organización. Dar permisos a un voluntario no cambia
   su rol. El superusuario tiene todos los permisos y no sirve para demostrar una
   denegación por falta de ellos.

3. **¿Cómo mantienes y cierras la sesión de forma segura?**
   Django valida la contraseña y mantiene la sesión en el servidor; la cookie del
   navegador contiene su identificador. Al iniciar sesión se renueva el identificador
   y al salir se invalida la sesión. El logout es POST y exige CSRF, igual que las
   escrituras autenticadas por sesión. Tras salir, una vista privada vuelve a pedir
   login. No guardamos la contraseña en la cookie ni desactivamos CSRF.

4. **¿Dónde guardas las credenciales y qué relación tienen con phpMyAdmin?**
   `settings.py` lee SECRET_KEY y conexión mediante variables de entorno o archivos
   .env. La entrega incluye .env y .env.example con datos de demostración; las claves
   privadas van en .env.local, excluido de Git. El usuario MariaDB `voluntariados_app`
   conecta con la base, mientras las cuentas Django acceden a la plataforma.
   El SQL crea la base y sus permisos; las migraciones crean las tablas.

5. **¿Qué aportan Swagger y ReDoc?**
   Son interfaces que muestran el contrato generado por drf-yasg. Aquí se usa
   Swagger/OpenAPI 2.0, disponible como JSON y YAML. Swagger permite probar GET,
   POST, PUT, PATCH y DELETE; ReDoc facilita leer la documentación. Documentar un
   endpoint no concede acceso: el servidor sigue exigiendo permisos y validaciones.
   Una captura de la pantalla de documentación no reemplaza una prueba CRUD.

## Repaso de las evaluaciones anteriores

Estas preguntas son de práctica; el profesor puede preguntar otras.

1. **¿Cómo se relacionan voluntarios y actividades?**
   `Perfil` amplía la cuenta Django. `Inscripcion` une un voluntario con una actividad
   y almacena estado y fechas. Su restricción única impide repetir la pareja.
   `Asistencia` añade las horas de una inscripción y solo puede existir una por ella.

2. **¿Qué diferencia hay entre el script SQL y las migraciones?**
   El SQL crea la base, el usuario y sus permisos. La migración traduce los modelos
   a tablas, claves y restricciones. `migrate` aplica esas instrucciones; sin él,
   que la base exista no significa que existan las tablas del sistema.

3. **¿Qué hacen Serializer, ModelViewSet y Router?**
   El serializer convierte datos a JSON y valida entradas. ModelViewSet implementa
   lista, detalle, creación, actualización total/parcial y borrado. Router conecta
   esas acciones con URLs. Ejemplo: POST `/api/inscripciones/` crea una inscripción;
   PATCH `/api/inscripciones/ID/` puede cancelarla si las reglas lo permiten.

4. **¿Cómo evitas sobrecupos y cómo mantienes el historial?**
   Cada escritura valida dentro de una transacción. MySQL bloquea las organizaciones
   antes de consultar cupos o reservas para que dos solicitudes no consuman el mismo
   disponible. Se registra autor, momento, operación y valores anteriores/nuevos.
   Si falla la operación, todo se revierte. Las referencias se protegen de borrados
   que romperían el historial; los eventos de auditoría son de solo lectura.

5. **¿Cómo separas credenciales y controlas el acceso?**
   `settings.py` lee SECRET_KEY y conexión desde variables/.env con python-decouple.
   El `.env` público es solo de demostración; claves privadas van en `.env.local`,
   excluido de Git. Django almacena hashes de contraseñas. Los queryset filtran qué
   registros puede ver cada persona y las validaciones autorizan qué puede cambiar:
   voluntario propio, coordinador de organización y administrador global.
   Los grupos Administradores, Coordinadores y Voluntarios reflejan esos roles
   automáticamente. Agregar a alguien a un grupo personalizado no cambia su rol
   ni le permite acceder a otra organización. Los grupos personalizados se gestionan
   desde la web por un administrador, con registro de cada cambio.

## Demostración sugerida

Muestra modelos y relaciones, aplica migraciones, inicia sesión y realiza GET de
lista y detalle, POST, PUT, PATCH y DELETE sobre una categoría sin dependencias
desde `/swagger/`. Swagger y ReDoc son interfaces de documentación; el contrato
generado en `/swagger.json` usa Swagger/OpenAPI 2.0. Documentar una operación no
reemplaza sus permisos ni sus validaciones.
Después cambia a voluntario para inscribirte, demuestra un duplicado rechazado y
consulta indicadores/auditoría como coordinador. Explica por qué un voluntario no
puede leer auditorías ni cambiar su rol. Conserva las salidas de tests y el commit
exacto que entregas.
