"""Modelos del módulo de discos de almacenamiento."""

from django.db import models
from django.urls import reverse


class Disco(models.Model):
    """Disco físico o volumen donde están guardados los archivos."""

    class Tipo(models.TextChoices):
        HDD = "HDD", "Disco duro externo"
        SSD = "SSD", "SSD externo"
        USB = "USB", "Memoria USB"
        BD = "BD", "Blu-ray"
        DVD = "DVD", "DVD"
        NAS = "NAS", "NAS / servidor"
        NUBE = "NUBE", "Nube"
        OTRO = "OTRO", "Otro"

    nombre = models.CharField(max_length=100, unique=True)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.HDD)
    capacidad_gb = models.PositiveIntegerField(
        "capacidad (GB)", null=True, blank=True
    )
    fecha_adquisicion = models.DateField("fecha de adquisición", null=True, blank=True)
    ubicacion = models.CharField(
        "ubicación",
        max_length=100,
        blank=True,
        help_text="Dónde está guardado físicamente (estantería, cajón, casa…)",
    )
    notas = models.TextField(blank=True)
    creado = models.DateTimeField(auto_now_add=True)
    modificado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "disco"
        verbose_name_plural = "discos"

    def __str__(self):
        return self.nombre

    def get_absolute_url(self):
        return reverse("disco-detalle", kwargs={"pk": self.pk})
