"""URLs del módulo de discos."""

from django.urls import path

from . import views

urlpatterns = [
    path("discos/", views.ListaDiscos.as_view(), name="discos"),
    path("discos/nuevo/", views.CrearDisco.as_view(), name="disco-nuevo"),
    path("discos/<int:pk>/", views.DetalleDisco.as_view(), name="disco-detalle"),
    path("discos/<int:pk>/editar/", views.EditarDisco.as_view(), name="disco-editar"),
    path("discos/<int:pk>/eliminar/", views.EliminarDisco.as_view(), name="disco-eliminar"),
]
