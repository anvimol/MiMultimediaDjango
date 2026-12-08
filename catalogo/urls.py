"""URLs del catálogo."""

from django.urls import path

from . import views

urlpatterns = [
    path("", views.Portada.as_view(), name="portada"),
    path("buscar/", views.buscar, name="buscar"),
    path("personas/<int:pk>/", views.DetallePersona.as_view(), name="persona"),

    # Películas
    path("peliculas/", views.ListaPeliculas.as_view(), name="peliculas"),
    path("peliculas/buscar/", views.BuscarPeliculasTmdb.as_view(), name="pelicula-buscar"),
    path("peliculas/nueva/", views.CrearPelicula.as_view(), name="pelicula-nueva"),
    path("peliculas/<int:pk>/", views.DetallePelicula.as_view(), name="pelicula-detalle"),
    path("peliculas/<int:pk>/editar/", views.EditarPelicula.as_view(), name="pelicula-editar"),
    path("peliculas/<int:pk>/eliminar/", views.EliminarPelicula.as_view(), name="pelicula-eliminar"),
    path(
        "peliculas/<int:pk>/sincronizar/",
        views.sincronizar_tmdb,
        {"tipo": "pelicula"},
        name="pelicula-sincronizar",
    ),

    # Series
    path("series/", views.ListaSeries.as_view(), name="series"),
    path("series/buscar/", views.BuscarSeriesTmdb.as_view(), name="serie-buscar"),
    path("series/nueva/", views.CrearSerie.as_view(), name="serie-nueva"),
    path("series/<int:pk>/", views.DetalleSerie.as_view(), name="serie-detalle"),
    path("series/<int:pk>/editar/", views.EditarSerie.as_view(), name="serie-editar"),
    path("series/<int:pk>/eliminar/", views.EliminarSerie.as_view(), name="serie-eliminar"),
    path(
        "series/<int:pk>/sincronizar/",
        views.sincronizar_tmdb,
        {"tipo": "serie"},
        name="serie-sincronizar",
    ),

    # Documentales
    path("documentales/", views.ListaDocumentales.as_view(), name="documentales"),
    path("documentales/buscar/", views.BuscarDocumentalesTmdb.as_view(), name="documental-buscar"),
    path("documentales/nueva/", views.CrearDocumental.as_view(), name="documental-nueva"),
    path("documentales/<int:pk>/", views.DetalleDocumental.as_view(), name="documental-detalle"),
    path("documentales/<int:pk>/editar/", views.EditarDocumental.as_view(), name="documental-editar"),
    path("documentales/<int:pk>/eliminar/", views.EliminarDocumental.as_view(), name="documental-eliminar"),
    path(
        "documentales/<int:pk>/sincronizar/",
        views.sincronizar_tmdb,
        {"tipo": "documental"},
        name="documental-sincronizar",
    ),
]
