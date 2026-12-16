# Evidencias obligatorias de Evaluación 4

Esta guía se basa en las instrucciones de Evaluación 4 recibidas. Se deben entregar
la URL del repositorio, README y requirements actualizados, .env.example, scripts
SQL y un PDF de evidencias. El documento [evidencias.pdf](../evidencias.pdf) ya
incorpora las capturas E01–E22 (incluida la suite completa de 98 pruebas en MariaDB
10.4.32) y el PDF de Evaluación 3 se conserva en [evidencias-evaluacion3.pdf](evidencias/evidencias-evaluacion3.pdf).

## Preparación

1. Usa la rama `implementacion/voluntariados` actualizada. Conserva el resultado
   de `git log -1 --oneline` y de las pruebas ejecutadas en tu computador.
2. Inicia MySQL en XAMPP y Django desde la carpeta de manage.py. Apache permite
   abrir phpMyAdmin. Verifica que Django utiliza `voluntariados`.
3. Necesitas una cuenta administradora y otra coordinadora. Si usas `crear_demo`,
   este crea cuentas ficticias y conserva las contraseñas de las ya existentes.
4. Usa una ventana normal de Edge para el administrador y una ventana InPrivate
   para el coordinador. Dos pestañas normales comparten sesión y no sirven para
   mantener esas dos cuentas separadas.
5. Sitúa navegador y PowerShell del servidor lado a lado. **La URL debe verse
   en cada captura y deben incluirse registros visibles de consola o servidor.**
   No recortes la barra de direcciones. Oculta claves, cookies y Authorization.

## Secuencia de capturas

El orden y la numeración siguientes son una propuesta para cubrir las evidencias
obligatorias; no representan una cantidad de capturas fijada por el docente.

| Captura | Qué demostrar | Acción y resultado esperado |
|---|---|---|
| 1 | Login exitoso | Entra como coordinador por `/web/ingresar/`. Muestra la página privada resultante y el usuario; log POST de login 302 y GET posterior 200. Un formulario vacío no demuestra éxito. |
| 2 | Recurso protegido autorizado | Abre `/web/recursos/` con el coordinador. Debe responder 200 y mostrar solo el ámbito autorizado. |
| 3 | Grupos y usuarios | Con el administrador abre `/web/grupos/` y el detalle de Coordinadores. Muestra sus miembros y permisos. |
| 4 | Administración de permisos | Edita Coordinadores y desmarca únicamente `Can add recurso` (`comunidad.add_recurso`). Guarda; muestra la confirmación. Los demás permisos permanecen seleccionados. |
| 5 | Acceso denegado por permisos | Sin cerrar la sesión del coordinador, escribe `/web/recursos/nuevo/` en la barra. Debe responder 403 y el log debe mostrarlo. También desaparece el botón de crear. |
| 6 | Permiso restituido | Como administrador vuelve a marcar el mismo permiso. En la ventana coordinadora recarga la URL: formulario 200. Crea un recurso ficticio de su organización y muestra el detalle guardado y el POST 302. |
| 7 | Logout exitoso | Pulsa Salir desde la cuenta coordinadora. Muestra la pantalla de login y el log POST `/web/salir/` 302. |
| 8 | Protección sin sesión | Tras salir, escribe `/web/recursos/`. Debe redirigir al login con `next=`; log 302. |
| 9 | Swagger operativo | Abre `/swagger/`, muestra operaciones y ejecuta una consulta GET. Incluye resultado HTTP y log del servidor. |
| 10 | ReDoc operativo | Abre `/redoc/`, expande un recurso y muestra sus operaciones/campos con la URL y log GET 200. |

Todas las rutas de la tabla comienzan con `http://127.0.0.1:8000` en la entrega local.
Los IDs de los grupos se obtienen desde el listado, no se deben inventar.

Para demostrar también el CRUD de grupos personalizados, crea un grupo de práctica,
asigna un usuario y un permiso, modifica su nombre y elimina ese grupo de práctica.
Los grupos del sistema conservan nombre y miembros automáticos; solo se editan sus
permisos. Los cambios se consultan como administrador en `/web/auditoria/?entidad=group`.

## Cómo interpretar los permisos

- El superusuario siempre tiene todos los permisos. Una prueba de denegación hecha
  solo con la cuenta administradora no demuestra la restricción de un coordinador.
- Django suma permisos directos y de todos los grupos. Si la creación sigue permitida
  después de desmarcar `add_recurso`, comprueba si la cuenta lo recibe de otro grupo
  o directamente. Retira solamente la concesión usada en la demostración y restáurala.
- Tener `add_recurso` no permite crear recursos para otra organización ni cambia el
  rol del usuario. Las reglas del dominio siguen vigentes.
- El menú oculto es una ayuda visual; la prueba principal es solicitar la URL y obtener
  403, además de verificar que un POST sin permiso no crea registros.
- La documentación es pública. Eso no vuelve públicos los endpoints privados.
- Para autenticar Swagger puedes usar Django Login o Basic Auth con una cuenta Django;
  no uses la cuenta MariaDB. Las escrituras con sesión exigen CSRF.

## Pruebas acumulativas

Conserva o renueva las evidencias válidas del CRUD web y REST anteriores. Para API,
usa datos ficticios sin dependencias y demuestra GET lista, GET detalle, POST, PUT,
PATCH y DELETE, con el resultado persistido. Para web, demuestra creación, edición y
borrado efectivo, no solo la apertura de los formularios. Evita borrar historial.

Incluye el registro de `manage.py check`, migraciones y `manage.py test comunidad`.
Las tres pruebas concurrentes requieren MariaDB/MySQL. Una salida de SQLite no
acredita esos bloqueos. Revisa el alcance de las pruebas con `docs/EVALUACION_4.md`.

## Preparar y publicar el PDF

1. Coloca las capturas reales en un documento en el orden de la demostración.
2. Añade a cada captura: acción, cuenta/rol, URL, resultado observado y una breve
   explicación. Incluye el commit que ejecutaste y la fecha de las evidencias.
3. Exporta como `evidencias.pdf` y revísalo: textos legibles, URL visible y consola
   identificable. No conviertas resultados del asistente en capturas de tu computador.
4. Guarda el PDF junto a manage.py y revisa su cambio antes de publicarlo:

   ```powershell
   git status --short --branch
   git add evidencias.pdf
   git commit -m "Actualizar evidencias de Evaluación 4"
   git push origin implementacion/voluntariados
   ```

Publica únicamente el archivo revisado. No uses `git add .` para incluir por error
credenciales o respaldos locales. Entrega el enlace completo de la rama correcta:
https://github.com/anaantihu-ui/IEI_N4_C3/tree/implementacion/voluntariados

No se fabrica un PDF con resultados pendientes: las capturas de Windows/MariaDB
son el paso que debe completarse en el equipo de entrega.
