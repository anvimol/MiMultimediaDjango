"""Admin del módulo de discos."""

from django.contrib import admin

from .models import Disco


@admin.register(Disco)
class DiscoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tipo", "capacidad_gb", "ubicacion", "creado")
    list_filter = ("tipo",)
    search_fields = ("nombre", "ubicacion")
