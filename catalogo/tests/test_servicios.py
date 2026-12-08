"""Tests de la aplicación de datos de TMDB a los modelos."""

from django.test import TestCase

from catalogo.models import Genero, Participacion, Pelicula, Serie
from catalogo.servicios import (
    aplicar_extras_tmdb,
    inicial_desde_tmdb,
    sincronizar_campos_tmdb,
    vincular_personas_tmdb,
)

DATOS_PELICULA = {
    "tmdb_id": 603,
    "titulo": "Matrix",
    "titulo_original": "The Matrix",
    "anyo": 1999,
    "sinopsis": "Un hacker descubre la verdad sobre su mundo.",
    "pais": "Estados Unidos",
    "puntuacion": 8.2,
    "duracion": 136,
    "generos": ["Acción", "Ciencia ficción"],
    "direccion": ["Lana Wachowski"],
    "guion": ["Lilly Wachowski"],
    "reparto": [
        {"persona": "Keanu Reeves", "personaje": "Neo"},
        {"persona": "Carrie-Anne Moss", "personaje": "Trinity"},
    ],
    "caratula_url": None,
}

DATOS_SERIE = {
    "tmdb_id": 46648,
    "titulo": "Dexter",
    "titulo_original": "Dexter",
    "anyo": 2006,
    "sinopsis": "Un forense con oscuro pasatiempo.",
    "pais": "US",
    "puntuacion": 8.6,
    "num_temporadas": 9,
    "estado": "FINALIZADA",
    "duracion_episodio": 55,
    "generos": ["Drama"],
    "direccion": ["James Manos Jr."],
    "guion": [],
    "reparto": [{"persona": "Michael C. Hall", "personaje": "Dexter Morgan"}],
    "caratula_url": None,
}


class InicialDesdeTmdbTests(TestCase):
    def test_crea_generos_y_prepara_valores(self):
        inicial = inicial_desde_tmdb(DATOS_PELICULA)
        self.assertEqual(inicial["titulo"], "Matrix")
        self.assertEqual(inicial["anyo"], 1999)
        self.assertEqual(inicial["duracion"], 136)
        self.assertEqual(
            sorted(Genero.objects.values_list("nombre", flat=True)),
            ["Acción", "Ciencia ficción"],
        )
        self.assertEqual(len(inicial["generos"]), 2)

    def test_campos_de_serie(self):
        inicial = inicial_desde_tmdb(DATOS_SERIE, es_serie=True)
        self.assertEqual(inicial["num_temporadas"], 9)
        self.assertEqual(inicial["estado"], "FINALIZADA")
        self.assertEqual(inicial["duracion_episodio"], 55)
        self.assertNotIn("duracion", inicial)


class VincularPersonasTests(TestCase):
    def test_crea_participaciones(self):
        pelicula = Pelicula.objects.create(titulo="Matrix")
        vincular_personas_tmdb(pelicula, DATOS_PELICULA)
        self.assertEqual(Participacion.objects.count(), 4)  # dirección + guion + 2 actores
        reparto = list(pelicula.reparto)
        self.assertEqual(reparto[0].personaje, "Neo")  # orden 0
        self.assertEqual(reparto[1].personaje, "Trinity")

    def test_reemplazar_borra_las_anteriores(self):
        pelicula = Pelicula.objects.create(titulo="Matrix")
        vincular_personas_tmdb(pelicula, DATOS_PELICULA)
        self.assertEqual(Participacion.objects.count(), 4)
        nuevos_datos = {
            **DATOS_PELICULA,
            "direccion": ["Otra Persona"],
            "guion": [],
            "reparto": [{"persona": "Alguien Nuevo", "personaje": "X"}],
        }
        vincular_personas_tmdb(pelicula, nuevos_datos, reemplazar=True)
        self.assertEqual(Participacion.objects.count(), 2)
        # La dirección ahora es la nueva persona, no la anterior.
        self.assertEqual(
            [p.nombre for p in pelicula.direccion], ["Otra Persona"]
        )

        from catalogo.models import Persona

        self.assertEqual(
            list(
                Participacion.objects.filter(
                    persona__nombre="Alguien Nuevo"
                ).values_list("personaje", flat=True)
            ),
            ["X"],
        )


class AplicarExtrasTests(TestCase):
    def test_aplica_pais_e_id(self):
        pelicula = Pelicula.objects.create(titulo="Matrix")
        aplicar_extras_tmdb(pelicula, DATOS_PELICULA)
        self.assertEqual(pelicula.pais, "Estados Unidos")
        self.assertEqual(pelicula.tmdb_id, 603)
        # Sin caratula_url no toca el ImageField.
        self.assertFalse(pelicula.caratula)


class SincronizarCamposTests(TestCase):
    def test_actualiza_campos_y_generos(self):
        pelicula = Pelicula.objects.create(
            titulo="Matrix (copia vieja)", anyo=2001, sinopsis=""
        )
        sincronizar_campos_tmdb(pelicula, DATOS_PELICULA)
        self.assertEqual(pelicula.titulo, "Matrix")
        self.assertEqual(pelicula.anyo, 1999)
        self.assertEqual(pelicula.duracion, 136)
        self.assertEqual(pelicula.generos.count(), 2)

    def test_actualiza_campos_de_serie(self):
        serie = Serie.objects.create(titulo="Dexter (vieja)", num_temporadas=2)
        sincronizar_campos_tmdb(serie, DATOS_SERIE)
        self.assertEqual(serie.num_temporadas, 9)
        self.assertEqual(serie.estado, "FINALIZADA")
        self.assertEqual(serie.duracion_episodio, 55)
