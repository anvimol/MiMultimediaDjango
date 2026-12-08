"""Aplicación de los datos obtenidos de TMDB a los modelos del catálogo.

Aquí vive la lógica que rellena los formularios y las fichas con lo que
devuelve :mod:`catalogo.tmdb`, de forma que las vistas queden sencillas.
"""

from django.contrib.contenttypes.models import ContentType

from . import tmdb
from .models import Genero, Participacion, Persona, Serie
from .tmdb import ErrorTmdb


def inicial_desde_tmdb(datos, es_serie=False):
    """Convierte el detalle de TMDB en valores iniciales para el formulario.

    Los géneros se crean según se necesitan (son vocabulario compartido).
    """
    inicial = {
        "titulo": datos.get("titulo", ""),
        "titulo_original": datos.get("titulo_original", ""),
        "anyo": datos.get("anyo"),
        "sinopsis": datos.get("sinopsis", ""),
        "puntuacion": datos.get("puntuacion"),
        "tmdb_id": datos.get("tmdb_id"),
        "generos": [
            Genero.objects.get_or_create(nombre=nombre)[0].pk
            for nombre in datos.get("generos", [])
        ],
    }
    if es_serie:
        inicial["num_temporadas"] = datos.get("num_temporadas") or 1
        inicial["estado"] = datos.get("estado") or Serie.Estado.DESCONOCIDO
        inicial["duracion_episodio"] = datos.get("duracion_episodio")
    else:
        inicial["duracion"] = datos.get("duracion")
    return inicial


def aplicar_extras_tmdb(obra, datos, sobrescribir_caratula=False):
    """Aplica a la obra los datos de TMDB que NO edita el formulario:
    país, ID de TMDB y carátula descargada.

    El resto de campos (título, sinopsis, duración, géneros…) llegan ya
    rellenos en el formulario y se guardan tal cual el usuario los vea.
    """
    obra.tmdb_id = datos.get("tmdb_id") or obra.tmdb_id
    obra.pais = datos.get("pais") or ""
    if datos.get("caratula_url") and (sobrescribir_caratula or not obra.caratula):
        contenido = None
        try:
            contenido = tmdb.descargar_caratula(datos["caratula_url"])
        except ErrorTmdb:
            # La carátula es un extra: si falla la descarga, la ficha se
            # guarda igualmente sin ella.
            contenido = None
        if contenido:
            obra.caratula.save(contenido.name, contenido, save=False)


def sincronizar_campos_tmdb(obra, datos):
    """Sobrescribe los campos básicos de la ficha con los datos actuales
    de TMDB. Solo se usa en la acción explícita «Sincronizar con TMDB».
    """
    obra.titulo = datos.get("titulo") or obra.titulo
    obra.titulo_original = datos.get("titulo_original") or obra.titulo_original
    obra.anyo = datos.get("anyo") or obra.anyo
    obra.sinopsis = datos.get("sinopsis") or obra.sinopsis
    obra.pais = datos.get("pais") or obra.pais
    obra.puntuacion = datos.get("puntuacion") or obra.puntuacion
    obra.tmdb_id = datos.get("tmdb_id") or obra.tmdb_id
    if datos.get("duracion") and hasattr(obra, "duracion"):
        obra.duracion = datos["duracion"]
    if hasattr(obra, "num_temporadas"):
        obra.num_temporadas = datos.get("num_temporadas") or obra.num_temporadas
        obra.estado = datos.get("estado") or obra.estado
        obra.duracion_episodio = (
            datos.get("duracion_episodio") or obra.duracion_episodio
        )
    # Géneros
    generos = [
        Genero.objects.get_or_create(nombre=nombre)[0]
        for nombre in datos.get("generos", [])
    ]
    obra.generos.set(generos)


def vincular_personas_tmdb(obra, datos, reemplazar=False):
    """Crea (o sustituye) las participaciones de dirección, guion y reparto.

    En el alta normal solo añade las que falten; con ``reemplazar=True``
    (sincronización) borra las participaciones anteriores de la ficha.
    """
    tipo = ContentType.objects.get_for_model(obra)
    if reemplazar:
        Participacion.objects.filter(
            content_type=tipo, object_id=obra.pk
        ).delete()

    def _asegurar(persona_nombre, papel, **extra):
        persona, _ = Persona.objects.get_or_create(nombre=persona_nombre)
        Participacion.objects.get_or_create(
            persona=persona,
            content_type=tipo,
            object_id=obra.pk,
            papel=papel,
            defaults=extra,
        )

    for nombre in datos.get("direccion", []):
        _asegurar(nombre, Participacion.Papel.DIRECCION)
    for nombre in datos.get("guion", []):
        _asegurar(nombre, Participacion.Papel.GUION)
    for posicion, miembro in enumerate(datos.get("reparto", [])):
        _asegurar(
            miembro["persona"],
            Participacion.Papel.INTERPRETACION,
            orden=posicion,
            personaje=miembro.get("personaje", ""),
        )
