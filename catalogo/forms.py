"""Formularios del catálogo."""

from django import forms

from .models import Documental, Pelicula, Serie

WIDGETS_COMUNES = {
    "tmdb_id": forms.HiddenInput(),
    "sinopsis": forms.Textarea(attrs={"rows": 4}),
    "ruta_archivo": forms.TextInput(attrs={"placeholder": "Carpeta/archivo.mkv"}),
}

# Campos que el usuario rellena aparte de los traídos de TMDB.
CAMPOS_ARCHIVO = ["formato", "disco", "ruta_archivo", "tamano_gb", "visto", "caratula", "tmdb_id"]


class PeliculaForm(forms.ModelForm):
    class Meta:
        model = Pelicula
        fields = [
            "titulo", "titulo_original", "anyo", "sinopsis", "puntuacion",
            "generos", "duracion",
        ] + CAMPOS_ARCHIVO
        widgets = WIDGETS_COMUNES


class DocumentalForm(forms.ModelForm):
    class Meta:
        model = Documental
        fields = [
            "titulo", "titulo_original", "anyo", "sinopsis", "puntuacion",
            "generos", "duracion",
        ] + CAMPOS_ARCHIVO
        widgets = WIDGETS_COMUNES


class SerieForm(forms.ModelForm):
    class Meta:
        model = Serie
        fields = [
            "titulo", "titulo_original", "anyo", "sinopsis", "puntuacion",
            "generos", "num_temporadas", "temporadas_propias", "estado",
            "duracion_episodio",
        ] + CAMPOS_ARCHIVO
        widgets = WIDGETS_COMUNES
