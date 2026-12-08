"""Modelos del catálogo: películas, series, documentales, géneros y personas.

Las tres clases de contenido comparten los campos comunes mediante la clase
abstracta ``ObraMedia``. Cada ficha está vinculada (opcionalmente) al disco
donde está guardado el archivo.
"""

from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.urls import reverse

from discos.models import Disco


class Genero(models.Model):
    nombre = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "género"
        verbose_name_plural = "géneros"

    def __str__(self):
        return self.nombre


class Persona(models.Model):
    """Director, guionista o intérprete. Se reutiliza entre fichas."""

    nombre = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "persona"
        verbose_name_plural = "personas"

    def __str__(self):
        return self.nombre

    def get_absolute_url(self):
        return reverse("persona", kwargs={"pk": self.pk})


class Participacion(models.Model):
    """Relación entre una persona y una obra (dirección, guion o reparto).

    La obra puede ser una película, una serie o un documental, por lo que se
    usa una clave genérica en lugar de una FK directa.
    """

    class Papel(models.TextChoices):
        DIRECCION = "DIRECCION", "Dirección"
        GUION = "GUION", "Guion"
        INTERPRETACION = "INTERPRETACION", "Interpretación"

    persona = models.ForeignKey(
        Persona, on_delete=models.CASCADE, related_name="participaciones"
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    contenido = GenericForeignKey("content_type", "object_id")
    papel = models.CharField(max_length=20, choices=Papel.choices)
    personaje = models.CharField(max_length=120, blank=True)
    orden = models.PositiveSmallIntegerField(
        default=0, help_text="Posición en el reparto"
    )

    class Meta:
        ordering = ["orden", "persona__nombre"]
        verbose_name = "participación"
        verbose_name_plural = "participaciones"
        constraints = [
            models.UniqueConstraint(
                fields=["persona", "content_type", "object_id", "papel"],
                name="persona_unica_por_papel_y_obra",
            ),
        ]

    def __str__(self):
        return f"{self.persona} · {self.get_papel_display()}"


class Formato(models.TextChoices):
    """Calidad del archivo guardado."""

    SD = "SD", "SD"
    HD = "720p", "720p"
    FHD = "1080p", "1080p"
    UHD = "2160p", "4K (2160p)"


class ObraMedia(models.Model):
    """Campos comunes a películas, series y documentales."""

    titulo = models.CharField("título", max_length=200)
    titulo_original = models.CharField("título original", max_length=200, blank=True)
    anyo = models.PositiveSmallIntegerField("año", null=True, blank=True)
    sinopsis = models.TextField("sinopsis", blank=True)
    pais = models.CharField("país", max_length=120, blank=True)
    puntuacion = models.DecimalField(
        "puntuación", max_digits=3, decimal_places=1, null=True, blank=True
    )
    caratula = models.ImageField(
        "carátula", upload_to="caratulas", blank=True, null=True
    )
    generos = models.ManyToManyField(Genero, blank=True, related_name="%(class)s")
    participaciones = GenericRelation(Participacion)
    creado = models.DateTimeField("añadido", auto_now_add=True)
    modificado = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-creado"]

    def __str__(self):
        return self.titulo

    @property
    def direccion(self):
        """Personas de la dirección, ordenadas por nombre."""
        ids = self.participaciones.filter(
            papel=Participacion.Papel.DIRECCION
        ).values_list("persona", flat=True)
        return Persona.objects.filter(id__in=ids)

    @property
    def reparto(self):
        """Participaciones de reparto en el orden original (reparto principal)."""
        return self.participaciones.filter(
            papel=Participacion.Papel.INTERPRETACION
        ).select_related("persona")


class Pelicula(ObraMedia):
    tmdb_id = models.PositiveIntegerField("ID en TMDB", null=True, blank=True)
    duracion = models.PositiveSmallIntegerField(
        "duración (min)", null=True, blank=True
    )
    formato = models.CharField(
        max_length=10, choices=Formato.choices, default=Formato.FHD
    )
    visto = models.BooleanField(default=False)
    disco = models.ForeignKey(
        Disco,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="peliculas",
        verbose_name="disco",
    )
    ruta_archivo = models.CharField(
        "ruta del archivo",
        max_length=500,
        blank=True,
        help_text="Carpeta y nombre dentro del disco (p. ej. Pelis/Matrix.mkv)",
    )
    tamano_gb = models.DecimalField(
        "tamaño (GB)", max_digits=6, decimal_places=2, null=True, blank=True
    )

    class Meta(ObraMedia.Meta):
        verbose_name = "película"
        verbose_name_plural = "películas"

    def get_absolute_url(self):
        return reverse("pelicula-detalle", kwargs={"pk": self.pk})


class Documental(ObraMedia):
    tmdb_id = models.PositiveIntegerField("ID en TMDB", null=True, blank=True)
    duracion = models.PositiveSmallIntegerField(
        "duración (min)", null=True, blank=True
    )
    formato = models.CharField(
        max_length=10, choices=Formato.choices, default=Formato.FHD
    )
    visto = models.BooleanField(default=False)
    disco = models.ForeignKey(
        Disco,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documentales",
        verbose_name="disco",
    )
    ruta_archivo = models.CharField(
        "ruta del archivo",
        max_length=500,
        blank=True,
        help_text="Carpeta y nombre dentro del disco (p. ej. Docs/Cosmos.mp4)",
    )
    tamano_gb = models.DecimalField(
        "tamaño (GB)", max_digits=6, decimal_places=2, null=True, blank=True
    )

    class Meta(ObraMedia.Meta):
        verbose_name = "documental"
        verbose_name_plural = "documentales"

    def get_absolute_url(self):
        return reverse("documental-detalle", kwargs={"pk": self.pk})


class Serie(ObraMedia):
    class Estado(models.TextChoices):
        EMISION = "EMISION", "En emisión"
        FINALIZADA = "FINALIZADA", "Finalizada"
        DESCONOCIDO = "DESCONOCIDO", "Desconocido"

    tmdb_id = models.PositiveIntegerField("ID en TMDB", null=True, blank=True)
    num_temporadas = models.PositiveSmallIntegerField(
        "temporadas de la serie", default=1
    )
    temporadas_propias = models.PositiveSmallIntegerField(
        "temporadas que tengo",
        null=True,
        blank=True,
        help_text="Cuántas tienes de momento; déjalo vacío si las tienes todas.",
    )
    estado = models.CharField(
        max_length=15,
        choices=Estado.choices,
        default=Estado.DESCONOCIDO,
    )
    duracion_episodio = models.PositiveSmallIntegerField(
        "duración por episodio (min)", null=True, blank=True
    )
    formato = models.CharField(
        max_length=10, choices=Formato.choices, default=Formato.FHD
    )
    visto = models.BooleanField("vista", default=False)
    disco = models.ForeignKey(
        Disco,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="series",
        verbose_name="disco",
    )
    ruta_archivo = models.CharField(
        "ruta del archivo",
        max_length=500,
        blank=True,
        help_text="Carpeta dentro del disco (p. ej. Series/Dexter/)",
    )
    tamano_gb = models.DecimalField(
        "tamaño (GB)", max_digits=6, decimal_places=2, null=True, blank=True
    )

    class Meta(ObraMedia.Meta):
        verbose_name = "serie"
        verbose_name_plural = "series"

    def get_absolute_url(self):
        return reverse("serie-detalle", kwargs={"pk": self.pk})

    @property
    def temporadas_faltan(self):
        """Temporadas que faltan para completar la serie (None si no se declaró)."""
        if self.temporadas_propias is None:
            return None
        return max(0, self.num_temporadas - self.temporadas_propias)

    @property
    def serie_completa(self):
        """Indica si se declararon las temporadas propias y cubren todas."""
        return (
            self.temporadas_propias is not None
            and self.temporadas_propias >= self.num_temporadas
        )
