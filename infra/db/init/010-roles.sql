-- SIGOT — aprovisionamiento idempotente de roles y PostGIS.
--
-- NO se ejecuta desde docker-entrypoint-initdb.d: se corre explícitamente
-- (psql -f) tanto en desarrollo como en CI, para que también funcione sobre
-- volúmenes ya existentes. Es seguro reejecutarlo: crea roles solo si faltan,
-- asegura atributos/contraseñas y usa CREATE EXTENSION IF NOT EXISTS.
--
-- Las contraseñas llegan como variables de entorno del contenedor; nunca se
-- escriben literales en este archivo ni en los compose.

\set ON_ERROR_STOP on

\getenv app_password SIGOT_APP_DB_PASSWORD
\getenv migrate_password SIGOT_MIGRATE_DB_PASSWORD
\getenv app_db POSTGRES_DB

-- Roles: falla cerrada. Ninguno puede saltarse RLS (NOBYPASSRLS).
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sigot_app') THEN
        CREATE ROLE sigot_app LOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sigot_migrate') THEN
        CREATE ROLE sigot_migrate LOGIN;
    END IF;
END
$$;

-- Runtime: sin privilegios de DDL a nivel cluster.
ALTER ROLE sigot_app WITH
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS
    PASSWORD :'app_password';

-- Migraciones: puede crear la BD de pruebas, pero sigue sin BYPASSRLS.
ALTER ROLE sigot_migrate WITH
    LOGIN NOSUPERUSER CREATEDB NOCREATEROLE NOBYPASSRLS
    PASSWORD :'migrate_password';

-- Base de datos de la aplicación.
\connect :"app_db"

CREATE EXTENSION IF NOT EXISTS postgis;

GRANT CREATE, USAGE ON SCHEMA public TO sigot_app;
GRANT CREATE, USAGE ON SCHEMA public TO sigot_migrate;

-- template1: toda BD nueva (p. ej. la BD de test) hereda PostGIS y los grants.
\connect template1

CREATE EXTENSION IF NOT EXISTS postgis;

GRANT CREATE, USAGE ON SCHEMA public TO sigot_app;
GRANT CREATE, USAGE ON SCHEMA public TO sigot_migrate;
