# MiMultimedia

Gestor personal de biblioteca multimedia hecho con **Django 6** y **SQLite**:
películas, series de TV, documentales y discos de almacenamiento, con
**búsqueda de metadatos en internet** (TMDB, en español): sinopsis, actores,
dirección, duración, puntuación y carátula se rellenan automáticamente.

## Requisitos

- El entorno virtual ya creado en `.venv/` (Python 3.14)
- `pip install -r requirements.txt`

## Puesta en marcha

### La forma rápida: `arrancar.sh`

```bash
./arrancar.sh          # http://127.0.0.1:8000
./arrancar.sh 8080     # otro puerto
./arrancar.sh lan      # accesible desde cualquier equipo de tu red local
./arrancar.sh lan 8080
```

El script entra en `.venv/` él solo y arranca el servidor (para con `Ctrl+C`).

**Desde VS Code** también puedes usar el menú *Terminal → Run Task…*:

- **Arrancar MiMultimedia** — lanza `./arrancar.sh`
- **Arrancar en la red local** — lanza `./arrancar.sh lan`
- **Tests (manage.py test)** — ejecuta la suite de tests

### A mano, paso a paso

```bash
# 1. Base de datos
.venv/bin/python manage.py migrate

# 2. Usuario para el panel de administración (ya hay uno: admin / admin)
.venv/bin/python manage.py createsuperuser

# 3. Arrancar
.venv/bin/python manage.py runserver
```

Abre <http://127.0.0.1:8000/>. Para usarla desde otro equipo de tu red:
`./arrancar.sh lan` y abre `http://<ip-de-tu-equipo>:8000`
(con `DEBUG=True` ya está permitido).

## Clave de TMDB (para la búsqueda en internet)

Sin la clave la aplicación funciona igual (alta manual), pero el asistente
"Añadir desde internet" la necesita:

1. Crea una cuenta gratuita en <https://www.themoviedb.org>
2. **Configuración → API → Solicitar una clave** (tipo *Developer*)
3. Copia la *API Key (v3 auth)* en `.env`:

```ini
TMDB_API_KEY=tu_clave_aqui
```

4. Reinicia `runserver` (el `.env` solo se lee al arrancar)

## Cómo se usa

- **Añadir contenido**: en cada módulo, "Añadir desde internet" → escribe el
  título (y año, opcional) → elige el resultado de TMDB → el formulario llega
  precargado → indica el **disco** y la **ruta del archivo** → guarda.
  También hay "Alta manual" por si TMDB no tiene lo que buscas.
- **Fichas**: cada película/serie/documental se vincula a un disco y guarda
  ruta, formato, tamaño y "vista". El reparto enlaza a páginas de filmografía.
- **Series**: además de las temporadas totales (de TMDB) puedes indicar
  **cuántas tienes tú**; la ficha y el listado avisan de cuántas te faltan
  (p. ej. «5/8») o marcan «✔ las tengo todas».
- **Sincronizar**: botón en cada ficha (si tiene ID de TMDB) para volver a
  traer los datos actuales: título, sinopsis, géneros, reparto y carátula.
- **Discos**: listado con contenido por tipo; la ficha de cada disco muestra
  todo lo guardado en él y la ocupación estimada (suma de tamaños declarados).
- **Búsqueda global**: la caja de la barra superior busca en todo el catálogo.
- **Admin** (`/admin/`): panel de mantenimiento con búsquedas y filtros.

## Tests

```bash
.venv/bin/python manage.py test
```

49 tests: modelos, cliente de TMDB (con respuestas simuladas, sin red),
aplicación de datos y todas las vistas (alta manual, alta desde TMDB
simulada, sincronización, discos…).

## Estructura

```
mimultimedia/      configuración del proyecto (settings, urls)
catalogo/          Películas, Series, Documentales + Géneros y Personas
  ├─ models.py     clase abstracta ObraMedia y los tres modelos de contenido
  ├─ tmdb.py       cliente de la API de TMDB (urllib, sin dependencias)
  ├─ servicios.py  aplica los datos de TMDB a las fichas
  └─ views.py      listas, fichas, asistente de alta, sincronización…
discos/            Discos de almacenamiento (inventario + contenido)
templates/         base con Bootstrap 5 + confirmaciones de borrado
media/caratulas/   carátulas descargadas (no subir a git)
db.sqlite3         base de datos (no subir a git)
.env               claves: SECRET_KEY, DEBUG, TMDB_API_KEY (no subir a git)
```

## Notas de diseño

- Base de datos **SQLite**: para uso personal es rápida, sin servidor y se
  copia con una simple sincronización de archivos.
- La clave de TMDB vive en `.env` (nunca en el código ni en el repositorio).
- Si TMDB falla o no hay clave, todo degrada con avisos: nunca bloquea el
  alta manual.
- Borrar un disco no borra las fichas: quedan «sin asignar» hasta que las
  reasignes (FK `SET_NULL`).
