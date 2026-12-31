import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("lista", "0005_categoria")]
    operations = [
        migrations.AlterField(
            model_name="prodotto",
            name="categoria",
            field=models.ForeignKey(
                default="altro", on_delete=django.db.models.deletion.PROTECT, to="lista.categoria"
            ),
        ),
    ]
