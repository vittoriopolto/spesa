from django.db import migrations

# Così i suggerimenti sono utili dal primo giorno; il resto si aggiunge usando l'app.
PRODOTTI = """
Aceto balsamico, Acqua, Aglio, Albicocche, Alluminio, Ammorbidente, Arance, Asparagi, Avocado,
Banane, Basilico, Bicarbonato, Birra, Biscotti, Bresaola, Broccoli, Burro, Caffè, Capperi,
Carciofi, Carne macinata, Carote, Carta forno, Carta igienica, Cavolfiore, Ceci, Cereali,
Cetrioli, Ciliegie, Cioccolato, Cipolle, Cous cous, Crackers, Dado, Dentifricio,
Detersivo lavastoviglie, Detersivo lavatrice, Detersivo piatti, Fagioli, Fagiolini, Farina,
Fazzoletti, Fette biscottate, Finocchi, Formaggio, Fragole, Funghi, Gelato, Gnocchi, Gorgonzola,
Grissini, Insalata, Kiwi, Lamponi, Latte, Lenticchie, Lievito, Limoni, Maionese, Mandarini,
Marmellata, Mele, Melanzane, Melone, Miele, Mortadella, Mozzarella, Noci, Olio di semi,
Olio extravergine, Olive, Pancetta, Pane, Pane integrale, Panna da cucina, Parmigiano,
Passata di pomodoro, Pasta, Patate, Pellicola, Pepe, Peperoni, Pere, Pesche, Pesto,
Petto di pollo, Piadine, Piselli, Pizza surgelata, Pomodori, Pomodori ciliegini, Prezzemolo,
Prosciutto cotto, Prosciutto crudo, Riso, Ricotta, Rosmarino, Rotoloni, Sacchetti spazzatura,
Salame, Sale, Salmone, Salsiccia, Sapone, Shampoo, Spinaci, Spugne, Stracchino, Succo di frutta,
Sugo pronto, Tè, Tonno, Tovaglioli, Uova, Uva, Vino, Wurstel, Yogurt, Zucca, Zucchero, Zucchine
"""


def aggiungi(apps, schema_editor):
    Prodotto = apps.get_model("lista", "Prodotto")
    nomi = [" ".join(nome.split()) for nome in PRODOTTI.split(",")]
    Prodotto.objects.bulk_create(
        [Prodotto(nome=nome, chiave=nome.lower()) for nome in nomi], ignore_conflicts=True
    )


class Migration(migrations.Migration):
    dependencies = [("lista", "0001_initial")]
    operations = [migrations.RunPython(aggiungi, migrations.RunPython.noop)]
