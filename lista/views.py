import json

from django.http import JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.utils.text import slugify
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .models import (
    ALTRO,
    CATEGORIA_MAX,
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
    prodotti = list(Prodotto.objects.values_list("nome", "categoria_id"))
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
        "categorie": list(Categoria.objects.values_list("codice", "nome")),
        "categoria_di": dict(prodotti),
    }


@never_cache
@ensure_csrf_cookie
@require_GET
def lista(request):
    return render(request, "lista/lista.html", {"stato": stato()})


@never_cache
@ensure_csrf_cookie
@require_GET
def admin(request):
    return render(request, "lista/admin.html", {"stato": stato(), "nome_max": CATEGORIA_MAX})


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
    # Se nel frattempo è stata eliminata, la cosa va in elenco lo stesso.
    if "categoria" in dati and dati["categoria"] in Categoria.objects.in_bulk():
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
    categoria = Categoria.objects.in_bulk()[dati["categoria"]]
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


def _ordina_categorie(dati):
    categorie = Categoria.objects.in_bulk()
    ordine = [categorie.pop(codice) for codice in dati["codici"]]
    # In coda quelle aggiunte da un altro telefono, che questo non conosceva ancora.
    ordine += sorted(categorie.values(), key=lambda c: c.posizione)
    _numera(ordine)


def _nuova_categoria(dati):
    nome = pulisci(dati["nome"])
    if len(nome) > CATEGORIA_MAX:
        raise ValueError
    categorie = list(Categoria.objects.all())
    if any(chiave(c.nome) == chiave(nome) for c in categorie):
        return
    base = codice = slugify(nome)[:16].strip("-") or "categoria"
    numero = 2
    while any(c.codice == codice for c in categorie):
        codice, numero = f"{base}-{numero}", numero + 1
    nuova = Categoria.objects.create(codice=codice, nome=nome, posizione=len(categorie))
    # In fondo, ma prima di "Altro" se è l'ultima.
    ultima_altro = categorie[-1].codice == ALTRO
    categorie.insert(len(categorie) - ultima_altro, nuova)
    _numera(categorie)


def _elimina_categoria(dati):
    if dati["codice"] == ALTRO:
        raise ValueError
    Prodotto.objects.filter(categoria=dati["codice"]).update(categoria=ALTRO)
    Categoria.objects.filter(codice=dati["codice"]).delete()


def _numera(categorie):
    for posizione, categoria in enumerate(categorie):
        categoria.posizione = posizione
    Categoria.objects.bulk_update(categorie, ["posizione"])


AZIONI = {
    "ordina_categorie": _ordina_categorie,
    "nuova_categoria": _nuova_categoria,
    "elimina_categoria": _elimina_categoria,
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
        if "\0" in str(dati.get("codice", "")):
            raise ValueError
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
