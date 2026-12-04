"""Base privileges for the runtime role ``sigot_app``.

Runs as the DDL role ``sigot_migrate``. The ``ALTER DEFAULT PRIVILEGES``
clauses cover every table/sequence created by future migrations; the explicit
grants cover the objects that already exist from ``0001_initial`` (they were
created before the defaults existed). Plan §SQL.
"""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
            ALTER DEFAULT PRIVILEGES FOR ROLE sigot_migrate
                GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO sigot_app;
            ALTER DEFAULT PRIVILEGES FOR ROLE sigot_migrate
                GRANT USAGE, SELECT ON SEQUENCES TO sigot_app;

            GRANT SELECT, INSERT, UPDATE, DELETE
                ON ALL TABLES IN SCHEMA public TO sigot_app;
            GRANT USAGE, SELECT
                ON ALL SEQUENCES IN SCHEMA public TO sigot_app;
            """,
            reverse_sql="""
            REVOKE SELECT, INSERT, UPDATE, DELETE
                ON ALL TABLES IN SCHEMA public FROM sigot_app;
            REVOKE USAGE, SELECT
                ON ALL SEQUENCES IN SCHEMA public FROM sigot_app;

            ALTER DEFAULT PRIVILEGES FOR ROLE sigot_migrate
                REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM sigot_app;
            ALTER DEFAULT PRIVILEGES FOR ROLE sigot_migrate
                REVOKE USAGE, SELECT ON SEQUENCES FROM sigot_app;
            """,
        ),
    ]
