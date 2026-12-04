"""Application configuration for the shared catalogs (feature 03 TASK-03)."""

from django.apps import AppConfig


class CatalogosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.catalogos"
    label = "catalogos"
    verbose_name = "Catálogos"
