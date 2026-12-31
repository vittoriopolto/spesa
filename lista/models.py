from django.db import models

NOME_MAX = 80
NOTA_MAX = 120
QUANTITA_MAX = 999
CATEGORIA_MAX = 30
# Ci finisce tutto ciò che non ha una categoria sua: non si può eliminare.
ALTRO = "altro"


def pulisci(nome):
    """Spazi in ordine e iniziale maiuscola: " pane  integrale" -> "Pane integrale"."""
    nome = " ".join(nome.split())
    return nome[:1].upper() + nome[1:]


def pulisci_nota(nota):
    return " ".join(nota.split())


def chiave(nome):
    return pulisci(nome).lower()


class Categoria(models.Model):
    """Si ordinano e si aggiungono dalla pagina /admin."""

    codice = models.CharField(max_length=20, primary_key=True)
    nome = models.CharField(max_length=CATEGORIA_MAX)
    posizione = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["posizione", "nome"]

    def __str__(self):
        return self.nome


class Prodotto(models.Model):
    """Tutto ciò che è stato aggiunto almeno una volta: alimenta i suggerimenti."""

    nome = models.CharField(max_length=NOME_MAX)
    # Nome in minuscolo: "Latte" e "latte" sono lo stesso prodotto.
    chiave = models.CharField(max_length=NOME_MAX * 2, unique=True)
    # Sta sul prodotto, non sulla riga: la volta dopo è già quella giusta.
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, default=ALTRO)

    class Meta:
        ordering = ["chiave"]

    def __str__(self):
        return self.nome


class Voce(models.Model):
    """Una riga dell'elenco: lo stesso prodotto può comparire più volte, con note diverse."""

    prodotto = models.ForeignKey(Prodotto, on_delete=models.CASCADE)
    # La nota vive solo qui: sparisce con la riga e non entra nei suggerimenti.
    nota = models.CharField(max_length=NOTA_MAX, blank=True, default="")
    nota_chiave = models.CharField(max_length=NOTA_MAX * 2, blank=True, default="")
    quantita = models.PositiveSmallIntegerField(default=1)
    presa = models.BooleanField(default=False)
    aggiunta = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-aggiunta", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["prodotto", "nota_chiave"], name="voce_unica")
        ]

    def __str__(self):
        return f"{self.prodotto} ×{self.quantita}"
