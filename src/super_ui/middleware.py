"""Speak one language in the admin whatever the site's language is.

    MIDDLEWARE = [..., "django.middleware.locale.LocaleMiddleware" (if any), "super_ui.middleware.AdminLanguageMiddleware", ...]
    SUPER_UI = {"LANGUAGE": "it"}
"""
from django.urls import NoReverseMatch, reverse
from django.utils import translation

from super_ui import conf


class AdminLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self._prefix = None

    def prefix(self):
        if self._prefix is None:
            try:
                self._prefix = reverse("admin:index")
            except NoReverseMatch:
                self._prefix = ""
        return self._prefix

    def __call__(self, request):
        language = conf.get("LANGUAGE")
        prefix = self.prefix()
        if not language or not prefix or not request.path.startswith(prefix):
            return self.get_response(request)
        with translation.override(language):
            request.LANGUAGE_CODE = language
            response = self.get_response(request)
            response.headers.setdefault("Content-Language", language)
            return response
