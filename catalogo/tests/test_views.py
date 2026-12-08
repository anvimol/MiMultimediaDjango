"""Tests de las vistas del catálogo (sin red: TMDB simulado con mock)."""

from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse

from catalogo.models import Documental, Genero, Participacion, Pelicula, Persona, Serie
from catalogo.tmdb import ErrorTmdb
from discos.models import Disco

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
    "reparto": [{"persona": "Keanu Reeves", "personaje": "Neo"}],
    "caratula_url": None,
}


class VistasCatalogoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.disco = Disco.objects.create(
            nombre="WD Elements", tipo=Disco.Tipo.HDD, capacidad_gb=2000
        )
        cls.genero = Genero.objects.create(nombre="Ciencia ficción")
        cls.pelicula = Pelicula.objects.create(
            titulo="Matrix", anyo=1999, duracion=136, disco=cls.disco, visto=True
        )
        cls.pelicula.generos.add(cls.genero)
        cls.serie = Serie.objects.create(
            titulo="Dexter",
            anyo=2006,
            num_temporadas=8,
            temporadas_propias=5,
            estado=Serie.Estado.FINALIZADA,
        )
        cls.documental = Documental.objects.create(titulo="Cosmos")
        cls.persona = Persona.objects.create(nombre="Keanu Reeves")
        Participacion.objects.create(
            persona=cls.persona,
            contenido=cls.pelicula,
            papel=Participacion.Papel.INTERPRETACION,
            personaje="Neo",
        )

    # ------------------------------------------------------------- Portada

    def test_portada(self):
        respuesta = self.client.get(reverse("portada"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Matrix")
        self.assertContains(respuesta, "Dexter")
        self.assertContains(respuesta, "Cosmos")

    # --------------------------------------------------------------- Listas

    def test_lista_peliculas(self):
        respuesta = self.client.get(reverse("peliculas"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Matrix")
        self.assertNotContains(respuesta, "Dexter")

    def test_lista_peliculas_filtro_texto(self):
        respuesta = self.client.get(reverse("peliculas"), {"q": "matrix"})
        self.assertContains(respuesta, "Matrix")
        respuesta = self.client.get(reverse("peliculas"), {"q": "inexistente"})
        self.assertNotContains(respuesta, "Matrix")
        self.assertContains(respuesta, "No hay resultados con esos filtros")

    def test_lista_peliculas_filtro_genero_y_disco(self):
        respuesta = self.client.get(
            reverse("peliculas"), {"genero": self.genero.pk, "disco": self.disco.pk}
        )
        self.assertContains(respuesta, "Matrix")
        respuesta = self.client.get(reverse("peliculas"), {"disco": "sin"})
        self.assertNotContains(respuesta, "Matrix")

    def test_lista_series_y_documentales(self):
        self.assertContains(self.client.get(reverse("series")), "Dexter")
        # Insignia de series incompletas: 5 de 8 temporadas.
        self.assertContains(self.client.get(reverse("series")), "5/8")
        self.assertContains(self.client.get(reverse("documentales")), "Cosmos")

    # -------------------------------------------------------------- Fichas

    def test_detalle_pelicula(self):
        respuesta = self.client.get(
            reverse("pelicula-detalle", kwargs={"pk": self.pelicula.pk})
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Matrix")
        self.assertContains(respuesta, "WD Elements")
        self.assertContains(respuesta, "Keanu Reeves")
        self.assertContains(respuesta, "Neo")

    def test_detalle_serie(self):
        respuesta = self.client.get(
            reverse("serie-detalle", kwargs={"pk": self.serie.pk})
        )
        self.assertContains(respuesta, "Finalizada")
        # Dexter: 8 temporadas, tengo 5 → aviso de 3 que faltan.
        self.assertContains(respuesta, "me faltan 3")

    def test_ficha_de_persona(self):
        respuesta = self.client.get(
            reverse("persona", kwargs={"pk": self.persona.pk})
        )
        self.assertContains(respuesta, "Keanu Reeves")
        self.assertContains(respuesta, "Matrix")

    def test_busqueda_global(self):
        respuesta = self.client.get(reverse("buscar"), {"q": "matrix"})
        self.assertContains(respuesta, "Matrix")
        respuesta = self.client.get(reverse("buscar"), {"q": "wd"})
        self.assertContains(respuesta, "WD Elements")

    # ----------------------------------------------- Alta manual (sin TMDB)

    def test_formulario_alta_manual_get(self):
        respuesta = self.client.get(reverse("pelicula-nueva"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "form")

    def test_alta_manual_post(self):
        datos = {
            "titulo": "Akira",
            "anyo": "1988",
            "duracion": "124",
            "formato": "1080p",
            "disco": str(self.disco.pk),
            "visto": "on",
            "tmdb_id": "",
        }
        respuesta = self.client.post(reverse("pelicula-nueva"), datos)
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Pelicula.objects.count(), 2)
        akira = Pelicula.objects.get(titulo="Akira")
        self.assertEqual(akira.disco, self.disco)
        self.assertTrue(akira.visto)

    # --------------------------------------------- Alta con datos de TMDB

    def test_alta_tmdb_get_precarga_formulario(self):
        with mock.patch(
            "catalogo.tmdb.detalle_pelicula", return_value=DATOS_PELICULA
        ):
            respuesta = self.client.get(
                reverse("pelicula-nueva") + "?tmdb=603"
            )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Matrix")
        self.assertContains(respuesta, "TMDB")
        # Los géneros llegan como opciones seleccionadas.
        self.assertEqual(Genero.objects.filter(nombre="Acción").count(), 1)

    def test_alta_tmdb_post(self):
        datos = {
            "titulo": "Matrix",
            "titulo_original": "The Matrix",
            "anyo": "1999",
            "sinopsis": "Un hacker descubre la verdad sobre su mundo.",
            "puntuacion": "8.2",
            "generos": [str(g.pk) for g in Genero.objects.all()],
            "duracion": "136",
            "formato": "1080p",
            "disco": str(self.disco.pk),
            "tmdb_id": "603",
        }
        with mock.patch(
            "catalogo.tmdb.detalle_pelicula", return_value=DATOS_PELICULA
        ):
            respuesta = self.client.post(reverse("pelicula-nueva"), datos)
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Pelicula.objects.count(), 2)
        pelicula = Pelicula.objects.get(titulo="Matrix", tmdb_id=603)
        self.assertEqual(pelicula.pais, "Estados Unidos")
        self.assertEqual(pelicula.generos.count(), Genero.objects.count())
        self.assertEqual(
            pelicula.participaciones.count(), 3  # dirección + guion + actor
        )

    def test_alta_tmdb_si_falla_se_guarda_igualmente(self):
        datos = {
            "titulo": "Matrix",
            "formato": "1080p",
            "tmdb_id": "603",
        }
        with mock.patch(
            "catalogo.tmdb.detalle_pelicula", side_effect=ErrorTmdb("sin red")
        ):
            respuesta = self.client.post(reverse("pelicula-nueva"), datos)
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Pelicula.objects.count(), 2)

    def test_alta_serie_tmdb(self):
        datos_serie = {
            "tmdb_id": 46648,
            "titulo": "Dexter",
            "titulo_original": "Dexter",
            "anyo": 2006,
            "num_temporadas": 9,
            "estado": "FINALIZADA",
            "formato": "1080p",
        }
        datos = {
            **datos_serie,
            "num_temporadas": "9",
            "temporadas_propias": "9",
            "estado": "FINALIZADA",
            "tmdb_id": "46648",
        }
        detalle_serie = {
            **datos_serie,
            "sinopsis": "",
            "pais": "US",
            "puntuacion": 8.6,
            "duracion_episodio": 55,
            "generos": ["Drama"],
            "direccion": ["James Manos Jr."],
            "guion": [],
            "reparto": [{"persona": "Michael C. Hall", "personaje": "Dexter Morgan"}],
            "caratula_url": None,
        }
        with mock.patch("catalogo.tmdb.detalle_serie", return_value=detalle_serie):
            respuesta = self.client.post(reverse("serie-nueva"), datos)
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Serie.objects.count(), 2)
        dexter = Serie.objects.get(tmdb_id=46648)
        self.assertEqual(dexter.num_temporadas, 9)
        self.assertEqual(dexter.temporadas_propias, 9)
        self.assertEqual(dexter.estado, "FINALIZADA")

    # ---------------------------------------------------- Sincronizar TMDB

    def test_sincronizar_actualiza_ficha(self):
        pelicula = Pelicula.objects.create(
            titulo="Matrix (vieja)", tmdb_id=603, sinopsis=""
        )
        with mock.patch(
            "catalogo.tmdb.detalle_pelicula", return_value=DATOS_PELICULA
        ):
            respuesta = self.client.post(
                reverse("pelicula-sincronizar", kwargs={"pk": pelicula.pk})
            )
        self.assertEqual(respuesta.status_code, 302)
        pelicula.refresh_from_db()
        self.assertEqual(pelicula.titulo, "Matrix")
        self.assertEqual(pelicula.generos.count(), 2)
        self.assertEqual(pelicula.participaciones.count(), 3)

    def test_sincronizar_sin_id_da_error(self):
        respuesta = self.client.post(
            reverse("pelicula-sincronizar", kwargs={"pk": self.pelicula.pk})
        )
        self.assertEqual(respuesta.status_code, 302)  # vuelve a la ficha

    # ----------------------------------------------------------- Edición

    def test_editar_ficha(self):
        respuesta = self.client.get(
            reverse("pelicula-editar", kwargs={"pk": self.pelicula.pk})
        )
        self.assertEqual(respuesta.status_code, 200)
        respuesta = self.client.post(
            reverse("pelicula-editar", kwargs={"pk": self.pelicula.pk}),
            {"titulo": "Matrix", "formato": "1080p", "visto": "on"},
        )
        self.assertEqual(respuesta.status_code, 302)
        self.pelicula.refresh_from_db()
        self.assertEqual(self.pelicula.formato, "1080p")

    # ------------------------------------------------------------ Borrado

    def test_eliminar_ficha(self):
        respuesta = self.client.post(
            reverse("pelicula-eliminar", kwargs={"pk": self.pelicula.pk})
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Pelicula.objects.count(), 0)
        self.assertEqual(Participacion.objects.count(), 0)

    # --------------------------------------------------- Asistente búsqueda

    @override_settings(TMDB_API_KEY="clave-de-prueba")
    def test_asistente_busqueda_sin_resultados(self):
        with mock.patch(
            "catalogo.tmdb.buscar_peliculas", return_value=[]
        ) as buscar:
            respuesta = self.client.get(
                reverse("pelicula-buscar"), {"q": "cualcosa"}
            )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Sin resultados")
        buscar.assert_called_once_with("cualcosa", None)

    @override_settings(TMDB_API_KEY="clave-de-prueba")
    def test_asistente_busqueda_con_resultados(self):
        resultado = {
            "tmdb_id": 603,
            "titulo": "Matrix",
            "titulo_original": "The Matrix",
            "anyo": "1999",
            "sinopsis": "Sinopsis",
            "puntuacion": 8.2,
            "caratula_url": None,
        }
        with mock.patch(
            "catalogo.tmdb.buscar_peliculas", return_value=[resultado]
        ):
            respuesta = self.client.get(reverse("pelicula-buscar"), {"q": "matrix"})
        self.assertContains(respuesta, "Matrix")
        self.assertContains(respuesta, "Elegir esta")
        self.assertContains(respuesta, "?tmdb=603")
