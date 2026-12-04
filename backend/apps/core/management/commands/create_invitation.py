"""Create a single-use invitation and print its token exactly once."""

from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from apps.core.invitations import INVITATION_TTL_HOURS, generate_token, hash_token
from apps.core.managers import clear_current_org, set_current_org, set_org_context
from apps.core.models import Invitation, Organization, User


def _set_config(key: str, value: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config(%s, %s, true)", [key, value])


class Command(BaseCommand):
    help = "Crea una invitación de un solo uso y muestra el token una vez."

    def add_arguments(self, parser):
        parser.add_argument("--org", required=True, help="Slug de la organización.")
        parser.add_argument("--email", required=True, help="Email del invitado.")
        parser.add_argument(
            "--role",
            required=True,
            choices=[choice.value for choice in User.Role],
            help="Rol del invitado (admin/editor/visor).",
        )
        parser.add_argument(
            "--ttl-hours",
            type=int,
            default=INVITATION_TTL_HOURS,
            help="Horas de validez del token (72 por defecto).",
        )

    def handle(self, *args, **options):
        slug = options["org"]
        email = options["email"]
        role = options["role"]
        ttl_hours = options["ttl_hours"]

        token = generate_token()
        token_hash = hash_token(token)

        # The command runs as the runtime role under FORCE RLS: resolve the
        # organization through the narrow, fail-closed slug-lookup policy.
        clear_current_org()
        try:
            with transaction.atomic():
                _set_config("app.invitation_org_slug", slug)
                try:
                    org = Organization.objects.filter(slug=slug).first()
                finally:
                    _set_config("app.invitation_org_slug", "")
                if org is None:
                    raise CommandError(f"No existe la organización '{slug}'.")

                set_org_context(org.id)
                set_current_org(org.id)

                invitation = Invitation.objects.create(
                    organization=org,
                    email=User.objects.normalize_email(email),
                    role=role,
                    token_hash=token_hash,
                    expires_at=timezone.now() + timedelta(hours=ttl_hours),
                )
        finally:
            clear_current_org()

        self.stdout.write(self.style.SUCCESS("Invitación creada."))
        self.stdout.write(f"Organización: {org.slug}")
        self.stdout.write(f"Email: {invitation.email}")
        self.stdout.write(f"Rol: {invitation.role}")
        self.stdout.write(f"Caduca: {invitation.expires_at.isoformat()}")
        self.stdout.write(f"Enlace: /register?token={token}")
        self.stdout.write(f"Token: {token}")
        self.stdout.write("Guarda el token ahora: no se puede recuperar.")
