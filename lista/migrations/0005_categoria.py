from django.db import migrations, models

# Le tredici di partenza, nello stesso ordine di prima.
CATEGORIE = [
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
]


def crea(apps, schema_editor):
    Categoria = apps.get_model("lista", "Categoria")
    Categoria.objects.bulk_create(
        Categoria(codice=codice, nome=nome, posizione=posizione)
        for posizione, (codice, nome) in enumerate(CATEGORIE)
    )


class Migration(migrations.Migration):
    dependencies = [("lista", "0004_categorie")]
    operations = [
        migrations.CreateModel(
            name="Categoria",
            fields=[
                ("codice", models.CharField(max_length=20, primary_key=True, serialize=False)),
                ("nome", models.CharField(max_length=30)),
                ("posizione", models.PositiveSmallIntegerField()),
            ],
            options={"ordering": ["posizione", "nome"]},
        ),
        migrations.RunPython(crea, migrations.RunPython.noop),
    ]
