from django.db import migrations, models

# Prima sistemazione dei prodotti già presenti. Quelli non riconosciuti restano in "Altro".
CATEGORIE = {
    "frutta-verdura": """
        Aglio, Albicocche, Ananas, Arance, Asparagi, Avocado, Banane, Basilico, Bietole, Broccoli,
        Carciofi, Carote, Cavolfiore, Cavolo, Cetrioli, Ciliegie, Cipolle, Fagiolini, Finocchi,
        Fragole, Frutta, Funghi, Insalata, Kiwi, Lamponi, Limoni, Mandarini, Mela, Mele, Melanzane,
        Melone, Mirtilli, Noci, Patate, Peperoni, Pere, Pesche, Pomodori, Porri, Prezzemolo,
        Radicchio, Rosmarino, Rucola, Sedano, Spinaci, Uva, Verdura, Zenzero, Zucca, Zucchine""",
    "carne-pesce": """
        Carne, Hamburger, Pesce, Petto di pollo, Pollo, Salmone, Salsiccia, Salsicce, Tacchino""",
    "formaggi-salumi": """
        Bresaola, Formaggio, Gorgonzola, Grana, Mortadella, Mozzarella, Pancetta, Parmigiano,
        Pecorino, Prosciutto, Ricotta, Salame, Scamorza, Speck, Stracchino""",
    "frigo": "Burro, Latte, Panna, Uova, Wurstel, Yogurt",
    "surgelati": "Gelato, Pizza surgelata, Surgelati",
    "pane-pasta": """
        Cous cous, Crackers, Farina, Gnocchi, Grissini, Lievito, Pane, Pasta, Piadine, Riso""",
    "scatolame": """
        Capperi, Ceci, Fagioli, Lenticchie, Mais, Olive, Passata di pomodoro, Pelati, Pesto,
        Piselli, Sugo pronto, Tonno""",
    "colazione": """
        Biscotti, Caffè, Cereali, Cioccolato, Fette biscottate, Marmellata, Miele, Nutella, Tè,
        Zucchero""",
    "bevande": "Acqua, Birra, Coca cola, Succo di frutta, Vino",
    "casa": """
        Alluminio, Ammorbidente, Bicarbonato, Candeggina, Carta forno, Carta igienica, Detersivo,
        Pellicola, Rotoloni, Sacchetti, Scottex, Spugne, Tovaglioli""",
    "igiene": """
        Bagnoschiuma, Balsamo, Colluttorio, Cotton fioc, Dentifricio, Deodorante, Fazzoletti,
        Sapone, Shampoo, Spazzolino""",
    "mici": "Crocchette, Croccantini, Gatti, Gatto, Lettiera, Mici, Sabbia, Sabbietta",
}
DOVE = {
    " ".join(nome.split()).lower(): categoria
    for categoria, nomi in CATEGORIE.items()
    for nome in nomi.split(",")
}


def trova(chiave):
    """La categoria del nome o del suo inizio: "latte senza lattosio" va con "latte"."""
    parole = chiave.split()
    for quante in range(len(parole), 0, -1):
        categoria = DOVE.get(" ".join(parole[:quante]))
        if categoria:
            return categoria
    return None


def assegna(apps, schema_editor):
    for prodotto in apps.get_model("lista", "Prodotto").objects.all():
        categoria = trova(prodotto.chiave)
        if categoria:
            prodotto.categoria = categoria
            prodotto.save(update_fields=["categoria"])


class Migration(migrations.Migration):
    dependencies = [("lista", "0003_note")]
    operations = [
        migrations.AddField(
            model_name="prodotto",
            name="categoria",
            field=models.CharField(
                choices=[
                    ("frutta-verdura", "Frutta e verdura"),
                    ("carne-pesce", "Carne e pesce"),
                    ("formaggi-salumi", "Formaggi e salumi"),
                    ("frigo", "Frigo"),
                    ("surgelati", "Surgelati"),
                    ("pane-pasta", "Pane e pasta"),
                    ("scatolame", "Scatolame"),
                    ("colazione", "Colazione"),
                    ("bevande", "Bevande"),
                    ("casa", "Cose casa"),
                    ("igiene", "Igiene persona"),
                    ("mici", "Mici"),
                    ("altro", "Altro"),
                ],
                default="altro",
                max_length=20,
            ),
        ),
        migrations.RunPython(assegna, migrations.RunPython.noop),
    ]
