"""Formularios del módulo de discos."""

from django import forms

from .models import Disco


class DiscoForm(forms.ModelForm):
    class Meta:
        model = Disco
        fields = ["nombre", "tipo", "capacidad_gb", "fecha_adquisicion", "ubicacion", "notas"]
        widgets = {
            "fecha_adquisicion": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "notas": forms.Textarea(attrs={"rows": 3}),
        }
