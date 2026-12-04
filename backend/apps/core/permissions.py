"""Role-based DRF permissions for the three fixed roles.

The roles are fixed (``admin`` / ``editor`` / ``visor``) and live on the user
model. Business views inherit from :class:`~apps.core.views.TenantAPIView` and
combine it with one of these classes:

- :class:`IsAdmin` — only administrators.
- :class:`IsEditor` — administrators and editors (any method).
- :class:`IsViewer` — every authenticated member may read, but only
  administrators and editors may write; viewers are read-only (CA-03).
- :class:`CanReveal` — only administrators and editors may reveal clear-text
  encrypted values (feature 03 CA-01).
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.core.models import User

WRITE_ROLES = frozenset({User.Role.ADMIN, User.Role.EDITOR})


def _role(user):
    return getattr(user, "role", None) if user and user.is_authenticated else None


class IsAdmin(BasePermission):
    """Allow access only to users with the ``admin`` role."""

    def has_permission(self, request, view):
        return _role(request.user) == User.Role.ADMIN


class IsEditor(BasePermission):
    """Allow access to administrators and editors."""

    def has_permission(self, request, view):
        return _role(request.user) in WRITE_ROLES


class IsViewer(BasePermission):
    """Allow any authenticated member to read; only admins/editors may write.

    A viewer (``visor``) is read-only: unsafe methods are denied, satisfying
    CA-03 for every business view guarded by this permission.
    """

    def has_permission(self, request, view):
        role = _role(request.user)
        if role is None:
            return False
        if request.method in SAFE_METHODS:
            return True
        return role in WRITE_ROLES


class CanReveal(BasePermission):
    """Allow the audited reveal only to administrators and editors."""

    def has_permission(self, request, view):
        return _role(request.user) in WRITE_ROLES
