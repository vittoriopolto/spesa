import json

from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.templatetags.static import static
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .accesso import ha_accesso, prova_password
from .models import NOME_MAX, QUANTITA_MAX, Prodotto, Voce, chiave, pulisci


def stato():
    return {
        "voci": [
            {"nome": v.prodotto.nome, "quantita": v.quantita, "presa": v.presa}
            for v in Voce.objects.select_related("prodotto")
        ],
        "prodotti": list(Prodotto.objects.values_list("nome", flat=True)),
    }


@never_cache
@ensure_csrf_cookie
@require_GET
def lista(request):
    return render(request, "lista/lista.html", {"stato": stato()})


@never_cache
@require_GET
def api_stato(request):
    return JsonResponse(stato())


# Le azioni indicano sempre il risultato voluto (quantità totale, presa sì/no): se la rete
# cade e il telefono rimanda la stessa azione, l'elenco non cambia due volte.


def _metti(dati):
    """Mette un prodotto in elenco (o ce lo rimette) con la quantità indicata."""
    nome = pulisci(dati["nome"])
    prodotto, _ = Prodotto.objects.get_or_create(chiave=chiave(nome), defaults={"nome": nome})
    Voce.objects.update_or_create(
        prodotto=prodotto, defaults={"quantita": _quantita(dati), "presa": False}
    )


def _cambia_quantita(dati):
    _voci(dati).update(quantita=_quantita(dati))


def _segna(dati):
    if not isinstance(dati["presa"], bool):
        raise ValueError
    _voci(dati).update(presa=dati["presa"])


def _cancella(dati):
    _voci(dati).delete()


def _finisci(dati):
    """Toglie le cose prese; quelle che mancano restano per la prossima volta."""
    if not isinstance(dati["nomi"], list):
        raise ValueError
    chiavi = [chiave(nome) for nome in dati["nomi"]]
    Voce.objects.filter(presa=True, prodotto__chiave__in=chiavi).delete()


AZIONI = {
    "metti": _metti,
    "quantita": _cambia_quantita,
    "segna": _segna,
    "cancella": _cancella,
    "finisci": _finisci,
}


def _voci(dati):
    return Voce.objects.filter(prodotto__chiave=chiave(dati["nome"]))


def _quantita(dati):
    quantita = dati["quantita"]
    if type(quantita) is not int or not 1 <= quantita <= QUANTITA_MAX:
        raise ValueError
    return quantita


@require_POST
def api_azione(request):
    try:
        dati = json.loads(request.body)
        azione = AZIONI[dati["azione"]]
        if "nome" in dati:
            nome = pulisci(dati["nome"])
            # Postgres non accetta il carattere nullo nei testi.
            if not 0 < len(nome) <= NOME_MAX or "\0" in nome:
                raise ValueError
        azione(dati)
    except (ValueError, KeyError, TypeError, AttributeError):
        return JsonResponse({"errore": "Richiesta non valida."}, status=400)
    return JsonResponse(stato())


@never_cache
def entra(request):
    if ha_accesso(request):
        return redirect("lista")
    errore = None
    if request.method == "POST":
        esito = prova_password(request, request.POST.get("password", ""))
        if esito:
            return redirect("lista")
        errore = (
            "Password sbagliata, riprova."
            if esito is False
            else "Troppi tentativi: riprova tra dieci minuti."
        )
    return render(request, "lista/entra.html", {"errore": errore})


@require_GET
def manifest(request):
    return JsonResponse(
        {
            "name": "Spesa",
            "short_name": "Spesa",
            "lang": "it",
            "start_url": "/",
            "display": "standalone",
            "background_color": "#1b2a4e",
            "theme_color": "#1b2a4e",
            "icons": [
                {
                    "src": static(f"lista/icona-{lato}.png"),
                    "sizes": f"{lato}x{lato}",
                    "type": "image/png",
                    "purpose": "any maskable",
                }
                for lato in (192, 512)
            ],
        },
        content_type="application/manifest+json",
    )
