"""Shared catalog tables, read-only for the runtime role (03 TASK-03).

The tables are created by the DDL role ``sigot_migrate``, which means the
default privileges from ``core.0002`` grant full CRUD to ``sigot_app``. This
migration then revokes writes and leaves only ``SELECT``: the catalogs are
shared reference data that no request should ever mutate (plan §Catálogos).
"""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    # Depend on the base-privileges migration so the catalog tables exist *after*
    # its ``GRANT ... ON ALL TABLES``; otherwise that blanket grant could run
    # later and re-grant writes to ``sigot_app`` after our REVOKE.
    dependencies = [
        ("core", "0002_default_privileges"),
    ]

    operations = [
        migrations.CreateModel(
            name="Banco",
            fields=[
                (
                    "clave",
                    models.CharField(
                        max_length=3,
                        primary_key=True,
                        serialize=False,
                        verbose_name="clave SPEI",
                    ),
                ),
                ("nombre", models.CharField(max_length=150)),
                ("activo", models.BooleanField(default=True)),
            ],
            options={
                "verbose_name": "banco",
                "verbose_name_plural": "bancos",
                "ordering": ["clave"],
            },
        ),
        migrations.CreateModel(
            name="GeoEstado",
            fields=[
                (
                    "cvegeo",
                    models.CharField(
                        max_length=2,
                        primary_key=True,
                        serialize=False,
                        verbose_name="CVEGEO",
                    ),
                ),
                ("nombre", models.CharField(max_length=100)),
            ],
            options={
                "verbose_name": "estado",
                "verbose_name_plural": "estados",
                "ordering": ["cvegeo"],
            },
        ),
        migrations.CreateModel(
            name="GeoMunicipio",
            fields=[
                (
                    "cvegeo",
                    models.CharField(
                        max_length=5,
                        primary_key=True,
                        serialize=False,
                        verbose_name="CVEGEO",
                    ),
                ),
                ("nombre", models.CharField(max_length=150)),
                (
                    "estado",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="municipios",
                        to="catalogos.geoestado",
                    ),
                ),
            ],
            options={
                "verbose_name": "municipio",
                "verbose_name_plural": "municipios",
                "ordering": ["cvegeo"],
            },
        ),
        migrations.CreateModel(
            name="GeoLocalidad",
            fields=[
                (
                    "cvegeo",
                    models.CharField(
                        max_length=9,
                        primary_key=True,
                        serialize=False,
                        verbose_name="CVEGEO",
                    ),
                ),
                ("nombre", models.CharField(max_length=200)),
                (
                    "municipio",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="localidades",
                        to="catalogos.geomunicipio",
                    ),
                ),
            ],
            options={
                "verbose_name": "localidad",
                "verbose_name_plural": "localidades",
                "ordering": ["cvegeo"],
            },
        ),
        migrations.RunSQL(
            sql="""
            REVOKE INSERT, UPDATE, DELETE
                ON catalogos_banco, catalogos_geoestado,
                   catalogos_geomunicipio, catalogos_geolocalidad
                FROM sigot_app;
            GRANT SELECT
                ON catalogos_banco, catalogos_geoestado,
                   catalogos_geomunicipio, catalogos_geolocalidad
                TO sigot_app;
            """,
            reverse_sql="""
            GRANT SELECT, INSERT, UPDATE, DELETE
                ON catalogos_banco, catalogos_geoestado,
                   catalogos_geomunicipio, catalogos_geolocalidad
                TO sigot_app;
            """,
        ),
    ]
