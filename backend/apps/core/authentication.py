"""JWT authentication that restores the tenant context before loading the user.

Access and refresh tokens carry an ``org_id`` claim taken from the signed token
(it cannot be forged). Row-level security on ``core_user`` fails closed without
a tenant context, so the context must be issued before ``get_user`` queries the
table.
"""

from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.core.managers import set_org_context


class TenantJWTAuthentication(JWTAuthentication):
    """Set ``app.current_org_id`` from the token before fetching the user."""

    def get_user(self, validated_token):
        org_id = validated_token.get("org_id")
        if org_id is not None:
            set_org_context(org_id)
        return super().get_user(validated_token)
