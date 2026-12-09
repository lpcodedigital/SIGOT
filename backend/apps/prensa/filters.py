"""Filters for the media directory list endpoint (feature 04 TASK-02)."""

import django_filters

from apps.prensa.models import Medio


class MedioFilter(django_filters.FilterSet):
    """Human-friendly query params for the ``medios`` list (plan §API)."""

    folio = django_filters.CharFilter(lookup_expr="icontains")
    nombre = django_filters.CharFilter(lookup_expr="icontains")
    tipo = django_filters.UUIDFilter(field_name="tipo_medio")
    rubro = django_filters.UUIDFilter(field_name="rubro")
    estatus = django_filters.CharFilter(field_name="estatus")
    postura = django_filters.CharFilter(field_name="postura")
    responsable = django_filters.UUIDFilter(field_name="responsable")
    municipio = django_filters.CharFilter(field_name="municipio")
    archivado = django_filters.BooleanFilter(field_name="archivado")

    class Meta:
        model = Medio
        fields = [
            "folio",
            "nombre",
            "tipo",
            "rubro",
            "estatus",
            "postura",
            "responsable",
            "municipio",
            "archivado",
        ]
