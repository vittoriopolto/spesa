import json

from django.http import JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .models import (
    NOME_MAX,
    NOTA_MAX,
    QUANTITA_MAX,
    Categoria,
    Prodotto,
    Voce,
    chiave,
    pulisci,
    pulisci_nota,
)


def stato():
    prodotti = list(Prodotto.objects.values_list("nome", "categoria"))
    return {
        "voci": [
            {
                "nome": v.prodotto.nome,
                "nota": v.nota,
                "quantita": v.quantita,
                "presa": v.presa,
            }
            for v in Voce.objects.select_related("prodotto")
        ],
        "prodotti": [nome for nome, _ in prodotti],
        # A parte e non dentro "prodotti", che le pagine rimaste aperte leggono come nomi.
        "categorie": Categoria.choices,
        "categoria_di": dict(prodotti),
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
    nome, nota = pulisci(dati["nome"]), pulisci_nota(dati.get("nota", ""))
    prodotto, _ = Prodotto.objects.get_or_create(chiave=chiave(nome), defaults={"nome": nome})
    # Arriva solo se è stata scelta a mano: altrimenti resta quella che il prodotto ha già.
    if "categoria" in dati:
        _cambia_categoria(dati)
    Voce.objects.update_or_create(
        prodotto=prodotto,
        nota_chiave=nota.lower(),
        defaults={"quantita": _quantita(dati), "presa": False},
        create_defaults={"nota": nota, "quantita": _quantita(dati)},
    )


def _cambia_quantita(dati):
    _voci(dati).update(quantita=_quantita(dati))


def _cambia_categoria(dati):
    categoria = Categoria(dati["categoria"])
    Prodotto.objects.filter(chiave=chiave(dati["nome"])).update(categoria=categoria)


def _segna(dati):
    if not isinstance(dati["presa"], bool):
        raise ValueError
    _voci(dati).update(presa=dati["presa"])


def _cancella(dati):
    _voci(dati).delete()


def _finisci(dati):
    """Toglie le cose prese; quelle che mancano restano per la prossima volta."""
    # "nomi" arriva dalle pagine rimaste aperte da prima che ci fossero le note.
    voci = dati["voci"] if "voci" in dati else [{"nome": nome} for nome in dati["nomi"]]
    for voce in voci:
        _voci(voce).filter(presa=True).delete()


AZIONI = {
    "metti": _metti,
    "quantita": _cambia_quantita,
    "categoria": _cambia_categoria,
    "segna": _segna,
    "cancella": _cancella,
    "finisci": _finisci,
}


def _voci(dati):
    return Voce.objects.filter(
        prodotto__chiave=chiave(dati["nome"]),
        nota_chiave=pulisci_nota(dati.get("nota", "")).lower(),
    )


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
            nome, nota = pulisci(dati["nome"]), pulisci_nota(dati.get("nota", ""))
            if not 0 < len(nome) <= NOME_MAX or len(nota) > NOTA_MAX:
                raise ValueError
            # Postgres non accetta il carattere nullo nei testi.
            if "\0" in nome + nota:
                raise ValueError
        azione(dati)
    except (ValueError, KeyError, TypeError, AttributeError):
        return JsonResponse({"errore": "Richiesta non valida."}, status=400)
    return JsonResponse(stato())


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
