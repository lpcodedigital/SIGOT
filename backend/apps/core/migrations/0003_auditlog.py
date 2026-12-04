"""Audit log table: append-only and row-isolated (plan §SQL).

``CreateModel`` triggers the default privileges granted in ``0002`` (so
``sigot_app`` receives SELECT/INSERT/UPDATE/DELETE on the new table). Right
after, the standard RLS policy is applied and UPDATE/DELETE are revoked from
the runtime role so the hash chain cannot be rewritten.
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0002_default_privileges"),
    ]

    operations = [
        migrations.CreateModel(
            name="AuditLog",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("accion", models.CharField(max_length=100)),
                ("entidad", models.CharField(max_length=100)),
                ("entity_id", models.CharField(blank=True, default="", max_length=100)),
                ("payload", models.JSONField(blank=True, default=dict)),
                ("ip", models.GenericIPAddressField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("prev_hash", models.CharField(max_length=64)),
                ("hash", models.CharField(max_length=64, unique=True)),
                (
                    "organization",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="audit_logs",
                        to="core.organization",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="audit_logs",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "core_audit_log",
                "verbose_name": "registro de auditoría",
                "verbose_name_plural": "registros de auditoría",
                "ordering": ["-id"],
                "indexes": [
                    models.Index(
                        fields=["organization", "-created_at"],
                        name="core_audit_log_org_created_idx",
                    )
                ],
            },
        ),
        migrations.RunSQL(
            sql="""
            ALTER TABLE core_audit_log ENABLE ROW LEVEL SECURITY;
            ALTER TABLE core_audit_log FORCE ROW LEVEL SECURITY;
            CREATE POLICY org_isolation ON core_audit_log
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

            REVOKE UPDATE, DELETE ON core_audit_log FROM sigot_app;
            """,
            reverse_sql="""
            GRANT UPDATE, DELETE ON core_audit_log TO sigot_app;
            DROP POLICY IF EXISTS org_isolation ON core_audit_log;
            ALTER TABLE core_audit_log DISABLE ROW LEVEL SECURITY;
            """,
        ),
    ]
