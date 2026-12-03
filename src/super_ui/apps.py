from django.apps import AppConfig


class SuperUIConfig(AppConfig):
    """The admin's look: the section menu, the shell templates, the components and their stylesheet."""

    name = "super_ui"
    verbose_name = "Super UI"
    default_auto_field = "django.db.models.AutoField"

    def ready(self):
        from super_ui import (
            checks,  # noqa: F401  registers the system checks
            conf,
        )
        from super_ui.dashboard import configured

        # Import the widgets the settings list, so a typo shows at startup, not on the home page.
        if conf.get("DASHBOARD")["widgets"] is not None:
            configured()
