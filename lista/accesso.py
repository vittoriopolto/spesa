"""Password unica, al posto degli account, per tenere fuori chi trova il link."""
import hashlib

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.crypto import constant_time_compare

ERRORI_MAX = 20
FINESTRA = 10 * 60
PAGINE_LIBERE = ("/entra/", "/manifest.webmanifest")


def _impronta():
    # Cambiando la password i vecchi accessi decadono.
    return hashlib.sha256(f"{settings.SECRET_KEY}:{settings.SPESA_PASSWORD}".encode()).hexdigest()


def ha_accesso(request):
    return not settings.SPESA_PASSWORD or constant_time_compare(
        request.session.get("accesso", ""), _impronta()
    )


def prova_password(request, password):
    """True se entra, False se è sbagliata, None se ci sono stati troppi errori."""
    cache.add("errori-password", 0, FINESTRA)
    if cache.get("errori-password", 0) >= ERRORI_MAX:
        return None
    if not constant_time_compare(password.strip(), settings.SPESA_PASSWORD):
        try:
            cache.incr("errori-password")
        except ValueError:
            cache.set("errori-password", 1, FINESTRA)
        return False
    request.session.cycle_key()
    request.session["accesso"] = _impronta()
    return True


class PasswordMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path in PAGINE_LIBERE or ha_accesso(request):
            return self.get_response(request)
        if request.path.startswith("/api/"):
            return JsonResponse({"errore": "Serve la password."}, status=401)
        return redirect("entra")
