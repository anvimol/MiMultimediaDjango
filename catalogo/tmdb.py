"""Cliente minimalista de la API de TMDB (themoviedb.org).

Solo usa la librería estándar (urllib), no hace falta instalar nada.
Documentación de la API: https://developer.themoviedb.org/reference

Los datos se solicitan en español (TMDB_LANGUAGE de settings) y todas las
funciones devuelven diccionarios sencillos o listas de diccionarios.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.files.base import ContentFile

API_BASE = "https://api.themoviedb.org/3"
IMAGENES_BASE = "https://image.tmdb.org/t/p"
TIEMPO_LIMITE = 15  # segundos


class ErrorTmdb(Exception):
    """Error al consultar la API de TMDB."""


def configurado():
    """Indica si hay clave de API configurada en .env."""
    return bool(getattr(settings, "TMDB_API_KEY", ""))


def _get(ruta, **parametros):
    if not configurado():
        raise ErrorTmdb("No hay clave de API de TMDB configurada en .env.")
    parametros.setdefault("language", getattr(settings, "TMDB_LANGUAGE", "es-ES"))
    parametros["api_key"] = settings.TMDB_API_KEY
    url = f"{API_BASE}/{ruta}?{urllib.parse.urlencode(parametros)}"
    peticion = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "MiMultimedia"},
    )
    try:
        with urllib.request.urlopen(peticion, timeout=TIEMPO_LIMITE) as respuesta:
            datos = json.loads(respuesta.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise ErrorTmdb(
                "TMDB rechazó la clave de API (HTTP 401): revísala en .env."
            ) from exc
        raise ErrorTmdb(f"TMDB devolvió el error HTTP {exc.code}.") from exc
    except urllib.error.URLError as exc:
        raise ErrorTmdb(f"No se pudo conectar con TMDB: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise ErrorTmdb("TMDB devolvió una respuesta no válida.") from exc
    return datos


def _url_caratula(ruta_relativa, tamano="w500"):
    """Convierte un poster_path de TMDB en URL absoluta descargable."""
    if not ruta_relativa:
        return None
    return f"{IMAGENES_BASE}/{tamano}{ruta_relativa}"


def _anyo(fecha):
    return (fecha or "")[:4] or None


# ---------------------------------------------------------------- Búsquedas


def buscar_peliculas(texto, anyo=None):
    """Busca películas (y, por tanto, también documentales)."""
    parametros = {"query": texto}
    if anyo:
        parametros["year"] = anyo
    datos = _get("search/movie", **parametros)
    return [_resultado_pelicula(fila) for fila in datos.get("results", [])]


def _resultado_pelicula(fila):
    return {
        "tmdb_id": fila["id"],
        "titulo": fila.get("title") or fila.get("original_title") or f"TMDB {fila['id']}",
        "titulo_original": fila.get("original_title", ""),
        "anyo": _anyo(fila.get("release_date")),
        "sinopsis": fila.get("overview", ""),
        "puntuacion": fila.get("vote_average") or None,
        "caratula_url": _url_caratula(fila.get("poster_path"), "w185"),
    }


def buscar_series(texto, anyo=None):
    """Busca series de TV por título y año de estreno (opcional)."""
    parametros = {"query": texto}
    if anyo:
        parametros["first_air_date_year"] = anyo
    datos = _get("search/tv", **parametros)
    return [_resultado_serie(fila) for fila in datos.get("results", [])]


def _resultado_serie(fila):
    return {
        "tmdb_id": fila["id"],
        "titulo": fila.get("name") or fila.get("original_name") or f"TMDB {fila['id']}",
        "titulo_original": fila.get("original_name", ""),
        "anyo": _anyo(fila.get("first_air_date")),
        "sinopsis": fila.get("overview", ""),
        "puntuacion": fila.get("vote_average") or None,
        "caratula_url": _url_caratula(fila.get("poster_path"), "w185"),
    }


# ----------------------------------------------------------------- Detalles


def detalle_pelicula(tmdb_id):
    """Ficha completa de una película, con reparto y dirección."""
    d = _get(f"movie/{tmdb_id}", append_to_response="credits")
    equipo = d.get("credits", {}).get("crew", [])
    return {
        "tmdb_id": d["id"],
        "titulo": d.get("title") or "",
        "titulo_original": d.get("original_title", ""),
        "anyo": _anyo(d.get("release_date")),
        "sinopsis": d.get("overview", ""),
        "pais": ", ".join(
            pais["name"] for pais in d.get("production_countries", [])
        ),
        "puntuacion": _redondear(d.get("vote_average")),
        "duracion": d.get("runtime"),
        "generos": [genero["name"] for genero in d.get("genres", [])],
        "direccion": [
            miembro["name"] for miembro in equipo if miembro.get("job") == "Director"
        ],
        "guion": list(
            dict.fromkeys(
                miembro["name"]
                for miembro in equipo
                if miembro.get("job") in ("Screenplay", "Writer")
            )
        )[:5],
        "reparto": [
            {"persona": miembro["name"], "personaje": miembro.get("character", "")}
            for miembro in d.get("credits", {}).get("cast", [])[:15]
        ],
        "caratula_url": _url_caratula(d.get("poster_path")),
    }


def detalle_serie(tmdb_id):
    """Ficha completa de una serie, con reparto y creadores."""
    d = _get(f"tv/{tmdb_id}", append_to_response="credits")
    estados = {
        "Returning Series": "EMISION",
        "Ended": "FINALIZADA",
        "Canceled": "FINALIZADA",
    }
    duraciones = d.get("episode_run_time") or []
    return {
        "tmdb_id": d["id"],
        "titulo": d.get("name") or "",
        "titulo_original": d.get("original_name", ""),
        "anyo": _anyo(d.get("first_air_date")),
        "sinopsis": d.get("overview", ""),
        "pais": ", ".join(d.get("origin_country", [])),
        "puntuacion": _redondear(d.get("vote_average")),
        "num_temporadas": d.get("number_of_seasons") or 1,
        "estado": estados.get(d.get("status", ""), "DESCONOCIDO"),
        "duracion_episodio": duraciones[0] if duraciones else None,
        "generos": [genero["name"] for genero in d.get("genres", [])],
        "direccion": [miembro["name"] for miembro in d.get("created_by", [])],
        "guion": [],
        "reparto": [
            {"persona": miembro["name"], "personaje": miembro.get("character", "")}
            for miembro in d.get("credits", {}).get("cast", [])[:15]
        ],
        "caratula_url": _url_caratula(d.get("poster_path")),
    }


# --------------------------------------------------------------- Descargas


def descargar_caratula(url):
    """Descarga una carátula y la devuelve como ContentFile para ImageField."""
    if not url:
        return None
    peticion = urllib.request.Request(url, headers={"User-Agent": "MiMultimedia"})
    try:
        with urllib.request.urlopen(peticion, timeout=TIEMPO_LIMITE) as respuesta:
            datos = respuesta.read()
    except urllib.error.URLError as exc:
        raise ErrorTmdb(
            f"No se pudo descargar la carátula: {exc.reason}"
        ) from exc
    nombre = url.rstrip("/").rsplit("/", 1)[-1] or "caratula.jpg"
    if "." not in nombre:
        nombre += ".jpg"
    return ContentFile(datos, name=nombre)


def _redondear(valor):
    """Redondea la nota de TMDB a un decimal (0.0–10.0)."""
    if valor is None:
        return None
    return round(float(valor), 1)
