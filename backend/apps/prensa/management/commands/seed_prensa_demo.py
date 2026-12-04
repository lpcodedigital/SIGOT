"""Seed synthetic media outlets for development and staging (CA-08).

The command creates ~126 fictitious outlets for one organization, with a mix of
media types, categories, statuses, postures and Yucatán municipalities. It is
idempotent by outlet name: re-running it only creates the missing rows.

The seed is intended **only** for DEV/staging (mission, principle 4). It may load
the shared catalogs, whose tables reject writes from the runtime role, so run it
with the migration role::

    DATABASE_URL="$DATABASE_URL_MIGRATE" python manage.py seed_prensa_demo \
        --org demo
"""

from datetime import date
from decimal import Decimal

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.catalogos.models import GeoMunicipio
from apps.core.managers import clear_current_org, set_current_org, set_org_context
from apps.core.models import Organization, User
from apps.prensa.models import FolioSeq, Medio, Rubro, TipoMedio

TOTAL = 126

PREFIJOS = (
    "Diario",
    "Gaceta",
    "Vocero",
    "Noticias",
    "Prensa",
    "Radio",
    "Canal",
    "Portal",
    "Revista",
    "Boletín",
    "El Faro",
    "La Voz",
    "El Sol",
    "La Brújula",
    "El Informador",
    "El Cronista",
    "La Ventana",
    "El Mirador",
    "La Pluma",
    "El Radar",
    "El Eco",
)
SUFIJOS = ("del Mayab", "de Yucatán", "Peninsular", "del Sureste", "Maya", "del Caribe")

RUBROS = (
    ("Noticias generales", "Cobertura de actualidad local y regional."),
    ("Deportes", "Futbol, béisbol y deportes comunitarios."),
    ("Cultura", "Cultura, arte y tradiciones yucatecas."),
    ("Espectáculos", "Entretenimiento, música y vida social."),
    ("Economía", "Negocios, finanzas y desarrollo regional."),
    ("Política", "Política local, estatal y municipal."),
    ("Tecnología", "Innovación, ciencia y tecnología."),
    ("Salud", "Salud, bienestar y servicios comunitarios."),
)


def _set_config(key: str, value: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config(%s, %s, true)", [key, value])


def _nombres() -> list[str]:
    """Return the 126 deterministic, fictitious outlet names."""
    return [f"{prefijo} {sufijo}" for sufijo in SUFIJOS for prefijo in PREFIJOS]


class Command(BaseCommand):
    help = (
        "Crea ~126 medios sintéticos para DEV/staging (CA-08). "
        'Ejecutar con el rol de migración: DATABASE_URL="$DATABASE_URL_MIGRATE" '
        "python manage.py seed_prensa_demo --org <slug>."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--org",
            required=True,
            help="Slug de la organización destino.",
        )
        parser.add_argument(
            "--responsable",
            help=(
                "Email del usuario responsable. Si se omite se usa un usuario "
                "activo de la organización o se crea uno demo."
            ),
        )

    def handle(self, *args, **options):
        slug = options["org"]
        nombres = _nombres()
        if len(nombres) != TOTAL:
            raise CommandError(
                f"El catálogo de nombres sintéticos debe tener {TOTAL} elementos; "
                f"tiene {len(nombres)}."
            )

        clear_current_org()
        try:
            with transaction.atomic():
                org = self._organization(slug)
                set_org_context(org.id)
                set_current_org(org.id)

                municipios = self._municipios()
                tipos = self._tipos(org)
                rubros = self._rubros(org)
                responsable = self._responsable(org, options.get("responsable"))
                creados, existentes = self._medios(
                    org, nombres, tipos, rubros, responsable, municipios
                )
                total = Medio.objects.filter(organization=org).count()
        finally:
            clear_current_org()

        self.stdout.write(
            self.style.SUCCESS(
                f"Directorio sintético: {creados} medios creados, "
                f"{existentes} ya existían, {total} en total para '{slug}'."
            )
        )

    def _organization(self, slug: str) -> Organization:
        _set_config("app.invitation_org_slug", slug)
        try:
            org = Organization.objects.filter(slug=slug).first()
        finally:
            _set_config("app.invitation_org_slug", "")
        if org is None:
            raise CommandError(f"No existe la organización '{slug}'.")
        return org

    def _municipios(self) -> list[GeoMunicipio]:
        municipios = list(GeoMunicipio.objects.order_by("cvegeo"))
        if municipios:
            return municipios

        call_command("seed_catalogos", verbosity=0)
        municipios = list(GeoMunicipio.objects.order_by("cvegeo"))
        if not municipios:
            raise CommandError(
                "No hay municipios en los catálogos. Ejecuta seed_catalogos primero."
            )
        return municipios

    def _tipos(self, org: Organization) -> list[TipoMedio]:
        TipoMedio.seed_defaults(org)
        return [
            TipoMedio.objects.get(organization=org, nombre=nombre) for nombre in TipoMedio.DEFAULTS
        ]

    def _rubros(self, org: Organization) -> list[Rubro]:
        rubros = []
        for nombre, descripcion in RUBROS:
            rubro, _ = Rubro.objects.get_or_create(
                organization=org,
                nombre=nombre,
                defaults={"descripcion": descripcion},
            )
            rubros.append(rubro)
        return rubros

    def _responsable(self, org: Organization, email: str | None) -> User:
        if email:
            normalized = User.objects.normalize_email(email)
            user = User.objects.filter(organization=org, email=normalized).first()
            if user is None:
                raise CommandError(
                    f"No existe el usuario '{normalized}' en la organización '{org.slug}'."
                )
            return user

        user = (
            User.objects.filter(organization=org, is_active=True, role=User.Role.ADMIN)
            .order_by("email")
            .first()
            or User.objects.filter(organization=org, is_active=True).order_by("email").first()
        )
        if user is not None:
            return user

        return User.objects.create_user(
            email=f"demo.prensa+{org.slug}@example.test",
            password=None,
            organization=org,
            role=User.Role.ADMIN,
        )

    def _medios(
        self,
        org: Organization,
        nombres: list[str],
        tipos: list[TipoMedio],
        rubros: list[Rubro],
        responsable: User,
        municipios: list[GeoMunicipio],
    ) -> tuple[int, int]:
        existentes = set(Medio.objects.filter(organization=org).values_list("nombre", flat=True))
        creados = 0
        for index, nombre in enumerate(nombres, start=1):
            if nombre in existentes:
                continue

            posicion = index - 1
            Medio.objects.create(
                organization=org,
                folio=FolioSeq.siguiente_folio(org),
                nombre=nombre,
                tipo_medio=tipos[posicion % len(tipos)],
                rubro=rubros[posicion % len(rubros)],
                responsable=responsable,
                municipio=municipios[posicion % len(municipios)],
                postura=Medio.Postura.values[posicion % len(Medio.Postura.values)],
                estatus=Medio.Estatus.values[posicion % len(Medio.Estatus.values)],
                monto_base=Decimal((posicion % 12 + 1) * 1000) if index % 4 else None,
                dia_pago=(posicion % 28) + 1,
                recurrencia=Medio.Recurrencia.values[posicion % len(Medio.Recurrencia.values)],
                mes_inicio=date(2025 + (index % 2), (index % 12) + 1, 1),
                archivado=index % 13 == 0,
            )
            creados += 1

        return creados, len(nombres) - creados
