"""Reusable serializers for the generic contact modules (feature 03 TASK-04).

The owner is addressed by its natural content-type (``app_label.model``) plus a
string ``object_id``. Writes always take ``organization`` from the request user
(never from the client) and reject owners that belong to another organization,
so the polymorphic link cannot be used to leak cross-tenant rows.
"""

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.genericos.models import Correo, RedSocial, Telefono


def resolve_content_type(value):
    """Resolve an ``app_label.model`` string or numeric id to a ContentType."""
    if isinstance(value, ContentType):
        return value
    if isinstance(value, int) or (isinstance(value, str) and value.isdigit()):
        try:
            return ContentType.objects.get(pk=int(value))
        except ContentType.DoesNotExist:
            return None
    try:
        app_label, model = str(value).split(".", maxsplit=1)
    except AttributeError, ValueError:
        return None
    try:
        return ContentType.objects.get_by_natural_key(app_label.lower(), model.lower())
    except ContentType.DoesNotExist:
        return None


class ContentTypeField(serializers.Field):
    """Expose a ContentType as ``app_label.model`` and accept the same format."""

    def to_representation(self, value):
        return f"{value.app_label}.{value.model}"

    def to_internal_value(self, data):
        resolved = resolve_content_type(data)
        if resolved is None:
            self.fail("unknown")
        return resolved


class ContactoSerializer(serializers.ModelSerializer):
    """Base serializer: resolves/validates the polymorphic owner generically.

    The single-``principal`` rule is a *partial* unique constraint, so DRF's
    automatic ``UniqueTogetherValidator`` (which ignores the condition) is
    disabled in each ``Meta``; this serializer enforces the rule and the
    database constraint is the last line of defense.
    """

    content_type = ContentTypeField()
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    def _content_type(self, attrs):
        return attrs.get("content_type", getattr(self.instance, "content_type", None))

    def _object_id(self, attrs):
        object_id = attrs.get("object_id")
        if object_id is None and self.instance is not None:
            object_id = self.instance.object_id
        return object_id

    def _validate_owner(self, content_type, object_id) -> None:
        organization_id = getattr(self.context["request"].user, "organization_id", None)
        model = content_type.model_class() if content_type is not None else None
        if model is None:
            raise serializers.ValidationError({"content_type": "Tipo de dueño desconocido."})
        try:
            owner = model._default_manager.get(pk=object_id)
        except model.DoesNotExist, DjangoValidationError, ValueError, TypeError:
            raise serializers.ValidationError(
                {"object_id": "El dueño indicado no existe."}
            ) from None

        owner_org = getattr(owner, "organization_id", None)
        if owner_org is not None and str(owner_org) != str(organization_id):
            raise serializers.ValidationError(
                {"object_id": "El dueño pertenece a otra organización."}
            )

    def _validate_single_principal(self, content_type, object_id) -> None:
        if (
            not self.Meta.model.objects.filter(
                content_type=content_type, object_id=object_id, principal=True
            )
            .exclude(pk=getattr(self.instance, "pk", None))
            .exists()
        ):
            return
        raise serializers.ValidationError(
            {"principal": "Ya existe un contacto principal para este dueño."}
        )

    def validate(self, attrs):
        content_type = self._content_type(attrs)
        object_id = self._object_id(attrs)
        if content_type is None:
            raise serializers.ValidationError({"content_type": "Este campo es obligatorio."})
        if object_id in (None, ""):
            raise serializers.ValidationError({"object_id": "Este campo es obligatorio."})

        self._validate_owner(content_type, object_id)

        principal = attrs.get("principal", getattr(self.instance, "principal", False))
        if principal:
            self._validate_single_principal(content_type, str(object_id))

        return attrs

    def create(self, validated_data):
        validated_data["organization_id"] = self.context["request"].user.organization_id
        return super().create(validated_data)


class TelefonoSerializer(ContactoSerializer):
    class Meta:
        model = Telefono
        validators = []
        fields = [
            "id",
            "content_type",
            "object_id",
            "codigo_pais",
            "numero",
            "tipo",
            "proveedor",
            "whatsapp",
            "activo",
            "principal",
            "created_at",
            "updated_at",
        ]


class CorreoSerializer(ContactoSerializer):
    class Meta:
        model = Correo
        validators = []
        fields = [
            "id",
            "content_type",
            "object_id",
            "usuario",
            "dominio",
            "dominio_otro",
            "activo",
            "principal",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        dominio = attrs.get("dominio", getattr(self.instance, "dominio", None))
        dominio_otro = attrs.get("dominio_otro", getattr(self.instance, "dominio_otro", None))
        if dominio == Correo.Dominio.OTRO and not dominio_otro:
            raise serializers.ValidationError(
                {"dominio_otro": "Indica el dominio cuando eliges 'otro'."}
            )
        return attrs


class RedSocialSerializer(ContactoSerializer):
    class Meta:
        model = RedSocial
        validators = []
        fields = [
            "id",
            "content_type",
            "object_id",
            "tipo",
            "url_o_usuario",
            "activo",
            "principal",
            "created_at",
            "updated_at",
        ]
