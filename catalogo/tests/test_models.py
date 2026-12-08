"""Tests de los modelos del catálogo."""

from django.test import TestCase
from django.urls import reverse

from catalogo.models import (
    Documental,
    Genero,
    Participacion,
    Pelicula,
    Persona,
    Serie,
)
from discos.models import Disco


class ModelosCatalogoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.disco = Disco.objects.create(nombre="WD Elements", tipo=Disco.Tipo.HDD)
        cls.genero = Genero.objects.create(nombre="Ciencia ficción")
        cls.persona = Persona.objects.create(nombre="Keanu Reeves")
        cls.pelicula = Pelicula.objects.create(
            titulo="Matrix",
            titulo_original="The Matrix",
            anyo=1999,
            duracion=136,
            disco=cls.disco,
        )
        cls.pelicula.generos.add(cls.genero)
        Participacion.objects.create(
            persona=cls.persona,
            contenido=cls.pelicula,
            papel=Participacion.Papel.INTERPRETACION,
            personaje="Neo",
            orden=0,
        )
        cls.serie = Serie.objects.create(
            titulo="Dexter", anyo=2006, estado=Serie.Estado.FINALIZADA
        )
        cls.documental = Documental.objects.create(titulo="Cosmos")

    def test_str_devuelve_titulo(self):
        self.assertEqual(str(self.pelicula), "Matrix")
        self.assertEqual(str(self.serie), "Dexter")
        self.assertEqual(str(self.genero), "Ciencia ficción")
        self.assertEqual(str(self.persona), "Keanu Reeves")
        self.assertEqual(str(self.disco), "WD Elements")

    def test_url_absolutas(self):
        self.assertEqual(
            self.pelicula.get_absolute_url(),
            reverse("pelicula-detalle", kwargs={"pk": self.pelicula.pk}),
        )
        self.assertEqual(
            self.serie.get_absolute_url(),
            reverse("serie-detalle", kwargs={"pk": self.serie.pk}),
        )
        self.assertEqual(
            self.documental.get_absolute_url(),
            reverse("documental-detalle", kwargs={"pk": self.documental.pk}),
        )
        self.assertEqual(
            self.disco.get_absolute_url(),
            reverse("disco-detalle", kwargs={"pk": self.disco.pk}),
        )

    def test_ordenacion_por_fecha_de_alta(self):
        # La última ficha añadida aparece primero.
        self.assertEqual(Pelicula.objects.first(), self.pelicula)

    def test_propiedades_direccion_y_reparto(self):
        self.assertEqual(list(self.pelicula.direccion), [])
        reparto = list(self.pelicula.reparto)
        self.assertEqual(len(reparto), 1)
        self.assertEqual(reparto[0].personaje, "Neo")

    def test_filmografia_por_persona(self):
        peliculas = Pelicula.objects.filter(participaciones__persona=self.persona)
        self.assertEqual(list(peliculas), [self.pelicula])
        series = Serie.objects.filter(participaciones__persona=self.persona)
        self.assertEqual(series.count(), 0)

    def test_serie_temporadas_propias(self):
        # Sin declarar → nada que calcular.
        self.assertIsNone(self.serie.temporadas_faltan)
        self.assertFalse(self.serie.serie_completa)

        completa = Serie.objects.create(
            titulo="Chernobyl", num_temporadas=1, temporadas_propias=1
        )
        self.assertEqual(completa.temporadas_faltan, 0)
        self.assertTrue(completa.serie_completa)

        incompleta = Serie.objects.create(
            titulo="Los Soprano", num_temporadas=6, temporadas_propias=4
        )
        self.assertEqual(incompleta.temporadas_faltan, 2)
        self.assertFalse(incompleta.serie_completa)

    def test_participacion_duplicada_rechazada(self):
        from django.db import IntegrityError

        with self.assertRaises(IntegrityError):
            Participacion.objects.create(
                persona=self.persona,
                contenido=self.pelicula,
                papel=Participacion.Papel.INTERPRETACION,
            )

    def test_borrar_disco_no_borra_ficha(self):
        self.disco.delete()
        self.pelicula.refresh_from_db()
        self.assertIsNone(self.pelicula.disco)
        self.assertEqual(Pelicula.objects.count(), 1)
