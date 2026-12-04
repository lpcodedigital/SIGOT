"""Invitation table with row-level security for feature 02-core-auth.

The table is tenant-isolated like any business table. Two narrow, fail-closed
SELECT policies support operations that happen without a tenant context yet:

* ``invitation_token_lookup`` (on ``core_invitation``): exposes the row whose
  ``token_hash`` matches ``app.invitation_token_hash`` — set by the register
  endpoint while it resolves an invitation, then cleared.
* ``invitation_org_lookup`` (on ``core_organization``): exposes the row whose
  ``slug`` matches ``app.invitation_org_slug`` — set by the
  ``create_invitation`` command so it can resolve ``--org`` under RLS, then
  cleared.

With the corresponding setting missing or empty, ``NULLIF`` yields NULL and no
rows are visible, keeping both tables fail-closed.
"""

import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0004_user_auth_lookup_policy"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Invitation",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("email", models.EmailField(max_length=254)),
                (
                    "role",
                    models.CharField(
                        choices=[("admin", "Admin"), ("editor", "Editor"), ("visor", "Visor")],
                        max_length=10,
                    ),
                ),
                ("token_hash", models.CharField(max_length=64, unique=True)),
                ("expires_at", models.DateTimeField()),
                ("used_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="created_invitations",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "organization",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="invitations",
                        to="core.organization",
                    ),
                ),
            ],
            options={
                "verbose_name": "invitación",
                "verbose_name_plural": "invitaciones",
                "ordering": ["-created_at"],
            },
        ),
        migrations.RunSQL(
            sql="""
            ALTER TABLE core_invitation ENABLE ROW LEVEL SECURITY;
            ALTER TABLE core_invitation FORCE ROW LEVEL SECURITY;
            CREATE POLICY org_isolation ON core_invitation
                USING (
                    organization_id = NULLIF(
                        current_setting('app.current_org_id', true), ''
                    )::uuid
                )
                WITH CHECK (
                    organization_id = NULLIF(
                        current_setting('app.current_org_id', true), ''
                    )::uuid
                );

            CREATE POLICY invitation_token_lookup ON core_invitation
                FOR SELECT
                USING (
                    token_hash = NULLIF(
                        current_setting('app.invitation_token_hash', true), ''
                    )
                );

            CREATE POLICY invitation_org_lookup ON core_organization
                FOR SELECT
                USING (
                    slug = NULLIF(
                        current_setting('app.invitation_org_slug', true), ''
                    )
                );
            """,
            reverse_sql="""
            DROP POLICY IF EXISTS invitation_org_lookup ON core_organization;
            DROP POLICY IF EXISTS invitation_token_lookup ON core_invitation;
            DROP POLICY IF EXISTS org_isolation ON core_invitation;
            ALTER TABLE core_invitation DISABLE ROW LEVEL SECURITY;
            """,
        ),
    ]
