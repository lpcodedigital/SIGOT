"""Authentication endpoints: login, refresh, logout and profile.

The refresh token travels only in an HttpOnly/Secure/SameSite=Lax cookie scoped
to ``/api/v1/auth``; the access token is returned in the body and later sent by
the client as ``Authorization: Bearer``. Rotation is enabled, so every refresh
blacklists the previous token in the database (plain simplejwt table, no Redis).
"""

from django.core.exceptions import ObjectDoesNotExist
from django.db import IntegrityError, connection, transaction
from django.utils import timezone
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core import audit
from apps.core.invitations import hash_token
from apps.core.managers import clear_current_org, set_current_org, set_org_context
from apps.core.models import Invitation, User
from apps.core.views import TenantAPIView

REFRESH_COOKIE_NAME = "refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth"

AUDIT_ACCION_LOGIN_OK = "iniciar_sesion"
AUDIT_ACCION_LOGIN_FAIL = "iniciar_sesion_fallido"


def _set_config(key: str, value: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config(%s, %s, true)", [key, value])


def _lookup_user_for_login(email: str):
    """Resolve a user by email through the narrow auth-lookup RLS policy.

    The ``user_auth_lookup`` policy only exposes the row whose email matches
    ``app.auth_login_email``; without that setting (or once cleared) it yields
    zero rows, so the table stays fail-closed.
    """
    _set_config("app.auth_login_email", email)
    try:
        return User.objects.filter(email__iexact=email).first()
    finally:
        _set_config("app.auth_login_email", "")


def _lookup_invitation(token_hash: str):
    """Resolve an invitation by token hash through the narrow RLS policy.

    Mirrors the login lookup: the policy only exposes the row whose
    ``token_hash`` matches ``app.invitation_token_hash``; without that setting
    it yields zero rows, so the table stays fail-closed.
    """
    _set_config("app.invitation_token_hash", token_hash)
    try:
        return Invitation.objects.filter(token_hash=token_hash).first()
    finally:
        _set_config("app.invitation_token_hash", "")


def _audit_login(request, user, *, ok: bool) -> None:
    """Append a login attempt to the audit log of the user's organization.

    Only attempts whose email resolves to a user can be attributed to a tenant
    (the audit log is per-organization and RLS fails closed); unknown emails
    never reach this helper. The tenant context must already be set.
    """
    audit.log(
        AUDIT_ACCION_LOGIN_OK if ok else AUDIT_ACCION_LOGIN_FAIL,
        "usuario",
        organization=user.organization_id,
        user=user if ok else None,
        entity_id=str(user.pk),
        payload={
            "email": user.email,
            "user_agent": (request.META.get("HTTP_USER_AGENT") or "")[:512],
            "resultado": "exito" if ok else "fallo",
        },
        ip=request.META.get("REMOTE_ADDR") or None,
    )


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=str(token),
        max_age=int(api_settings.REFRESH_TOKEN_LIFETIME.total_seconds()),
        path=REFRESH_COOKIE_PATH,
        secure=True,
        httponly=True,
        samesite="Lax",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(REFRESH_COOKIE_NAME, path=REFRESH_COOKIE_PATH, samesite="Lax")


def _user_payload(user) -> dict:
    organization = user.organization
    return {
        "email": user.email,
        "role": user.role,
        "organization": {"slug": organization.slug, "nombre": organization.nombre},
    }


class LoginView(APIView):
    """Authenticate with email/password, return an access token and a refresh cookie."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        if not email or not password:
            return Response({"detail": "Email y contraseña son obligatorios."}, status=400)

        clear_current_org()
        user = _lookup_user_for_login(email)
        if user is None:
            # Unknown email: no tenant to attribute the audit entry to.
            return Response({"detail": "Credenciales inválidas."}, status=401)

        # The email resolves to a user, so the attempt can be audited (CA-05).
        set_org_context(user.organization_id)
        set_current_org(user.organization_id)

        if not user.is_active or not user.check_password(password):
            _audit_login(request, user, ok=False)
            return Response({"detail": "Credenciales inválidas."}, status=401)

        _audit_login(request, user, ok=True)

        refresh = RefreshToken.for_user(user)
        refresh["org_id"] = str(user.organization_id)

        response = Response(
            {"access": str(refresh.access_token), "user": _user_payload(user)},
            status=200,
        )
        _set_refresh_cookie(response, refresh)
        return response


class RefreshView(APIView):
    """Rotate the refresh cookie and return a new access token."""

    authentication_classes = []

    def post(self, request):
        raw = request.COOKIES.get(REFRESH_COOKIE_NAME)
        if not raw:
            return Response({"detail": "Falta el refresh token."}, status=401)

        try:
            token = RefreshToken(raw)
        except TokenError:
            return Response({"detail": "Refresh token inválido o revocado."}, status=401)

        # Restore the tenant context before simplejwt reloads the user under RLS.
        org_id = token.get("org_id")
        if org_id is not None:
            set_org_context(org_id)
            set_current_org(org_id)

        serializer = TokenRefreshSerializer(data={"refresh": raw})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError, ObjectDoesNotExist:
            return Response({"detail": "Refresh token inválido o revocado."}, status=401)

        data = serializer.validated_data
        response = Response({"access": data["access"]}, status=200)
        _set_refresh_cookie(response, data["refresh"])
        return response


class LogoutView(APIView):
    """Blacklist the presented refresh token and clear the cookie."""

    authentication_classes = []

    def post(self, request):
        raw = request.COOKIES.get(REFRESH_COOKIE_NAME)
        if raw:
            try:
                RefreshToken(raw).blacklist()
            except TokenError, AttributeError:
                pass

        response = Response({"detail": "Sesión cerrada."}, status=200)
        _clear_refresh_cookie(response)
        return response


class MeView(TenantAPIView):
    """Return the authenticated user's profile, role and organization."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_user_payload(request.user))


class RegisterView(APIView):
    """Consume a single-use invitation token and create the invited user."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("token")
        password = request.data.get("password")
        if not token or not password:
            return Response({"detail": "Token y contraseña son obligatorios."}, status=400)

        clear_current_org()
        invitation = _lookup_invitation(hash_token(token))
        if invitation is None:
            return Response({"detail": "Invitación inválida."}, status=400)

        set_org_context(invitation.organization_id)
        set_current_org(invitation.organization_id)
        try:
            with transaction.atomic():
                locked = (
                    Invitation.objects.select_for_update()
                    .select_related("organization")
                    .get(pk=invitation.pk)
                )
                if not locked.is_usable:
                    return Response({"detail": "Invitación usada o expirada."}, status=400)
                if User.objects.filter(email__iexact=locked.email).exists():
                    return Response({"detail": "El usuario ya está registrado."}, status=400)

                try:
                    with transaction.atomic():
                        user = User.objects.create_user(
                            email=locked.email,
                            password=password,
                            organization=locked.organization,
                            role=locked.role,
                        )
                except IntegrityError:
                    return Response({"detail": "El usuario ya está registrado."}, status=400)

                locked.used_at = timezone.now()
                locked.save(update_fields=["used_at"])
        finally:
            clear_current_org()

        return Response(_user_payload(user), status=201)
