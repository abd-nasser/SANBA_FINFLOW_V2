# auth_app/middleware.py
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import NoReverseMatch, reverse


class ForceCredentialChangeMiddleware:
    """
    Redirige tout utilisateur interne authentifié ayant `must_change_credentials=True`
    vers la page de changement d'identifiants avant d'accéder à l'ERP.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def _exempt_paths(self):
        paths = set()
        for name in ("auth_app:change_credentials", "auth_app:logout", "auth_app:login"):
            try:
                paths.add(reverse(name))
            except NoReverseMatch:
                pass
        return paths

    def _is_exempt_prefix(self, path):
        prefixes = ("/admin/", "/__reload__/")
        for url_setting in (settings.STATIC_URL, settings.MEDIA_URL):
            if url_setting:
                prefix = url_setting if url_setting.startswith("/") else f"/{url_setting}"
                prefixes += (prefix,)
        return any(path.startswith(p) for p in prefixes)

    def __call__(self, request):
        user = getattr(request, "user", None)
        if (
            user is not None
            and user.is_authenticated
            and getattr(user, "is_interne", False)
            and getattr(user, "must_change_credentials", False)
        ):
            path = request.path_info
            if path not in self._exempt_paths() and not self._is_exempt_prefix(path):
                target = reverse("auth_app:change_credentials")
                if request.headers.get("HX-Request") == "true":
                    response = HttpResponse(status=204)
                    response["HX-Redirect"] = target
                    return response
                return redirect(target)

        return self.get_response(request)
