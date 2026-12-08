"""Tests del módulo de discos."""

from django.test import TestCase
from django.urls import reverse

from catalogo.models import Documental, Pelicula, Serie
from discos.models import Disco


class DiscosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.disco = Disco.objects.create(
            nombre="WD Elements",
            tipo=Disco.Tipo.HDD,
            capacidad_gb=2000,
            ubicacion="Estantería A",
        )
        cls.vacio = Disco.objects.create(nombre="Toshiba 1TB", tipo=Disco.Tipo.HDD)
        cls.pelicula = Pelicula.objects.create(
            titulo="Matrix", disco=cls.disco, tamano_gb=8.5
        )
        cls.serie = Serie.objects.create(titulo="Dexter", disco=cls.disco)
        cls.documental = Documental.objects.create(titulo="Cosmos")  # sin disco

    def test_str(self):
        self.assertEqual(str(self.disco), "WD Elements")

    def test_lista_discos(self):
        respuesta = self.client.get(reverse("discos"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "WD Elements")
        self.assertContains(respuesta, "Toshiba 1TB")
        self.assertContains(respuesta, "🎞️ 1 · 📺 1 · 🌍 0")

    def test_detalle_disco_contenido(self):
        respuesta = self.client.get(
            reverse("disco-detalle", kwargs={"pk": self.disco.pk})
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Matrix")
        self.assertContains(respuesta, "Dexter")
        self.assertNotContains(respuesta, "Cosmos")
        # Ocupación estimada a partir de tamaños declarados (formato español).
        self.assertContains(respuesta, "8,5 GB")

    def test_crear_disco(self):
        datos = {
            "nombre": "LaCie 4TB",
            "tipo": "SSD",
            "capacidad_gb": "4000",
            "ubicacion": "Cajón",
        }
        respuesta = self.client.post(reverse("disco-nuevo"), datos)
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(Disco.objects.filter(nombre="LaCie 4TB").exists())

    def test_editar_disco(self):
        respuesta = self.client.post(
            reverse("disco-editar", kwargs={"pk": self.vacio.pk}),
            {"nombre": "Toshiba 1TB", "tipo": "HDD", "notas": "Revisar"},
        )
        self.assertEqual(respuesta.status_code, 302)
        self.vacio.refresh_from_db()
        self.assertEqual(self.vacio.notas, "Revisar")

    def test_eliminar_disco_deja_fichas_sin_disco(self):
        respuesta = self.client.post(
            reverse("disco-eliminar", kwargs={"pk": self.disco.pk})
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Disco.objects.count(), 1)
        self.pelicula.refresh_from_db()
        self.assertIsNone(self.pelicula.disco)
