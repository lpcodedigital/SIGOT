"""Serializers for the media directory API (feature 04 TASK-02).

The folio is never accepted from the client: it is assigned on create through
``FolioSeq`` (locked per organization). Bank accounts expose only the masked
CLABE/card by default; the clear-text values are write-only and can be recovered
exclusively through the audited reveal endpoint from feature 03.
"""

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from rest_framework import serializers

from apps.core.fields import mask_value
from apps.genericos.models import Correo as CorreoGenerico
from apps.genericos.models import RedSocial as RedSocialGenerico
from apps.genericos.models import Telefono as TelefonoGenerico
from apps.genericos.serializers import CorreoSerializer as CorreoGenericoSerializer
from apps.genericos.serializers import RedSocialSerializer as RedSocialGenericoSerializer
from apps.genericos.serializers import TelefonoSerializer as TelefonoGenericoSerializer
from apps.prensa.models import (
    Contacto,
    CuentaBancaria,
    FolioSeq,
    HistorialPostura,
    Medio,
    Rubro,
    TipoMedio,
)
from apps.prensa.validators import validar_clabe, validar_tarjeta


class TipoMedioSerializer(serializers.ModelSerializer):
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = TipoMedio
        fields = ["id", "nombre", "activo", "created_at", "updated_at"]


class RubroSerializer(serializers.ModelSerializer):
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Rubro
        fields = ["id", "nombre", "descripcion", "created_at", "updated_at"]


class MedioSerializer(serializers.ModelSerializer):
    folio = serializers.CharField(read_only=True)
    tipo_medio_nombre = serializers.CharField(source="tipo_medio.nombre", read_only=True)
    rubro_nombre = serializers.CharField(source="rubro.nombre", read_only=True, default=None)
    responsable_email = serializers.EmailField(source="responsable.email", read_only=True)
    municipio_nombre = serializers.CharField(source="municipio.nombre", read_only=True)
    localidad_nombre = serializers.CharField(
        source="localidad.nombre", read_only=True, default=None
    )
    postura_display = serializers.CharField(source="get_postura_display", read_only=True)
    estatus_display = serializers.CharField(source="get_estatus_display", read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Medio
        fields = [
            "id",
            "folio",
            "nombre",
            "tipo_medio",
            "tipo_medio_nombre",
            "rubro",
            "rubro_nombre",
            "responsable",
            "responsable_email",
            "municipio",
            "municipio_nombre",
            "localidad",
            "localidad_nombre",
            "postura",
            "postura_display",
            "estatus",
            "estatus_display",
            "monto_base",
            "dia_pago",
            "recurrencia",
            "mes_inicio",
            "archivado",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["archivado"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        municipio = attrs.get("municipio", getattr(self.instance, "municipio", None))
        localidad = attrs.get("localidad", getattr(self.instance, "localidad", None))
        if localidad is not None and municipio is not None:
            if localidad.municipio_id != municipio.cvegeo:
                raise serializers.ValidationError(
                    {"localidad": "La localidad no pertenece al municipio indicado."}
                )
        return attrs

    def create(self, validated_data):
        organization = self.context["request"].user.organization
        with transaction.atomic():
            validated_data["organization"] = organization
            validated_data["folio"] = FolioSeq.siguiente_folio(organization)
            return super().create(validated_data)


class HistorialPosturaSerializer(serializers.ModelSerializer):
    usuario_email = serializers.EmailField(source="usuario.email", read_only=True, default=None)
    created_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = HistorialPostura
        fields = ["id", "anterior", "nueva", "nota", "usuario", "usuario_email", "created_at"]


class CuentaBancariaSerializer(serializers.ModelSerializer):
    clabe = serializers.CharField(write_only=True, required=False)
    tarjeta = serializers.CharField(write_only=True, required=False, allow_blank=True)
    clabe_enmascarada = serializers.SerializerMethodField()
    tarjeta_enmascarada = serializers.SerializerMethodField()
    clabe_last4 = serializers.CharField(read_only=True)
    banco_nombre = serializers.CharField(source="banco.nombre", read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = CuentaBancaria
        fields = [
            "id",
            "banco",
            "banco_nombre",
            "titular",
            "rfc",
            "clabe",
            "clabe_enmascarada",
            "clabe_last4",
            "tarjeta",
            "tarjeta_enmascarada",
            "principal",
            "activa",
            "created_at",
            "updated_at",
        ]
        validators = []

    def get_clabe_enmascarada(self, obj):
        return mask_value(obj.clabe) if obj.clabe else None

    def get_tarjeta_enmascarada(self, obj):
        return mask_value(obj.tarjeta) if obj.tarjeta else None

    def validate_clabe(self, value):
        return validar_clabe(value)

    def validate_tarjeta(self, value):
        if not value:
            return value
        return validar_tarjeta(value)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if self.instance is None and not attrs.get("clabe"):
            raise serializers.ValidationError({"clabe": "Este campo es obligatorio."})

        principal = attrs.get("principal", getattr(self.instance, "principal", False))
        if principal:
            medio = self.context.get("medio") or getattr(self.instance, "medio", None)
            organization_id = self.context.get("organization_id")
            if organization_id is None and self.instance is not None:
                organization_id = self.instance.organization_id
            conflicts = CuentaBancaria.objects.filter(
                medio=medio, organization_id=organization_id, principal=True
            )
            if self.instance is not None:
                conflicts = conflicts.exclude(pk=self.instance.pk)
            if conflicts.exists():
                raise serializers.ValidationError(
                    {"principal": "Ya existe una cuenta principal para este medio."}
                )
        return attrs


class ContactoSerializer(serializers.ModelSerializer):
    """A media contact with its generic channels rendered read-only.

    Phones, emails and social profiles live in the generic app and are addressed
    by ``content_type`` (``prensa.contacto``) plus the contact id, so clients
    manage them through ``/api/v1/genericos/*``. This serializer only exposes
    them grouped for convenience. The single-``principal`` rule is a partial
    unique constraint, so DRF's automatic validator is disabled and enforced
    here with a friendly 400.
    """

    telefonos = serializers.SerializerMethodField()
    correos = serializers.SerializerMethodField()
    redes = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Contacto
        fields = [
            "id",
            "nombre",
            "principal",
            "telefonos",
            "correos",
            "redes",
            "created_at",
            "updated_at",
        ]
        validators = []

    def _canales(self, obj, model, serializer_class):
        queryset = model.objects.filter(
            content_type=ContentType.objects.get_for_model(Contacto),
            object_id=str(obj.id),
            organization_id=obj.organization_id,
        )
        return serializer_class(queryset, many=True).data

    def get_telefonos(self, obj):
        return self._canales(obj, TelefonoGenerico, TelefonoGenericoSerializer)

    def get_correos(self, obj):
        return self._canales(obj, CorreoGenerico, CorreoGenericoSerializer)

    def get_redes(self, obj):
        return self._canales(obj, RedSocialGenerico, RedSocialGenericoSerializer)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        principal = attrs.get("principal", getattr(self.instance, "principal", False))
        if principal:
            medio = self.context.get("medio") or getattr(self.instance, "medio", None)
            organization_id = self.context.get("organization_id")
            if organization_id is None and self.instance is not None:
                organization_id = self.instance.organization_id
            conflicts = Contacto.objects.filter(
                medio=medio, organization_id=organization_id, principal=True
            )
            if self.instance is not None:
                conflicts = conflicts.exclude(pk=self.instance.pk)
            if conflicts.exists():
                raise serializers.ValidationError(
                    {"principal": "Ya existe un contacto principal para este medio."}
                )
        return attrs
