"""Vistas del catálogo: portada, listas, fichas, alta (manual y desde TMDB),
edición, borrado, sincronización y búsqueda global."""

from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import generic

from discos.models import Disco

from . import tmdb
from .forms import DocumentalForm, PeliculaForm, SerieForm
from .models import Documental, Genero, Pelicula, Persona, Serie
from .servicios import (
    aplicar_extras_tmdb,
    inicial_desde_tmdb,
    sincronizar_campos_tmdb,
    vincular_personas_tmdb,
)
from .tmdb import ErrorTmdb


# ------------------------------------------------------------------ Ayudantes


def filtrar_obras(queryset, params):
    """Aplica los filtros de la barra de búsqueda de las listas."""
    texto = (params.get("q") or "").strip()
    if texto:
        queryset = queryset.filter(
            Q(titulo__icontains=texto) | Q(titulo_original__icontains=texto)
        )
    genero = params.get("genero")
    if genero and genero.isdigit():
        queryset = queryset.filter(generos__id=int(genero)).distinct()
    disco = params.get("disco")
    if disco and disco.isdigit():
        queryset = queryset.filter(disco_id=int(disco))
    elif params.get("disco") == "sin":
        queryset = queryset.filter(disco__isnull=True)
    return queryset


def _base_paginacion(request):
    """Cadena de consulta actual sin la página, para los enlaces de paginación."""
    params = request.GET.copy()
    params.pop("page", None)
    return params.urlencode()


# -------------------------------------------------------------------- Listas


class ListaObrasMixin:
    context_object_name = "obras"
    paginate_by = 12
    titulo_modulo = ""
    url_modulo = ""
    url_buscar = ""
    url_nueva = ""

    def get_queryset(self):
        return filtrar_obras(super().get_queryset(), self.request.GET)

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto.update(
            titulo_modulo=self.titulo_modulo,
            url_modulo=self.url_modulo,
            url_buscar=self.url_buscar,
            url_nueva=self.url_nueva,
            generos=Genero.objects.all(),
            discos=Disco.objects.all(),
            paginacion_base=_base_paginacion(self.request),
        )
        return contexto


class ListaPeliculas(ListaObrasMixin, generic.ListView):
    model = Pelicula
    template_name = "catalogo/lista_obras.html"
    titulo_modulo = "Películas"
    url_modulo = "peliculas"
    url_buscar = "pelicula-buscar"
    url_nueva = "pelicula-nueva"


class ListaSeries(ListaObrasMixin, generic.ListView):
    model = Serie
    template_name = "catalogo/lista_obras.html"
    titulo_modulo = "Series"
    url_modulo = "series"
    url_buscar = "serie-buscar"
    url_nueva = "serie-nueva"


class ListaDocumentales(ListaObrasMixin, generic.ListView):
    model = Documental
    template_name = "catalogo/lista_obras.html"
    titulo_modulo = "Documentales"
    url_modulo = "documentales"
    url_buscar = "documental-buscar"
    url_nueva = "documental-nueva"


# ------------------------------------------------------------------- Fichas


class DetalleObra(generic.DetailView):
    context_object_name = "obra"
    template_name = "catalogo/detalle_obra.html"
    titulo_modulo = ""
    es_serie = False
    url_lista = ""
    url_editar = ""
    url_eliminar = ""
    url_sincronizar = ""

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto.update(
            titulo_modulo=self.titulo_modulo,
            es_serie=self.es_serie,
            url_lista=self.url_lista,
            url_editar=self.url_editar,
            url_eliminar=self.url_eliminar,
            url_sincronizar=self.url_sincronizar,
        )
        return contexto


class DetallePelicula(DetalleObra):
    model = Pelicula
    titulo_modulo = "Películas"
    url_lista = "peliculas"
    url_editar = "pelicula-editar"
    url_eliminar = "pelicula-eliminar"
    url_sincronizar = "pelicula-sincronizar"


class DetalleSerie(DetalleObra):
    model = Serie
    titulo_modulo = "Series"
    es_serie = True
    url_lista = "series"
    url_editar = "serie-editar"
    url_eliminar = "serie-eliminar"
    url_sincronizar = "serie-sincronizar"


class DetalleDocumental(DetalleObra):
    model = Documental
    titulo_modulo = "Documentales"
    url_lista = "documentales"
    url_editar = "documental-editar"
    url_eliminar = "documental-eliminar"
    url_sincronizar = "documental-sincronizar"


# ---------------------------------------------------------------------- Alta


class CrearObra(generic.CreateView):
    """Alta de una ficha, a mano o precargada desde TMDB (?tmdb=ID)."""

    template_name = "catalogo/formulario_obra.html"
    context_object_name = "obra"
    tmdb_detalle = ""  # nombre de la función de detalle en catalogo.tmdb
    es_serie = False
    titulo_modulo = ""
    url_lista = ""

    def get_initial(self):
        inicial = super().get_initial()
        tmdb_id = self.request.GET.get("tmdb", "")
        if tmdb_id.isdigit():
            try:
                datos = getattr(tmdb, self.tmdb_detalle)(int(tmdb_id))
            except ErrorTmdb as exc:
                messages.warning(
                    self.request, f"{exc} Puedes rellenar la ficha a mano."
                )
            else:
                self.datos_precargados = datos
                inicial.update(inicial_desde_tmdb(datos, es_serie=self.es_serie))
        return inicial

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto.update(
            titulo_modulo=self.titulo_modulo,
            url_lista=self.url_lista,
            precargado=getattr(self, "datos_precargados", None) is not None,
        )
        return contexto

    def form_valid(self, form):
        self.object = form.save(commit=False)
        datos = self._datos_tmdb()
        if datos:
            # País, ID de TMDB y carátula descargada (lo que el formulario
            # no muestra). Título, sinopsis y géneros ya venían rellenos.
            aplicar_extras_tmdb(self.object, datos)
        self.object.save()
        form.save_m2m()
        if datos:
            vincular_personas_tmdb(self.object, datos)
            messages.success(self.request, "Ficha creada con los datos de TMDB.")
        else:
            messages.success(self.request, "Ficha creada.")
        return HttpResponseRedirect(self.get_success_url())

    def _datos_tmdb(self):
        if not self.object.tmdb_id:
            return None
        try:
            return getattr(tmdb, self.tmdb_detalle)(self.object.tmdb_id)
        except ErrorTmdb as exc:
            messages.warning(
                self.request,
                f"No se pudieron traer los datos de TMDB ({exc}). "
                "La ficha se guardará sin reparto ni carátula.",
            )
            return None


class CrearPelicula(CrearObra):
    model = Pelicula
    form_class = PeliculaForm
    tmdb_detalle = "detalle_pelicula"
    titulo_modulo = "Películas"
    url_lista = "peliculas"


class CrearDocumental(CrearObra):
    model = Documental
    form_class = DocumentalForm
    tmdb_detalle = "detalle_pelicula"  # en TMDB los documentales son películas
    titulo_modulo = "Documentales"
    url_lista = "documentales"


class CrearSerie(CrearObra):
    model = Serie
    form_class = SerieForm
    tmdb_detalle = "detalle_serie"
    es_serie = True
    titulo_modulo = "Series"
    url_lista = "series"


# ------------------------------------------------------------------ Edición


class EditarObra(generic.UpdateView):
    template_name = "catalogo/formulario_obra.html"
    context_object_name = "obra"
    titulo_modulo = ""
    url_lista = ""

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto.update(titulo_modulo=self.titulo_modulo, url_lista=self.url_lista)
        return contexto

    def form_valid(self, form):
        messages.success(self.request, "Ficha actualizada.")
        return super().form_valid(form)


class EditarPelicula(EditarObra):
    model = Pelicula
    form_class = PeliculaForm
    titulo_modulo = "Películas"
    url_lista = "peliculas"


class EditarDocumental(EditarObra):
    model = Documental
    form_class = DocumentalForm
    titulo_modulo = "Documentales"
    url_lista = "documentales"


class EditarSerie(EditarObra):
    model = Serie
    form_class = SerieForm
    titulo_modulo = "Series"
    url_lista = "series"


# ------------------------------------------------------------------- Borrado


class EliminarObra(generic.DeleteView):
    template_name = "confirmar_eliminacion.html"
    context_object_name = "objeto"
    tipo_eliminacion = "la ficha"
    url_lista = ""

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["tipo_eliminacion"] = self.tipo_eliminacion
        return contexto

    def get_success_url(self):
        return reverse(self.url_lista)

    def form_valid(self, form):
        messages.success(self.request, "Ficha eliminada.")
        return super().form_valid(form)


class EliminarPelicula(EliminarObra):
    model = Pelicula
    url_lista = "peliculas"


class EliminarDocumental(EliminarObra):
    model = Documental
    url_lista = "documentales"


class EliminarSerie(EliminarObra):
    model = Serie
    url_lista = "series"


# ------------------------------------------------- Sincronización con TMDB

MAPA_SINCRONIZACION = {
    "pelicula": (Pelicula, "detalle_pelicula"),
    "serie": (Serie, "detalle_serie"),
    "documental": (Documental, "detalle_pelicula"),
}


def sincronizar_tmdb(request, tipo, pk):
    """Vuelve a traer de TMDB los datos de una ficha ya guardada."""
    modelo, funcion = MAPA_SINCRONIZACION[tipo]
    obra = get_object_or_404(modelo, pk=pk)
    if request.method == "POST":
        if not obra.tmdb_id:
            messages.error(
                request,
                "Esta ficha no está vinculada a TMDB (no tiene ID).",
            )
        else:
            try:
                datos = getattr(tmdb, funcion)(obra.tmdb_id)
            except ErrorTmdb as exc:
                messages.error(request, f"No se pudo sincronizar: {exc}")
            else:
                sincronizar_campos_tmdb(obra, datos)
                aplicar_extras_tmdb(obra, datos, sobrescribir_caratula=True)
                obra.save()
                vincular_personas_tmdb(obra, datos, reemplazar=True)
                messages.success(request, "Datos actualizados desde TMDB.")
    return redirect(obra)


# ----------------------------------------------- Asistente de alta desde TMDB


class BuscarTmdb(generic.TemplateView):
    """Paso 1 del asistente: buscar el título en TMDB y elegir un resultado."""

    template_name = "catalogo/buscar_tmdb.html"
    tmdb_buscar = ""
    titulo_modulo = ""
    url_nueva = ""
    url_lista = ""

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        texto = (self.request.GET.get("q") or "").strip()
        anyo = (self.request.GET.get("anyo") or "").strip()
        resultados, error = None, None
        if texto:
            if not tmdb.configurado():
                error = (
                    "Falta la clave de API de TMDB (TMDB_API_KEY en .env). "
                    "Mira las instrucciones del README."
                )
            else:
                try:
                    resultados = getattr(tmdb, self.tmdb_buscar)(
                        texto, int(anyo) if anyo.isdigit() else None
                    )
                except ErrorTmdb as exc:
                    error = str(exc)
        contexto.update(
            titulo_modulo=self.titulo_modulo,
            url_nueva=self.url_nueva,
            url_lista=self.url_lista,
            texto=texto,
            anyo=anyo,
            resultados=resultados,
            error=error,
            tmdb_configurado=tmdb.configurado(),
        )
        return contexto


class BuscarPeliculasTmdb(BuscarTmdb):
    tmdb_buscar = "buscar_peliculas"
    titulo_modulo = "Películas"
    url_nueva = "pelicula-nueva"
    url_lista = "peliculas"


class BuscarSeriesTmdb(BuscarTmdb):
    tmdb_buscar = "buscar_series"
    titulo_modulo = "Series"
    url_nueva = "serie-nueva"
    url_lista = "series"


class BuscarDocumentalesTmdb(BuscarTmdb):
    tmdb_buscar = "buscar_peliculas"
    titulo_modulo = "Documentales"
    url_nueva = "documental-nueva"
    url_lista = "documentales"


# ------------------------------------------------------------------ Portada


class Portada(generic.TemplateView):
    template_name = "catalogo/portada.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["recuentos"] = {
            "peliculas": Pelicula.objects.count(),
            "series": Serie.objects.count(),
            "documentales": Documental.objects.count(),
            "discos": Disco.objects.count(),
        }
        ultimas = []
        for modelo in (Pelicula, Serie, Documental):
            ultimas.extend(modelo.objects.select_related("disco")[:6])
        ultimas.sort(key=lambda obra: obra.creado, reverse=True)
        contexto["ultimas"] = ultimas[:8]
        return contexto


# ------------------------------------------------------------- Búsqueda global


def buscar(request):
    """Búsqueda en todo el catálogo desde la barra de navegación."""
    texto = (request.GET.get("q") or "").strip()
    contexto = {"texto": texto}
    if texto:
        filtro = Q(titulo__icontains=texto) | Q(titulo_original__icontains=texto)
        contexto.update(
            peliculas=Pelicula.objects.filter(filtro)[:12],
            series=Serie.objects.filter(filtro)[:12],
            documentales=Documental.objects.filter(filtro)[:12],
            discos=Disco.objects.filter(nombre__icontains=texto)[:12],
        )
    return render(request, "catalogo/resultados_globales.html", contexto)


# -------------------------------------------------------------------- Personas


class DetallePersona(generic.DetailView):
    model = Persona
    context_object_name = "persona"
    template_name = "catalogo/persona.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        persona = self.object
        contexto.update(
            peliculas=Pelicula.objects.filter(
                participaciones__persona=persona
            ).distinct(),
            series=Serie.objects.filter(participaciones__persona=persona).distinct(),
            documentales=Documental.objects.filter(
                participaciones__persona=persona
            ).distinct(),
        )
        return contexto
