"""Tests del cliente de TMDB, con respuestas simuladas (sin red)."""

import json
from unittest import mock
from urllib.error import HTTPError

from django.test import TestCase, override_settings

from catalogo import tmdb
from catalogo.tmdb import ErrorTmdb


class RespuestaFalsa:
    """Sustituto de la respuesta HTTP devuelta por urlopen."""

    def __init__(self, contenido):
        self._contenido = contenido

    def read(self):
        return self._contenido

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def respuesta_json(datos):
    return RespuestaFalsa(json.dumps(datos).encode("utf-8"))


JSON_PELICULA = {
    "id": 603,
    "title": "Matrix",
    "original_title": "The Matrix",
    "release_date": "1999-03-31",
    "overview": "Un hacker descubre la verdad sobre su mundo.",
    "production_countries": [{"name": "Estados Unidos"}],
    "vote_average": 8.219,
    "runtime": 136,
    "genres": [{"name": "Acción"}, {"name": "Ciencia ficción"}],
    "credits": {
        "crew": [
            {"name": "Lana Wachowski", "job": "Director"},
            {"name": "Lilly Wachowski", "job": "Screenplay"},
            {"name": "Lilly Wachowski", "job": "Writer"},
        ],
        "cast": [
            {"name": "Keanu Reeves", "character": "Neo", "order": 0},
            {"name": "Carrie-Anne Moss", "character": "Trinity", "order": 1},
        ],
    },
    "poster_path": "/abc123.jpg",
}

JSON_SERIE = {
    "id": 46648,
    "name": "Dexter",
    "original_name": "Dexter",
    "first_air_date": "2006-10-01",
    "overview": "Un forense con oscuro pasatiempo.",
    "origin_country": ["US"],
    "vote_average": 8.6,
    "number_of_seasons": 9,
    "status": "Ended",
    "episode_run_time": [55, 60],
    "genres": [{"name": "Drama"}],
    "created_by": [{"name": "James Manos Jr."}],
    "credits": {"cast": [{"name": "Michael C. Hall", "character": "Dexter Morgan"}]},
    "poster_path": "/dexter.jpg",
}


@override_settings(TMDB_API_KEY="clave-de-prueba")
class TmdbTests(TestCase):
    def _llamada(self, respuesta):
        with mock.patch("urllib.request.urlopen") as abrir:
            abrir.return_value = respuesta
            self.url = abrir.call_args[0][0].full_url
        return self.url

    def test_sin_clave_da_error_claro(self):
        with override_settings(TMDB_API_KEY=""):
            with self.assertRaisesRegex(ErrorTmdb, "clave"):
                tmdb.buscar_peliculas("Matrix")

    def test_buscar_peliculas(self):
        with mock.patch("urllib.request.urlopen") as abrir:
            abrir.return_value = respuesta_json(
                {
                    "results": [
                        {
                            "id": 603,
                            "title": "Matrix",
                            "original_title": "The Matrix",
                            "release_date": "1999-03-31",
                            "overview": "Sinopsis",
                            "vote_average": 8.2,
                            "poster_path": "/abc.jpg",
                        }
                    ]
                }
            )
            resultados = tmdb.buscar_peliculas("Cadena de favores", 2000)
        url = abrir.call_args[0][0].full_url
        self.assertIn("search/movie?", url)
        self.assertIn("query=Cadena+de+favores", url)
        self.assertIn("year=2000", url)
        self.assertIn("language=es-ES", url)
        self.assertIn("api_key=clave-de-prueba", url)
        self.assertEqual(len(resultados), 1)
        self.assertEqual(resultados[0]["tmdb_id"], 603)
        self.assertEqual(resultados[0]["anyo"], "1999")
        self.assertTrue(resultados[0]["caratula_url"].endswith("/abc.jpg"))

    def test_buscar_series(self):
        with mock.patch("urllib.request.urlopen") as abrir:
            abrir.return_value = respuesta_json(
                {"results": [{"id": 46648, "name": "Dexter", "first_air_date": "2006-10-01"}]}
            )
            resultados = tmdb.buscar_series("Dexter")
        url = abrir.call_args[0][0].full_url
        self.assertIn("search/tv?", url)
        self.assertEqual(resultados[0]["titulo"], "Dexter")

    def test_detalle_pelicula(self):
        with mock.patch("urllib.request.urlopen") as abrir:
            abrir.return_value = respuesta_json(JSON_PELICULA)
            datos = tmdb.detalle_pelicula(603)
        url = abrir.call_args[0][0].full_url
        self.assertIn("movie/603?", url)
        self.assertIn("append_to_response=credits", url)
        self.assertEqual(datos["titulo"], "Matrix")
        self.assertEqual(datos["anyo"], "1999")
        self.assertEqual(datos["pais"], "Estados Unidos")
        self.assertEqual(datos["puntuacion"], 8.2)
        self.assertEqual(datos["duracion"], 136)
        self.assertEqual(datos["generos"], ["Acción", "Ciencia ficción"])
        self.assertEqual(datos["direccion"], ["Lana Wachowski"])
        # El guion se deduplica (Screenplay + Writer de la misma persona).
        self.assertEqual(datos["guion"], ["Lilly Wachowski"])
        self.assertEqual(datos["reparto"][0]["personaje"], "Neo")
        self.assertTrue(datos["caratula_url"].endswith("w500/abc123.jpg"))

    def test_detalle_serie(self):
        with mock.patch("urllib.request.urlopen") as abrir:
            abrir.return_value = respuesta_json(JSON_SERIE)
            datos = tmdb.detalle_serie(46648)
        url = abrir.call_args[0][0].full_url
        self.assertIn("tv/46648?", url)
        self.assertEqual(datos["titulo"], "Dexter")
        self.assertEqual(datos["estado"], "FINALIZADA")
        self.assertEqual(datos["num_temporadas"], 9)
        self.assertEqual(datos["duracion_episodio"], 55)
        self.assertEqual(datos["direccion"], ["James Manos Jr."])
        self.assertEqual(datos["reparto"][0]["persona"], "Michael C. Hall")

    def test_error_http_401_mensaje_claro(self):
        with mock.patch("urllib.request.urlopen") as abrir:
            abrir.side_effect = HTTPError(
                "https://api.themoviedb.org/3", 401, "Unauthorized", None, None
            )
            with self.assertRaisesRegex(ErrorTmdb, "401"):
                tmdb.buscar_peliculas("Matrix")

    def test_descargar_caratula(self):
        with mock.patch("urllib.request.urlopen") as abrir:
            abrir.return_value = RespuestaFalsa(b"\xff\xd8datos-falsos")
            contenido = tmdb.descargar_caratula(
                "https://image.tmdb.org/t/p/w500/abc.jpg"
            )
        self.assertEqual(contenido.name, "abc.jpg")
        self.assertEqual(contenido.read(), b"\xff\xd8datos-falsos")

    def test_descargar_caratula_sin_url(self):
        self.assertIsNone(tmdb.descargar_caratula(None))
