"""
Library application configuration.

@author zexuan.peng
@created 2026-12-12
"""

from django.apps import AppConfig


class LibraryConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "library"
