"""Admin del catálogo: panel de mantenimiento de respaldo."""

from django.contrib import admin

from .models import Documental, Genero, Participacion, Pelicula, Persona, Serie


@admin.register(Genero)
class GeneroAdmin(admin.ModelAdmin):
    list_display = ("nombre",)
    search_fields = ("nombre",)


@admin.register(Persona)
class PersonaAdmin(admin.ModelAdmin):
    list_display = ("nombre",)
    search_fields = ("nombre",)


@admin.register(Participacion)
class ParticipacionAdmin(admin.ModelAdmin):
    list_display = ("persona", "papel", "personaje", "content_type", "object_id")
    list_filter = ("papel", "content_type")
    search_fields = ("persona__nombre", "personaje")


class ObraMediaAdmin(admin.ModelAdmin):
    """Opciones comunes para películas, series y documentales."""

    list_filter = ("formato", "visto", "disco", "generos")
    search_fields = ("titulo", "titulo_original", "tmdb_id")
    autocomplete_fields = ("disco",)
    filter_horizontal = ("generos",)


@admin.register(Pelicula)
class PeliculaAdmin(ObraMediaAdmin):
    list_display = ("titulo", "anyo", "duracion", "formato", "disco", "visto", "creado")


@admin.register(Documental)
class DocumentalAdmin(ObraMediaAdmin):
    list_display = ("titulo", "anyo", "duracion", "formato", "disco", "visto", "creado")


@admin.register(Serie)
class SerieAdmin(ObraMediaAdmin):
    list_display = (
        "titulo",
        "anyo",
        "num_temporadas",
        "temporadas_propias",
        "estado",
        "formato",
        "disco",
        "visto",
        "creado",
    )
    list_filter = ("formato", "visto", "disco", "generos", "estado")
