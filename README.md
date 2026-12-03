# SmartConnect · Clase 4 · Semillas, control de accesos e historial

API REST local para SmartConnect (Programación Back End, TI3041). Usa Django 5.2, Django REST Framework 3.16, Simple JWT y SQLite.

**Equipo:** Amaru Marin y Sebastian Alzao · **Repositorio:** <https://github.com/amaruprog14/smartconnect>

## 1. Qué incluye

| Requisito | Dónde está |
| --- | --- |
| Cuatro CRUD maestros (entrega 2) | `/api/personas/`, `/api/terrenos/`, `/api/viviendas/` y `/api/puntos-acceso/` |
| Asignar personas a viviendas (entrega 2) | `POST /api/viviendas/{id}/participaciones/` (sección 9) |
| Login JWT con renovación y permisos por alcance (entrega 2) | `POST /api/token/`, `POST /api/token/refresh/` y `config/permissions.py` |
| **Control de accesos (Clase 4)** | `POST /api/intentos-acceso/`: registra un intento y decide si se permite (sección 10) |
| **Historial (Clase 4)** | `GET /api/intentos-acceso/` con alcance, filtros, orden y paginación (sección 11) |
| **Semillas (Clase 4)** | `manage.py seed_demo`: unos 100 registros por tabla maestra con su historial (sección 3) |
| Credenciales RFID (modelo) | `Credencial` y los campos RFID de `IntentoAcceso`; el flujo RFID es de la siguiente entrega (sección 10) |
| ER actualizado | Carpeta [`er/`](er/) y sección 12 |
| Colección de Apidog | [`apidog/SmartConnect.postman_collection.json`](apidog/SmartConnect.postman_collection.json) (121 peticiones) |

| Integrante | Responsabilidades |
| --- | --- |
| Amaru Marin | Tester |
| Sebastian Alzao | Programador |

## 2. Requisitos en Windows

- Python 3.12 o superior, disponible como `py` (el proyecto se probó con Python 3.14).
- Git, un editor como VS Code y Apidog.
- Opcional: [Graphviz](https://graphviz.org/download/) (`winget install Graphviz.Graphviz`), solo para regenerar las imágenes del ER.

```powershell
py --version
```

## 3. Instalación, migraciones y datos de prueba

En PowerShell, dentro de la carpeta que contiene `manage.py`, se ejecuta cada línea por separado:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Se usa directamente el Python del entorno, así que no hace falta activar `.venv` ni cambiar la política de ejecución de PowerShell.

1. `venv` crea un entorno de paquetes propio del proyecto.
2. `pip install` instala Django, DRF y Simple JWT según `requirements.txt`. La Clase 4 no agrega paquetes.
3. `migrate` aplica las migraciones incluidas y crea o actualiza `db.sqlite3`. La Clase 4 agrega TrabajadorTerreno, AutorizacionAcceso e IntentoAcceso.
4. `seed_demo` carga los datos de prueba (ver abajo).
5. `runserver` inicia la API en `http://127.0.0.1:8000`. La terminal queda ocupada; se detiene con `Ctrl+C`.

### Datos de prueba: `cargar_demo` y `seed_demo`

| Comando | Qué carga |
| --- | --- |
| `manage.py cargar_demo` | Las cuentas de la sección 4 y los escenarios base: 6 personas, 3 terrenos, 3 viviendas, 5 puntos de acceso, 1 trabajador, 4 autorizaciones, 6 credenciales (RFID-0001 a RFID-0006) y un historial base de 16 intentos con fechas fijas. Basta para la mayoría de los tests |
| `manage.py seed_demo` | Ejecuta `cargar_demo` y agrega datos ficticios masivos hasta unos 100 registros por tabla maestra |

Conteos después de `seed_demo` (iguales en la primera y en la segunda ejecución):

| Usuarios | Personas | Terrenos | Viviendas | Participaciones | Puntos de acceso | Trabajadores | Autorizaciones | Credenciales | Intentos |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 100 | 95 | 100 | 179 | 105 | 31 | 222 | 96 | 300 |

- **Datos ficticios reconocibles:** nombres y apellidos chilenos comunes combinados, emails `@example.com`, direcciones "Pasaje Ficticio" y códigos estables (`PER-S001`…, `TER-S001`…).
- **Relaciones válidas:** cada terreno tiene administrador y un portón común. Cada vivienda está en su terreno, con un `PROPIETARIO_ADMIN` y de 0 a 2 personas más, y las puertas de vivienda están en el terreno de su vivienda. Las autorizaciones son de residentes (portón de su terreno y puerta de su vivienda) y de trabajadores (portón de su terreno). Algunas están inactivas, vencieron el 31 de octubre o empiezan el 15 de noviembre.
- **Credenciales:** casi una por persona, con uid estable (`RFID-0001`…): 87 activas, 5 suspendidas y 4 revocadas. Se crean con `get_or_create` y sin usar el generador aleatorio, así que no cambian los demás datos ni sus ids. Todavía no participan en los intentos (sección 10).
- **Historial coherente:** los intentos tienen fechas fijas entre el 1 de octubre y el 30 de noviembre de 2026 (hora de Chile). Su resultado se calcula con `decidir_acceso()`, la misma regla que usa la API. Ana ve más de 25 intentos de sus terrenos y Diego tiene más de 10 propios, así que ambos historiales tienen varias páginas.
- **Idempotente:** usa `random.Random` con semilla fija y `update_or_create` sobre claves estables, así que repetirlo no cambia ningún conteo. Al final imprime una tabla de conteos y los casos de prueba con los `id` reales de los puntos de TER-001.
- **Volver a cero:** `flush` borra todos los datos (también las cuentas) y `seed_demo` los vuelve a crear:

  ```powershell
  .\.venv\Scripts\python.exe manage.py flush --noinput
  .\.venv\Scripts\python.exe manage.py seed_demo
  ```

**Desde una base anterior:** después de `git pull` hay que volver a ejecutar `pip install -r requirements.txt`, `migrate` y `seed_demo` (o `cargar_demo`).

Las migraciones vienen incluidas. Al modificar modelos se ejecuta `manage.py makemigrations` y luego `manage.py migrate`, y los archivos de migración se incluyen en el commit.

## 4. Cuentas y escenarios de prueba

Todas las cuentas usan la contraseña **`Demo1234!`**. Es solo para localhost.

| Usuario | Persona | Escenario |
| --- | --- | --- |
| `staff` | (sin persona) | `is_staff`: acceso completo a los maestros y a todo el historial. Asigna cualquier rol, es el único que asigna `PROPIETARIO_ADMIN` y el único que cambia administradores. No puede registrar intentos (403) porque no tiene persona. También entra a `/admin/` |
| `ana` | Ana Rojas (PER-001) | Administra TER-001 y TER-002: ve el historial de los puntos de sus terrenos |
| `diego` | Diego Soto (PER-002) | Residente: único `PROPIETARIO_ADMIN` de Casa 1 (TER-001); además administra TER-003 y arrienda Casa 5. Está autorizado en Porton principal y en Puerta Casa 1, **no** en Puerta peatonal. También está autorizado en el Porton de servicio, que está inactivo |
| `sofia` | Sofia Vidal (PER-005) | Sin terrenos, viviendas ni autorizaciones: listados vacíos, 403 al escribir y DENEGADO al intentar abrir |
| `tomas` | Tomas Muñoz (PER-006) | Trabajador (conserje) de TER-001 sin vivienda, autorizado en Porton principal |

| Caso (TER-001) | Resultado de `POST /api/intentos-acceso/` |
| --- | --- |
| Diego en Porton principal | 201 · `PERMITIDO` / `AUTORIZADO` |
| Diego en Puerta peatonal | 201 · `DENEGADO` / `SIN_AUTORIZACION` |
| Diego en Porton de servicio | 201 · `DENEGADO` / `ACCESO_INACTIVO` |
| Tomas en Porton principal | 201 · `PERMITIDO` / `AUTORIZADO` |
| Sofia en Porton principal | 201 · `DENEGADO` / `SIN_AUTORIZACION` |

| Escenario de la entrega 2 | Datos |
| --- | --- |
| Una persona administra varios terrenos | Ana administra TER-001 y TER-002 |
| Una persona tiene viviendas en dos terrenos | Carla Fuentes: arrendataria en Casa 1 (TER-001) y propietaria en Depto 101 (TER-003) |
| Propietario administrador con arrendatario y conviviente | Casa 1: Diego `PROPIETARIO_ADMIN`, Carla `ARRENDATARIO` y Pedro Lagos `CONVIVIENTE` |
| Administrar un terreno y arrendar en otro | Diego administra TER-003 y es arrendatario en TER-002 |
| Accesos comunes y privados | TER-001: Porton principal, Puerta peatonal y Porton de servicio (comunes) y Puerta Casa 1. TER-003: Porton El Bosque |

Los nombres de los puntos se escriben sin tilde ("Porton"), igual que en la entrega 2. Los `id` dependen de la BD: `seed_demo` imprime los reales y la colección los busca por nombre. Para vincular otra cuenta a una persona se usa Django Admin (`http://127.0.0.1:8000/admin/`, con `staff`): en Personas, campo **Usuario**.

## 5. Obtener y usar el token JWT

Toda la API exige un token, salvo las dos rutas de token. Sin token, o con uno inválido o vencido, la respuesta es **401**.

1. **Login.** `POST http://127.0.0.1:8000/api/token/` con body JSON `{"username": "diego", "password": "Demo1234!"}`. Responde 200 con `access` y `refresh`.
2. **Usar el access.** Cada petición protegida lleva el header `Authorization: Bearer <access>`.
3. **Renovar.** Cuando el access vence (30 minutos), `POST http://127.0.0.1:8000/api/token/refresh/` con `{"refresh": "<refresh>"}`. Responde 200 con un `access` nuevo. El refresh dura 1 día; después hay que volver a hacer login.

En Apidog, la colección ya hace esto: cada login guarda su token en una variable (`access`, `access_ana`, `access_diego`, `access_sofia`, `access_tomas`) y las demás peticiones envían `Authorization: Bearer {{...}}`. En el archivo guardado esas variables están vacías, así que no contiene tokens.

La interfaz web de DRF en el navegador no envía el token, por lo que ahí responde 401. Las pruebas se hacen en Apidog.

## 6. Probar en Apidog

1. Ejecutar `migrate` y `seed_demo`, y dejar `runserver` abierto. La carpeta 13 necesita los datos de `seed_demo`: con solo `cargar_demo` no hay página 2.
2. En Apidog: `Settings > Import Data` (o la importación del proyecto), elegir **Postman** y subir `apidog/SmartConnect.postman_collection.json` (formato v2.1).
3. Revisar las variables importadas: `base_url` debe ser `http://127.0.0.1:8000`. Se usa el servidor local real, no una URL de Mock.
4. Ejecutar las carpetas en orden. Cada descripción indica el estado esperado (`Estado esperado: 201.`). Los scripts también comprueban los campos clave, como `resultado` y `motivo`.

La colección tiene 121 peticiones:

| Carpeta | Qué demuestra | Estados |
| --- | --- | --- |
| 1. Autenticación JWT | Login de `staff`, renovación, 401 sin token o con clave incorrecta, y login de `ana`, `diego` y `sofia` | 200, 401 |
| 2. Personas | CRUD como staff; Ana, Sofia y Diego ven solo su propia persona | 200, 201, 400 |
| 3. Terrenos | CRUD como staff, 409 al eliminar a un administrador y reasignación del terreno a Ana | 200, 201, 400, 409 |
| 4. Viviendas | Búsqueda por `?identificador=`, CRUD como Ana, filtro `?terreno=`, identificador repetido y Sofia sin permiso | 200, 201, 400, 403 |
| 5. Puntos de acceso | CRUD como Ana, punto común y de vivienda, vivienda de otro terreno | 200, 201, 400 |
| 6. Operación | Asignaciones válidas (201), duplicado (400), sin autoridad (403), borrar al único `PROPIETARIO_ADMIN` (409) | 200, 201, 400, 403, 409 |
| 7. Permisos fuera del alcance | Terreno, vivienda y persona ajenos; cambio de administrador; Sofia ve una lista vacía | 200, 403 |
| 8. Limpieza | 409 por datos relacionados, eliminación de lo creado y 404 al consultarlo | 204, 404, 409 |
| 9. Intentos de acceso | Login de `tomas`; Ana busca los puntos de TER-001 por nombre; Diego PERMITIDO, DENEGADO `SIN_AUTORIZACION` y DENEGADO `ACCESO_INACTIVO`; Tomas (trabajador) PERMITIDO; rechazos sin token, con body vacío, con `persona` o `resultado` en el body, con un acceso inexistente y como staff sin persona | 200, 201, 400, 401, 403, 404 |
| 10. Historial | Diego ve solo sus intentos; filtrar por la persona de Ana da una lista vacía; Ana filtra por `?resultado=denegado`, por acceso y por fechas; páginas 1 y 2; detalle propio y ajeno (403); PUT y DELETE (405); sin token | 200, 401, 403, 405 |
| 11. Consultas de lectura | Autorizaciones de Diego (sin la Puerta peatonal) y filtro `?activa=`; trabajo de Tomas; trabajadores y autorizaciones de Ana; filtro por acceso; credencial de Diego y el 403 de Ana al verla; filtros de estado; 400, 405 y 401 | 200, 400, 401, 403, 405 |
| 12. Filtros de listados | Un filtro válido y uno inválido (400) en personas, terrenos, participaciones y puntos de acceso; Diego filtra personas por Ana y Sofia filtra puntos: listas vacías | 200, 400 |
| 13. Paginación opcional | Personas en páginas 1 y 2, puntos de acceso en la página 2, una página inexistente (404) y `page` combinado con `?nombre=rojas`. Requiere `seed_demo` | 200, 404 |

Las carpetas 1 a 8 dejan los datos como estaban. Los intentos de la carpeta 9 quedan registrados: el historial solo crece y no se borra.

Si la versión de Apidog no conserva los scripts o las variables al importar, se copian manualmente los tokens y los `id` de las respuestas a las variables del entorno. En los cuerpos JSON, los `id` se envían como números.

**Evidencia de la ejecución:**
- login y renovación;
- un 401 y un 403;
- un intento PERMITIDO y uno DENEGADO, con su motivo;
- el historial filtrado y paginado;
- un CRUD completo por integrante;
- un GET repetido después de reiniciar `runserver`, para demostrar persistencia.

## 7. Endpoints

| Método y ruta | Qué hace | Filtros del listado (query params) | Paginación |
| --- | --- | --- | --- |
| `POST /api/token/` y `POST /api/token/refresh/` | Login y renovación del token | No es un listado | — |
| `GET, POST /api/personas/` y `GET, PUT, PATCH, DELETE /api/personas/{id}/` | CRUD de personas | `codigo` (exacto), `email` (exacto, sin mayúsculas), `nombre` (contiene, en nombres o apellidos), `con_cuenta=true\|false` | Opcional con `page`, 10 por página |
| `GET, POST /api/terrenos/` y `/api/terrenos/{id}/` | CRUD de terrenos (`administrador` es el `id` de una persona) | `codigo` (exacto), `nombre` (contiene), `administrador` (id) | Opcional con `page`, 10 por página |
| `GET, POST /api/viviendas/` y `/api/viviendas/{id}/` | CRUD de viviendas | `terreno` (id), `identificador` (exacto) | Opcional con `page`, 10 por página |
| `GET, POST /api/viviendas/{id}/participaciones/` | Ver o asignar las personas de una vivienda (sección 9) | `rol` (`PROPIETARIO_ADMIN`, `PROPIETARIO`, `ARRENDATARIO` o `CONVIVIENTE`), `activa=true\|false`, `persona` (id) | Opcional con `page`, 10 por página |
| `GET, POST /api/puntos-acceso/` y `/api/puntos-acceso/{id}/` | CRUD de puntos de acceso | `terreno` (id), `vivienda` (id), `comun=true\|false` (sin vivienda), `tipo` (`PUERTA` o `PORTON`), `activo=true\|false`, `nombre` (contiene) | Opcional con `page`, 10 por página |
| `POST /api/intentos-acceso/` | Registrar un intento de acceso (sección 10) | No es un listado | — |
| `GET /api/intentos-acceso/` y `GET /api/intentos-acceso/{id}/` | Historial (sección 11). Sin PUT, PATCH ni DELETE: 405 | `persona`, `acceso` y `terreno` (ids), `resultado=permitido\|denegado`, `fecha_desde` y `fecha_hasta` (`AAAA-MM-DD`) | **Siempre**, 10 por página |
| `GET /api/trabajadores-terreno/` y `/api/trabajadores-terreno/{id}/` | Consulta de trabajadores (solo lectura) | `terreno` (id), `persona` (id) | Opcional con `page`, 10 por página |
| `GET /api/autorizaciones-acceso/` y `/api/autorizaciones-acceso/{id}/` | Consulta de autorizaciones (solo lectura), con `vigente` | `persona`, `acceso` y `terreno` (ids), `activa=true\|false` | Opcional con `page`, 10 por página |
| `GET /api/credenciales/` y `/api/credenciales/{id}/` | Consulta de credenciales (solo lectura) | `estado` (`ACTIVA`, `SUSPENDIDA` o `REVOCADA`) | Opcional con `page`, 10 por página |

### Filtros de los listados

Todos los listados aceptan filtros por query param, con las mismas reglas:
- se aplican **después** del filtro por alcance, así que nunca muestran algo que el usuario no podría ver (Diego en `/api/personas/?nombre=Ana` recibe `[]`);
- son combinables entre sí;
- un valor inválido responde **400** con un mensaje que nombra cada campo con error: un id no numérico, un booleano distinto de `true`/`false`, una opción que no existe o un texto vacío;
- los textos y las opciones no distinguen mayúsculas, salvo `codigo` e `identificador`, que son exactos;
- se combinan con `page` (sección siguiente): `count` cuenta solo los registros filtrados.

| Listado | Ejemplo |
| --- | --- |
| Personas | `/api/personas/?nombre=diego&con_cuenta=true` |
| Terrenos | `/api/terrenos/?administrador=1&nombre=conjunto` |
| Viviendas | `/api/viviendas/?terreno=1&identificador=Casa%201` |
| Participaciones de una vivienda | `/api/viviendas/1/participaciones/?rol=propietario_admin&activa=true` |
| Puntos de acceso | `/api/puntos-acceso/?terreno=1&activo=false` (solo el Porton de servicio) |
| Historial de intentos | `/api/intentos-acceso/?terreno=1&resultado=denegado&fecha_desde=2026-11-01` |
| Trabajadores | `/api/trabajadores-terreno/?terreno=1` |
| Autorizaciones | `/api/autorizaciones-acceso/?acceso=1&activa=true` |
| Credenciales | `/api/credenciales/?estado=SUSPENDIDA` |

Los ids de los ejemplos son los de una BD recién sembrada con `seed_demo`: TER-001 = 1, Ana = 1, Casa 1 = 1 y Porton principal = 1.

### Paginación

- **Listados (todos menos el historial):** la paginación es **opcional**. Sin `page` responden una lista JSON, igual que en la entrega 2, así que los clientes que ya existen no cambian. Con `?page=N` responden `count`, `next`, `previous` y `results`, de a 10.
- **Historial de intentos:** está paginado **siempre**, con o sin `page`.

En los dos casos:
- la página se arma después del alcance y de los filtros, en orden estable por `id` (el historial, por fecha descendente), así que las páginas no repiten ni saltan registros;
- una página inexistente o un `page` no numérico responde **404** `"Página inválida."`.

Ejemplo, como staff con la BD sembrada: `GET /api/personas/?page=2`

```json
{
  "count": 100,
  "next": "http://127.0.0.1:8000/api/personas/?page=3",
  "previous": "http://127.0.0.1:8000/api/personas/",
  "results": [
    {"id": 11, "codigo": "PER-S005", "nombres": "Constanza", "apellidos": "Morales Sánchez", "email": "constanza.morales.s005@example.com"},
    {"id": 12, "codigo": "PER-S006", "nombres": "Benjamín", "apellidos": "Álvarez Hernández", "email": "benjamin.alvarez.s006@example.com"}
  ]
}
```

`results` trae 10 personas (aquí se muestran 2). `previous` apunta a la página 1, que DRF escribe sin `page`. Con filtros, por ejemplo `/api/personas/?nombre=rojas&page=1`, `count` cuenta solo las personas filtradas.

### Consultas de solo lectura

Las tres rutas solo tienen listado y detalle: POST, PUT, PATCH y DELETE responden **405**. Trabajadores, autorizaciones y credenciales se gestionan por ahora desde Django Admin. Como los demás listados, aceptan `page` opcional.

| Ruta | Campos | Quién ve qué |
| --- | --- | --- |
| `/api/trabajadores-terreno/` | `id`, `persona`, `persona_nombre`, `terreno`, `terreno_nombre`, `funcion`, `activo` | Staff: todos. Persona: sus propios trabajos y los trabajadores de los terrenos que administra |
| `/api/autorizaciones-acceso/` | `id`, `persona`, `persona_nombre`, `punto_acceso`, `punto_acceso_nombre`, `terreno`, `activa`, `valida_desde`, `valida_hasta`, `vigente` | Staff: todas. Persona: sus propias autorizaciones y las de los puntos de los terrenos que administra |
| `/api/credenciales/` | `id`, `uid`, `persona`, `persona_nombre`, `estado` | Staff: todas. Persona: **solo las propias**; administrar un terreno no da acceso a las credenciales de otras personas |

- Una cuenta sin persona vinculada recibe listas vacías. Ver el detalle de un registro fuera del alcance responde **403**.
- Los filtros se aplican después del alcance (nunca lo amplían). Un valor inválido responde **400** e indica el campo.
- `vigente` indica si la autorización está activa y dentro de `valida_desde` / `valida_hasta` en el momento de la consulta. Se calcula con `accesos.reglas.autorizacion_vigente`, las mismas reglas 3 y 4 de `decidir_acceso` (sección 10). Que una autorización esté vigente no garantiza que el punto esté activo.

Reglas de datos:

- `Persona.codigo` y `Persona.email` son únicos. El identificador de la vivienda es único dentro de su terreno.
- Si un punto de acceso tiene vivienda, debe ser del mismo terreno (400). No se puede mover a otro terreno una vivienda con puntos (400).
- `PROTECT` impide eliminar varios registros y responde **409** con un mensaje que explica el motivo:
  - una persona que administra terrenos, que tiene intentos en el historial o que tiene credenciales;
  - un terreno con viviendas, puntos o trabajadores;
  - una vivienda con puntos o participaciones;
  - un punto con intentos: se desactiva con `activo=false` en vez de borrarlo.
- Eliminar una persona borra sus participaciones, trabajos y autorizaciones (`CASCADE`). No se puede eliminar (409) si es el único `PROPIETARIO_ADMIN` activo de una vivienda o si tiene intentos. Eliminar un punto borra sus autorizaciones.
- Hay una sola autorización por persona y punto, y `valida_desde` no puede ser posterior a `valida_hasta`.
- Los ids en query params deben ser números; cualquier otro valor responde 400.

## 8. Permisos por alcance

JWT identifica la cuenta. Los permisos deciden qué puede hacer según su vínculo con el terreno o la vivienda. Las clases están en `config/permissions.py`.

| Recurso | Listar | Ver detalle | Crear | Editar | Eliminar |
| --- | --- | --- | --- | --- | --- |
| Personas | Solo la propia | Solo la propia | Staff | Solo la propia | Staff |
| Terrenos | Los que administra o donde tiene una vivienda | Igual que listar | Staff | Su administrador (sin cambiar el campo `administrador`, que es del staff) | Staff |
| Viviendas | Las de los terrenos que administra y aquellas donde participa | Igual que listar | Administrador del terreno | Administrador del terreno | Administrador del terreno |
| Puntos de acceso | Los de los terrenos que administra | Igual que listar | Administrador del terreno | Administrador del terreno | Administrador del terreno |
| Participaciones | Staff o quien participa en la vivienda | — | Ver sección 9 | — | — |
| Intentos de acceso | Los propios y los de los terrenos que administra | Igual que listar | Cualquier cuenta con persona | Nadie (405) | Nadie (405) |
| Trabajadores y autorizaciones | Los propios y los de los terrenos que administra | Igual que listar | Nadie (405) | Nadie (405) | Nadie (405) |
| Credenciales | Solo las propias | Igual que listar | Nadie (405) | Nadie (405) | Nadie (405) |

- `is_staff` tiene acceso completo a los maestros y a todo el historial.
- Sin token: **401**. Con token, pero fuera del alcance: **403** con un `detail` que explica el motivo.
- Los listados se filtran en `get_queryset`. Los filtros por query param se aplican después del alcance, así que nunca lo amplían.
- Al ver, editar o eliminar un registro existente fuera del alcance, la respuesta es 403 (no 404).
- Una cuenta sin persona vinculada recibe listados vacíos y 403 al escribir.

## 9. Operación del negocio: asignar una persona a una vivienda

`POST /api/viviendas/{id}/participaciones/` con `{"persona": <id>, "rol": "<ROL>"}`. Roles: `PROPIETARIO_ADMIN`, `PROPIETARIO`, `ARRENDATARIO` y `CONVIVIENTE`.

| Regla | Respuesta si no se cumple |
| --- | --- |
| `PROPIETARIO_ADMIN` solo lo asigna el staff | 403 |
| Los demás roles los asigna el staff o el `PROPIETARIO_ADMIN` activo de **esa** vivienda; el administrador del terreno no tiene esa autoridad | 403 |
| Una persona tiene una sola participación por vivienda | 400 |
| La persona debe existir y el rol debe ser válido | 400 |
| No se elimina a la persona que es el único `PROPIETARIO_ADMIN` activo de una vivienda | 409 |

Las reglas se comprueban antes de guardar: primero la autoridad (403), luego los datos y el duplicado (400) y, solo entonces, se guarda (201). Ningún rechazo modifica la BD.

Supuestos:
- el staff nombra al primer `PROPIETARIO_ADMIN`;
- `PROPIETARIO_ADMIN` incluye la condición de propietario;
- por ahora, cambiar el rol o desactivar una participación se hace desde Django Admin.

## 10. Control de accesos: `POST /api/intentos-acceso/`

Simula que una persona pide abrir un punto de acceso desde la app. El cliente envía **solo** el punto; el servidor calcula todo lo demás.

```http
POST /api/intentos-acceso/
Authorization: Bearer <access de diego>
Content-Type: application/json

{"acceso": 1}
```

```json
{
  "id": 317,
  "acceso": 1,
  "acceso_nombre": "Porton principal",
  "terreno": 1,
  "persona": 2,
  "persona_nombre": "Diego Soto",
  "medio": "APP",
  "credencial": null,
  "fecha_hora": "2026-12-02T21:30:00.123456-03:00",
  "resultado": "PERMITIDO",
  "motivo": "AUTORIZADO"
}
```

| Respuesta | Cuándo | ¿Se guarda? |
| --- | --- | --- |
| **201** | La petición es válida, **también si el resultado es DENEGADO**: el intento queda en el historial | Sí: la persona de la cuenta, el punto, el medio `APP`, la fecha y hora del servidor, el resultado y el motivo. `credencial` y los campos RFID quedan en `null` |
| **400** | Falta `acceso` o no es un entero; el body no es un objeto JSON; o el body trae `persona`, `resultado`, `motivo`, `fecha_hora`, `medio`, `credencial`, `uid_recibido`, `estado_dispositivo` o `contexto_proximidad` ("Estos campos los calcula el servidor") | No |
| **401** | Sin token o con un token inválido o vencido | No |
| **403** | La cuenta no está vinculada a una persona (incluido un staff sin persona) | No |
| **404** | El punto de acceso no existe | No |

La decisión la toma `decidir_acceso(persona, punto, ahora)` en `accesos/reglas.py`. Las reglas se revisan en este orden y gana la primera que deniega:

| Orden | Condición | Resultado | Motivo |
| --- | --- | --- | --- |
| 1 | El punto está inactivo | DENEGADO | `ACCESO_INACTIVO` |
| 2 | La persona no tiene autorización para ese punto | DENEGADO | `SIN_AUTORIZACION` |
| 3 | La autorización tiene `activa=false` | DENEGADO | `AUTORIZACION_INACTIVA` |
| 4 | La fecha está fuera de `valida_desde` / `valida_hasta` (una fecha vacía no limita) | DENEGADO | `AUTORIZACION_FUERA_DE_VIGENCIA` |
| 5 | En otro caso | PERMITIDO | `AUTORIZADO` |

Vivir en una vivienda o trabajar en un terreno no basta para abrir: lo que cuenta es la autorización del punto. Por eso Tomas (trabajador sin vivienda) entra por el Porton principal y Diego (residente) no entra por la Puerta peatonal.

**Un PERMITIDO es una apertura simulada:** registra que las reglas autorizan el acceso, pero no confirma que un dispositivo físico haya abierto la puerta.

**Flujo RFID (siguiente entrega).** El modelo ya está listo:
- `Credencial` guarda el uid de la tarjeta, su persona y su estado (`ACTIVA`, `SUSPENDIDA` o `REVOCADA`).
- `IntentoAcceso` tiene `medio` (`APP` o `RFID`), `credencial`, `uid_recibido`, `estado_dispositivo` y `contexto_proximidad`, todos opcionales.

Lo que falta es el endpoint del lector: recibirá el uid y el estado del dispositivo, buscará la credencial y registrará el intento con `medio` RFID. Por ahora la API solo registra intentos por `APP`, con esos campos en `null`, y rechaza con 400 que la app los envíe.

## 11. Historial: `GET /api/intentos-acceso/`

**Quién ve qué.** El alcance se aplica siempre antes de los filtros:

| Cuenta | Ve |
| --- | --- |
| `is_staff` | Todos los intentos |
| Persona vinculada | Sus propios intentos y los de los puntos de los terrenos que **administra** (`Terreno.administrador`) |
| `PROPIETARIO_ADMIN` de una vivienda | Solo sus propios intentos: ser `PROPIETARIO_ADMIN` de una vivienda no da acceso al historial del terreno ni al de otros residentes |
| Cuenta sin persona | Lista vacía |

`GET /api/intentos-acceso/{id}/` de un intento fuera del alcance responde **403**, igual que el resto del proyecto. PUT, PATCH y DELETE responden **405** para todos: el historial no se edita ni se borra. En Django Admin también es de solo lectura.

**Filtros.** Son combinables y siempre se aplican dentro del alcance: filtrar por otra persona no muestra intentos ajenos, sino una lista vacía.

| Parámetro | Valor | Ejemplo |
| --- | --- | --- |
| `persona` | id de persona | `/api/intentos-acceso/?persona=2` |
| `acceso` | id del punto de acceso | `/api/intentos-acceso/?acceso=1` |
| `terreno` | id del terreno del punto | `/api/intentos-acceso/?terreno=1` |
| `resultado` | `permitido` o `denegado` (sin distinguir mayúsculas) | `/api/intentos-acceso/?resultado=denegado` |
| `fecha_desde`, `fecha_hasta` | `AAAA-MM-DD`; incluyen el día completo en hora de Chile (`America/Santiago`) | `/api/intentos-acceso/?fecha_desde=2026-11-01&fecha_hasta=2026-11-30` |

Ejemplo combinado: `/api/intentos-acceso/?terreno=1&resultado=denegado&fecha_desde=2026-11-01&page=2`. Un valor inválido, o una `fecha_desde` posterior a `fecha_hasta`, responde **400** indicando el campo y el motivo.

**Orden y paginación.** Del más reciente al más antiguo (`-fecha_hora`), con desempate por `-id`. Páginas de 10 con `?page=N`:

```json
{"count": 46, "next": "http://127.0.0.1:8000/api/intentos-acceso/?page=2", "previous": null, "results": [ ... ]}
```

**Por qué se pagina solo el historial.** La paginación se declara en el ViewSet de intentos (`HistorialPagination`, en `accesos/historial.py`) y no como `DEFAULT_PAGINATION_CLASS` global. Si fuera global, los listados de la entrega 2 dejarían de ser una lista y pasarían a `{count, next, previous, results}`, lo que rompería la colección y a los clientes que ya los usan. Además, el historial es el único listado que crece sin límite.

## 12. Diagrama ER

El diagrama completo está en [`er/`](er/): [PNG](er/diagrama_er_v1.png), [SVG ampliable](er/diagrama_er_v1.svg), la fuente [DOT](er/diagrama_er_v1.dot) y el [archivo de draw.io](er/SmartConnect_ER_v1.drawio) con dos pestañas, **ER v1 completo** y **BD inicial implementada**.
- Todas las tablas del diagrama están implementadas y van en azul, incluida CREDENCIAL.
- Los campos RFID de INTENTO_ACCESO (`credencial_id`, `uid_recibido`, `estado_dispositivo` y `contexto_proximidad`) existen y quedan en `null` en los intentos por APP.

![Diagrama ER](er/diagrama_er_v1.png)

Notación pata de gallo: `||` exactamente uno, `|o` cero o uno y `o<` cero o varios. Los atributos se escriben como `nombre: tipo` con `PK`, `FK`, `UK` y `null`.

**USUARIO y PERSONA.** `USUARIO` es la cuenta de login (la tabla `auth_user` de Django). `PERSONA` es el dominio. Se unen con cero o uno en ambos lados: una persona puede no tener cuenta (un hijo que solo usa su tarjeta) y una cuenta puede no tener persona (staff). El rol no está en `USUARIO`, sino en `PARTICIPACION_VIVIENDA`, porque una persona puede tener roles distintos en viviendas distintas.

**Control de accesos.**
- `TRABAJADOR_TERRENO` vincula a quien trabaja en un terreno sin vivir en él.
- `AUTORIZACION_ACCESO` indica quién puede usar qué punto, y desde y hasta cuándo.
- `INTENTO_ACCESO` es el historial. Usa `PROTECT` hacia la persona y el punto, para que borrar uno de ellos no borre los intentos. `persona_id` admite `null`, reservado para un uid RFID desconocido.
- `CREDENCIAL` es la tarjeta RFID de una persona. Usa `PROTECT` hacia la persona, y el intento la referencia con `PROTECT` y `null`.

Modelo de datos:

```mermaid
erDiagram
    USUARIO |o--o| PERSONA : identifica
    PERSONA ||--o{ TERRENO : administra
    TERRENO ||--o{ VIVIENDA : contiene
    PERSONA ||--o{ PARTICIPACION_VIVIENDA : participa
    VIVIENDA ||--o{ PARTICIPACION_VIVIENDA : tiene
    PERSONA ||--o{ TRABAJADOR_TERRENO : trabaja
    TERRENO ||--o{ TRABAJADOR_TERRENO : emplea
    TERRENO ||--o{ PUNTO_ACCESO : contiene
    VIVIENDA |o--o{ PUNTO_ACCESO : vincula_opcionalmente
    PERSONA ||--o{ AUTORIZACION_ACCESO : recibe
    PUNTO_ACCESO ||--o{ AUTORIZACION_ACCESO : habilita
    PUNTO_ACCESO ||--o{ INTENTO_ACCESO : registra
    PERSONA |o--o{ INTENTO_ACCESO : identificada
    PERSONA ||--o{ CREDENCIAL : posee
    CREDENCIAL |o--o{ INTENTO_ACCESO : utilizada

    USUARIO {
        int id PK
        string username UK
        string password "hash"
        boolean is_staff
        boolean is_active
    }
    PERSONA {
        int id PK
        string codigo UK
        string nombres
        string apellidos
        string email UK
        int usuario_id FK, UK "null"
    }
    TERRENO {
        int id PK
        string codigo UK
        string nombre
        string direccion
        int administrador_id FK
    }
    VIVIENDA {
        int id PK
        int terreno_id FK
        string identificador
        string tipo
    }
    PARTICIPACION_VIVIENDA {
        int id PK
        int persona_id FK
        int vivienda_id FK
        string rol
        boolean activa
    }
    TRABAJADOR_TERRENO {
        int id PK
        int persona_id FK
        int terreno_id FK
        string funcion
        boolean activo
    }
    PUNTO_ACCESO {
        int id PK
        int terreno_id FK
        int vivienda_id FK "null"
        string nombre
        string tipo
        boolean activo
    }
    AUTORIZACION_ACCESO {
        int id PK
        int persona_id FK
        int punto_acceso_id FK
        boolean activa
        datetime valida_desde "null"
        datetime valida_hasta "null"
    }
    CREDENCIAL {
        int id PK
        string uid UK
        int persona_id FK
        string estado
    }
    INTENTO_ACCESO {
        int id PK
        int punto_acceso_id FK
        int persona_id FK "null"
        string medio
        datetime fecha_hora
        string resultado
        string motivo
        int credencial_id FK "null"
        string uid_recibido "null"
        string estado_dispositivo "null"
        string contexto_proximidad "null"
    }
```

| Relación | Cardinalidad | Justificación |
| --- | --- | --- |
| Usuario identifica a Persona | 0..1 en ambos lados | Una persona puede no tener cuenta y una cuenta puede no tener persona (staff) |
| Persona administra Terreno | Persona 0..N terrenos; Terreno exactamente 1 administrador | Cada terreno exige un responsable |
| Terreno contiene Vivienda | Terreno 0..N viviendas; Vivienda exactamente 1 terreno | Se puede registrar el terreno antes de sus viviendas |
| Persona participa en Vivienda | M:N mediante ParticipacionVivienda | El rol depende de la vivienda |
| Persona trabaja en Terreno | M:N mediante TrabajadorTerreno | Un trabajador puede estar en varios terrenos, sin vivienda |
| Terreno contiene PuntoAcceso | Terreno 0..N puntos; PuntoAcceso exactamente 1 terreno | Cada acceso pertenece a un terreno |
| Vivienda vincula PuntoAcceso | Vivienda 0..N puntos; PuntoAcceso 0..1 vivienda | Los accesos comunes no tienen vivienda |
| Persona autorizada en PuntoAcceso | M:N mediante AutorizacionAcceso | Una autorización por persona y punto, con vigencia opcional |
| PuntoAcceso registra IntentoAcceso | PuntoAcceso 0..N intentos; Intento exactamente 1 punto | Todo intento ocurre en un punto |
| Persona identificada en IntentoAcceso | Persona 0..N intentos; Intento 0..1 persona | `null` queda para credenciales desconocidas |
| Persona posee Credencial | Persona 0..N credenciales; Credencial exactamente 1 persona | Una persona puede tener varias tarjetas (por ejemplo, una nueva tras perder otra) |
| Credencial utilizada en IntentoAcceso | Credencial 0..N intentos; Intento 0..1 credencial | Los intentos por APP no usan credencial |

Para regenerar las imágenes desde el DOT se necesita Graphviz (`dot`):

```powershell
dot -Tpng -Gdpi=225 er/diagrama_er_v1.dot -o er/diagrama_er_v1.png
dot -Tsvg er/diagrama_er_v1.dot -o er/diagrama_er_v1.svg
.\.venv\Scripts\python.exe er/limpiar_svg.py er/diagrama_er_v1.svg
```

El último paso quita del SVG las etiquetas transparentes de las relaciones, que solo sirven para distribuir el diagrama.

## 13. Cómo está organizado el código

```text
petición → config/urls.py → views.py → config/permissions.py → serializers.py → models.py → SQLite
```

| Archivo | Qué contiene |
| --- | --- |
| `config/settings.py` | Apps instaladas, SQLite, zona horaria `America/Santiago`, JWT |
| `config/urls.py` | Rutas de token y registro de los recursos en `DefaultRouter` (incluido `intentos-acceso`) |
| `config/permissions.py` | Clases de permiso por alcance y filtros de listados (también `filtrar_intentos`) |
| `config/mixins.py` | Respuesta 409 cuando `PROTECT` impide eliminar, con un mensaje según qué bloquea el borrado |
| `config/filtros.py` | Lectura de ids en query params |
| `personas/` | Persona y su cuenta; comandos `cargar_demo` y `seed_demo` |
| `terrenos/` | Terreno y TrabajadorTerreno (con su consulta de solo lectura) |
| `viviendas/` | Vivienda, ParticipacionVivienda y la operación `participaciones` |
| `accesos/models.py` | PuntoAcceso, AutorizacionAcceso, Credencial e IntentoAcceso |
| `accesos/reglas.py` | `decidir_acceso()`: la regla que usan la API y las semillas |
| `accesos/historial.py` | Filtros del historial y `HistorialPagination` |
| `accesos/views.py` | CRUD de puntos, `IntentoAccesoViewSet` (registrar y consultar) y las consultas de autorizaciones y credenciales |
| `*/tests.py`, `*/test_*.py` y `config/pruebas.py` | Pruebas automáticas y escenarios comunes |

## 14. Pruebas automáticas

En otra terminal, desde la carpeta de `manage.py`:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
```

Los 119 tests usan una BD de prueba separada y cubren:

- La colección de Apidog completa: 121 peticiones, en orden y con login JWT real sobre `seed_demo`, comprobando también `resultado` y `motivo`. Cada rechazo se comprueba sin cambios en la BD; los maestros quedan como estaban y el historial solo crece.
- Login, renovación, 401, 403 por alcance y las reglas de la entrega 2.
- `decidir_acceso()`, regla por regla y en su orden.
- `POST /api/intentos-acceso/`, comprobando lo guardado o que no se guardó nada:
  - residente autorizado y sin autorización;
  - trabajador sin vivienda;
  - autorización inactiva y fuera de vigencia;
  - punto inactivo;
  - 404, 400 (sin `acceso`, no entero o con campos calculados), 401 y 403 sin persona.
- El historial:
  - alcance de residente, administradora y `PROPIETARIO_ADMIN`;
  - cada filtro y sus combinaciones, y fechas inválidas (400);
  - orden con desempate y páginas de 10;
  - 403 en el detalle ajeno, 401 y 405.
- El 409 al borrar personas o puntos con historial, y el admin de intentos de solo lectura.
- `cargar_demo` y `seed_demo`: volumen (~100 por tabla maestra), segunda ejecución sin cambios (credenciales incluidas), relaciones válidas, cada intento sembrado coherente con `decidir_acceso()` y los números de la demo sin cambios (300 intentos, 46 de Ana y 31 de Diego).
- Paginación opcional: sin `page` cada listado sigue siendo una lista; con `page`, páginas de 10 sin repetir ni saltar registros, 404 fuera de rango, `page` con filtros y con alcance.
- Filtros de personas, terrenos, participaciones y puntos de acceso: cada filtro, combinaciones, 400 por tipo de valor inválido y que no amplían el alcance.
- Consultas de solo lectura: alcance de Diego, Tomas, Ana, staff y una cuenta sin persona; Ana recibe 403 al ver la credencial de Diego; `vigente` coincide con `decidir_acceso`; filtros, 400, 401 y 405.
- Credenciales: 400 si el POST trae `credencial` o `uid_recibido` (u otro campo RFID) y 409 al borrar una persona con credenciales.

## 15. Checklist

**Clase 4:**

- [x] Comando de semillas `seed_demo`: ~100 registros por tabla maestra, datos ficticios reconocibles, relaciones válidas, determinista e idempotente.
- [x] Escenarios de prueba: residente autorizado, residente sin permiso para un acceso, trabajador sin vivienda, usuario sin autorización y acceso inactivo.
- [x] Operación `POST /api/intentos-acceso/`: el servidor calcula persona, fecha, resultado y motivo; responde 201 también para DENEGADO, y 400, 401, 403 y 404 sin guardar nada.
- [x] Reglas de decisión en una función reutilizable (`decidir_acceso`) que usan la API y las semillas.
- [x] Historial con alcance por persona y por administrador, filtros, orden y paginación; 403 en el detalle ajeno y 405 al editar o borrar.
- [x] El historial no se pierde: `PROTECT` y admin de solo lectura.
- [x] Colección de Apidog con intentos e historial, que comprueba resultado y motivo y no guarda tokens.
- [x] ER actualizado (DOT, draw.io, PNG y SVG) y README.
- [x] CREDENCIAL y los campos RFID de INTENTO_ACCESO implementados en el modelo, sin cambiar la API ni los datos de la demo.
- [x] Pruebas automáticas (`manage.py test`) en verde.
- [ ] Ejecutar en Apidog las carpetas 9 y 10 sobre `seed_demo` y guardar capturas reales.
- [ ] Demostrar la persistencia del historial reiniciando `runserver`.
- [ ] PR revisados por el compañero (sección 17).
- [ ] Hash final del commit revisado (sección 19).
- [ ] Cada integrante defiende su aporte y una decisión del flujo.

**Entrega 2** (integrada en `main`): cuatro CRUD, asignación a viviendas, JWT, permisos por alcance, ER, datos y colección.

## 16. Observaciones para la siguiente entrega

- **Flujo RFID:** el modelo `Credencial` y los campos ya existen. Falta el endpoint del lector, que recibirá el uid, buscará la credencial (una `SUSPENDIDA` o `REVOCADA` se denegaría) y registrará el intento con `medio` RFID. Un uid desconocido se guardaría con `persona` y `credencial` en `null`.
- **Estado del dispositivo:** recibir la confirmación del dispositivo físico (`estado_dispositivo`, `contexto_proximidad`) para distinguir "autorizado" de "abrió de verdad".
- **CRUD de autorizaciones por API:** hoy se gestionan desde Django Admin y por API solo se consultan. Falta definir quién las administra: el staff, el administrador del terreno o el `PROPIETARIO_ADMIN`, para la puerta de su vivienda.
- Permitir que el propietario administrador cambie el rol o desactive una participación desde la API.
- Revisar el `CASCADE` de Persona sobre participaciones, trabajos y autorizaciones: con historial, puede convenir desactivar personas en vez de eliminarlas.
- Evaluar si un recurso fuera del alcance debe responder 404 en vez de 403, para no revelar qué `id` existen.
- Activar la lista negra de Simple JWT (`token_blacklist`) y la rotación del refresh, para poder cerrar sesión.
- Antes de cualquier despliegue: leer `SECRET_KEY` y `DEBUG` desde variables de entorno y usar contraseñas distintas a la de demo.

## 17. Ramas y PR

Trabajamos con una rama por tarea y commits pequeños en español. Cada rama entra a `main` mediante un PR que revisa el compañero antes de integrarlo.

- **Entrega 2:**
  - PR #1 (`feature/datos-pruebas-docs`): todo el segundo avance.
  - PR #2 (`fix/permisos-revision`): las correcciones de la revisión.
  - PR #3 y PR #4: el ER con `USUARIO` y el README.
- **Clase 4**, en ramas encadenadas (cada una sale de la anterior):
  1. `feature/intentos-acceso`: modelos TrabajadorTerreno, AutorizacionAcceso e IntentoAcceso, `decidir_acceso()` y `POST /api/intentos-acceso/`.
  2. `feature/historial`: consulta del historial con alcance, filtros, orden y paginación.
  3. `feature/semillas`: escenarios en `cargar_demo` y el comando `seed_demo`.
  4. `docs/clase4`: colección de Apidog, ER y README.
  5. `feature/credenciales` (sale de `docs/clase4`): modelo `Credencial` y campos RFID de `IntentoAcceso`, credenciales en las semillas, ER y README.
- `feature/consultas-lectura` (sale de `main`): consultas de solo lectura de trabajadores, autorizaciones y credenciales.
- `feature/filtros-listados` (sale de `main`): filtros en los listados de personas, terrenos, participaciones y puntos de acceso.
- `feature/paginacion-opcional` (sale de `main`): `page` opcional en todos los listados, sin cambiar su formato.

No se suben `.venv`, `db.sqlite3`, `docs/`, contraseñas reales ni `__pycache__`.

## 18. Si algo falla

| Mensaje o síntoma | Cómo resolverlo |
| --- | --- |
| `py` no se reconoce | Revisar la instalación de Python o usar `python` |
| No encuentra `manage.py` | Abrir la terminal dentro de `smartconnect` |
| `No module named django` o `rest_framework_simplejwt` | Ejecutar `pip install -r requirements.txt` con `.\.venv\Scripts\python.exe` |
| `no such table` o `no such column` | Ejecutar `manage.py migrate` |
| 401 en todas las peticiones | Falta el header `Authorization: Bearer <access>`, o el access venció: renovarlo o hacer login otra vez |
| 401 en el login | Usuario o clave incorrectos. `cargar_demo` o `seed_demo` restablecen `Demo1234!` |
| 403 con token válido | La acción está fuera del alcance de esa cuenta, o la cuenta no tiene persona (en intentos); el `detail` explica el motivo |
| Un intento responde 201 con DENEGADO | Es correcto: el intento se registró. El `motivo` explica por qué no se permitió |
| El historial responde 400 | Un filtro tiene un valor inválido; la respuesta indica el campo |
| El historial responde 404 con `?page=` | Esa página no existe: revisar `count` en la página 1 |
| Un listado viene vacío | La cuenta no tiene persona, no administra ni participa en nada, o el filtro no coincide |
| DELETE devuelve 409 | Hay datos relacionados o historial; el `detail` indica qué resolver o sugiere desactivar |
| Puerto 8000 ocupado | Ejecutar `manage.py runserver 8001` y cambiar `base_url` en Apidog |
| Los datos quedaron desordenados | `manage.py flush --noinput` y luego `manage.py seed_demo` (sección 3) |

- [Instalación de Django 5.2](https://docs.djangoproject.com/en/5.2/intro/install/)
- [Permisos en DRF](https://www.django-rest-framework.org/api-guide/permissions/)
- [Paginación en DRF](https://www.django-rest-framework.org/api-guide/pagination/)
- [Simple JWT](https://django-rest-framework-simplejwt.readthedocs.io/)
- [Importación de colecciones Postman en Apidog](https://docs.apidog.com/import-from-postman-635043m0)

## 19. Entrega

- Repositorio: <https://github.com/amaruprog14/smartconnect>
- Hash del commit revisado: pendiente; se agrega después de integrar los PR (`git rev-parse HEAD`).
