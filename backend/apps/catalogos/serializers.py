"""Serializers for the shared catalog endpoints (read-only)."""

from rest_framework import serializers

from apps.catalogos.models import Banco, GeoEstado, GeoLocalidad, GeoMunicipio


class BancoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Banco
        fields = ["clave", "nombre", "activo"]


class GeoEstadoSerializer(serializers.ModelSerializer):
    class Meta:
        model = GeoEstado
        fields = ["cvegeo", "nombre"]


class GeoMunicipioSerializer(serializers.ModelSerializer):
    estado_nombre = serializers.CharField(source="estado.nombre", read_only=True)

    class Meta:
        model = GeoMunicipio
        fields = ["cvegeo", "nombre", "estado", "estado_nombre"]


class GeoLocalidadSerializer(serializers.ModelSerializer):
    municipio_nombre = serializers.CharField(source="municipio.nombre", read_only=True)

    class Meta:
        model = GeoLocalidad
        fields = ["cvegeo", "nombre", "municipio", "municipio_nombre"]
