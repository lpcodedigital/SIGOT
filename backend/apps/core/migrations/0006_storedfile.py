"""StoredFile metadata table with row-level security (feature 03 TASK-02).

Creates the table (which receives the default privileges granted in ``0002`` so
``sigot_app`` can CRUD it) and applies the standard ``org_isolation`` policy with
ENABLE + FORCE, matching every other tenant-scoped business table.
"""

import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0005_invitation"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="StoredFile",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("path", models.CharField(max_length=500)),
                ("nombre_original", models.CharField(max_length=255)),
                ("mime", models.CharField(max_length=100)),
                ("tamano", models.PositiveBigIntegerField()),
                ("sha256", models.CharField(max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "organization",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="stored_files",
                        to="core.organization",
                    ),
                ),
                (
                    "subido_por",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="uploaded_files",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "archivo",
                "verbose_name_plural": "archivos",
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(
                        fields=["organization", "-created_at"], name="core_storedfile_org_idx"
                    )
                ],
            },
        ),
        migrations.RunSQL(
            sql="""
            ALTER TABLE core_storedfile ENABLE ROW LEVEL SECURITY;
            ALTER TABLE core_storedfile FORCE ROW LEVEL SECURITY;
            CREATE POLICY org_isolation ON core_storedfile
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
            """,
            reverse_sql="""
            DROP POLICY IF EXISTS org_isolation ON core_storedfile;
            ALTER TABLE core_storedfile DISABLE ROW LEVEL SECURITY;
            """,
        ),
    ]
