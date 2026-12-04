"""Application configuration for the generic contact modules (feature 03 TASK-04)."""

from django.apps import AppConfig


class GenericosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.genericos"
    label = "genericos"
    verbose_name = "Genéricos"
