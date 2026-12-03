"""Mount these under the admin's own prefix, before admin.site.urls:

    path("admin/", include("super_ui.urls")),
    path("admin/", admin.site.urls),
"""
from django.urls import path

from . import views

urlpatterns = [
    path("manifest.webmanifest", views.manifest, name="super_ui_manifest"),
    path("sw.js", views.service_worker, name="super_ui_service_worker"),
]
