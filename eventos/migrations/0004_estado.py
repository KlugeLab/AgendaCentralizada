from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [("eventos", "0003_perfil")]

    operations = [
        migrations.AddField(
            model_name="reunion",
            name="estado",
            field=models.CharField(
                choices=[
                    ("pendiente", "Pendiente"),
                    ("confirmada", "Confirmada"),
                    ("realizada", "Realizada"),
                    ("no_asistio", "No asistió"),
                ],
                default="pendiente",
                max_length=12,
            ),
        ),
    ]
