"""Application configuration for the media directory (feature 04 TASK-01)."""

from django.apps import AppConfig


class PrensaConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.prensa"
    label = "prensa"
    verbose_name = "Prensa"
