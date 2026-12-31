from django.db import models

NOME_MAX = 80
NOTA_MAX = 120
QUANTITA_MAX = 999


class Categoria(models.TextChoices):
    """L'ordine è quello dell'elenco. Per aggiungerne una basta una riga qui e la migrazione."""

    FRUTTA_VERDURA = "frutta-verdura", "Frutta e verdura"
    CARNE_PESCE = "carne-pesce", "Carne e pesce"
    FORMAGGI_SALUMI = "formaggi-salumi", "Formaggi e salumi"
    FRIGO = "frigo", "Frigo"
    SURGELATI = "surgelati", "Surgelati"
    PANE_PASTA = "pane-pasta", "Pane e pasta"
    SCATOLAME = "scatolame", "Scatolame"
    COLAZIONE = "colazione", "Colazione"
    BEVANDE = "bevande", "Bevande"
    CASA = "casa", "Cose casa"
    IGIENE = "igiene", "Igiene persona"
    MICI = "mici", "Mici"
    ALTRO = "altro", "Altro"


def pulisci(nome):
    """Spazi in ordine e iniziale maiuscola: " pane  integrale" -> "Pane integrale"."""
    nome = " ".join(nome.split())
    return nome[:1].upper() + nome[1:]


def pulisci_nota(nota):
    return " ".join(nota.split())


def chiave(nome):
    return pulisci(nome).lower()


class Prodotto(models.Model):
    """Tutto ciò che è stato aggiunto almeno una volta: alimenta i suggerimenti."""

    nome = models.CharField(max_length=NOME_MAX)
    # Nome in minuscolo: "Latte" e "latte" sono lo stesso prodotto.
    chiave = models.CharField(max_length=NOME_MAX * 2, unique=True)
    # Sta sul prodotto, non sulla riga: la volta dopo è già quella giusta.
    categoria = models.CharField(
        max_length=20, choices=Categoria.choices, default=Categoria.ALTRO
    )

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
