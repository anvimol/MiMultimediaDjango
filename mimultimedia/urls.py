"""URL principal del proyecto MiMultimedia."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve as servir_archivos

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("catalogo.urls")),
    path("", include("discos.urls")),
]

if settings.DEBUG:
    # Sirve las carátulas durante el desarrollo.
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    # Sin nginx (pruebas en hosting gratuito): sirve /media/ directamente.
    # Aceptable para un uso personal de prueba; en producción real, lo
    # serviría el servidor web o un almacenamiento externo.
    urlpatterns += [
        re_path(
            r"^media/(?P<path>.*)$",
            servir_archivos,
            {"document_root": settings.MEDIA_ROOT},
        ),
    ]
