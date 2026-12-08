"""Vistas del módulo de discos de almacenamiento."""

from django.contrib import messages
from django.db.models import Count, Sum
from django.urls import reverse
from django.views import generic

from catalogo.models import Documental, Pelicula, Serie

from .forms import DiscoForm
from .models import Disco

# (clave en plantillas, modelo de contenido)
MODULOS = (
    ("peliculas", Pelicula),
    ("series", Serie),
    ("documentales", Documental),
)


class ListaDiscos(generic.ListView):
    model = Disco
    context_object_name = "discos"
    template_name = "discos/lista.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        recuentos = {
            disco.id: dict.fromkeys(("peliculas", "series", "documentales"), 0)
            for disco in contexto["discos"]
        }
        for clave, modelo in MODULOS:
            filas = modelo.objects.exclude(disco=None).values("disco").annotate(
                total=Count("pk")
            )
            for fila in filas:
                recuentos[fila["disco"]][clave] = fila["total"]
        for disco in contexto["discos"]:
            cuenta = recuentos[disco.id]
            disco.resumen_contenido = (
                f"🎞️ {cuenta['peliculas']} · "
                f"📺 {cuenta['series']} · "
                f"🌍 {cuenta['documentales']}"
            )
        return contexto


def _ocupacion(disco):
    """Total y desglose por tipo de los GB declarados en las fichas."""
    total = 0
    detalle = {}
    for clave, modelo in MODULOS:
        suma = modelo.objects.filter(disco=disco).aggregate(
            total=Sum("tamano_gb")
        )["total"]
        if suma:
            total += suma
        detalle[clave] = suma
    return total, detalle


class DetalleDisco(generic.DetailView):
    model = Disco
    context_object_name = "disco"
    template_name = "discos/detalle.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        disco = self.object
        contexto["peliculas"] = Pelicula.objects.filter(disco=disco)
        contexto["series"] = Serie.objects.filter(disco=disco)
        contexto["documentales"] = Documental.objects.filter(disco=disco)
        ocupado, por_tipo = _ocupacion(disco)
        contexto.update(
            ocupado_gb=ocupado,
            por_tipo=por_tipo,
        )
        capacidad = disco.capacidad_gb or 0
        if capacidad and ocupado:
            contexto["porcentaje_ocupado"] = min(100, round(ocupado / capacidad * 100))
        else:
            contexto["porcentaje_ocupado"] = 0
        return contexto


class CrearDisco(generic.CreateView):
    model = Disco
    form_class = DiscoForm
    template_name = "discos/formulario.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["titulo_formulario"] = "Nuevo disco"
        return contexto

    def form_valid(self, form):
        messages.success(self.request, "Disco creado.")
        return super().form_valid(form)


class EditarDisco(generic.UpdateView):
    model = Disco
    form_class = DiscoForm
    template_name = "discos/formulario.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["titulo_formulario"] = f"Editar «{self.object}»"
        return contexto

    def form_valid(self, form):
        messages.success(self.request, "Disco actualizado.")
        return super().form_valid(form)


class EliminarDisco(generic.DeleteView):
    model = Disco
    template_name = "confirmar_eliminacion.html"
    context_object_name = "objeto"
    tipo_eliminacion = "el disco"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["tipo_eliminacion"] = self.tipo_eliminacion
        return contexto

    def get_success_url(self):
        return reverse("discos")

    def form_valid(self, form):
        messages.success(
            self.request,
            "Disco eliminado. Las fichas que contenía quedan sin disco asignado.",
        )
        return super().form_valid(form)
