from django.db import models

NOME_MAX = 80
QUANTITA_MAX = 999


def pulisci(nome):
    """Spazi in ordine e iniziale maiuscola: " pane  integrale" -> "Pane integrale"."""
    nome = " ".join(nome.split())
    return nome[:1].upper() + nome[1:]


def chiave(nome):
    return pulisci(nome).lower()


class Prodotto(models.Model):
    """Tutto ciò che è stato aggiunto almeno una volta: alimenta i suggerimenti."""

    nome = models.CharField(max_length=NOME_MAX)
    # Nome in minuscolo: "Latte" e "latte" sono lo stesso prodotto.
    chiave = models.CharField(max_length=NOME_MAX * 2, unique=True)

    class Meta:
        ordering = ["chiave"]

    def __str__(self):
        return self.nome


class Voce(models.Model):
    """Una riga dell'elenco della spesa."""

    prodotto = models.OneToOneField(Prodotto, on_delete=models.CASCADE)
    quantita = models.PositiveSmallIntegerField(default=1)
    presa = models.BooleanField(default=False)
    aggiunta = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-aggiunta", "-pk"]

    def __str__(self):
        return f"{self.prodotto} ×{self.quantita}"
