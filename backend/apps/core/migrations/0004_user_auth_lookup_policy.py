"""Narrow, fail-closed SELECT policy for the login lookup.

Authentication happens before any tenant context exists, but ``core_user`` is
protected by row-level security. This permissive SELECT policy exposes only the
row whose lowercased email matches ``app.auth_login_email`` (set by the login
view for the duration of the request transaction and then cleared). When the
setting is missing or empty, ``NULLIF`` yields NULL and no rows are visible, so
the table keeps failing closed. The ``org_isolation`` policy is unchanged.
"""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0003_auditlog"),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
            CREATE POLICY user_auth_lookup ON core_user
                FOR SELECT
                USING (
                    lower(email) = lower(
                        NULLIF(current_setting('app.auth_login_email', true), '')
                    )
                );
            """,
            reverse_sql="""
            DROP POLICY IF EXISTS user_auth_lookup ON core_user;
            """,
        ),
    ]
