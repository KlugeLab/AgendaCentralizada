from django.db import migrations


def crear(apps, schema_editor):
    Equipo = apps.get_model("eventos", "Equipo")
    for n in range(1, 10):
        Equipo.objects.create(nombre=f"Equipo {n}")


class Migration(migrations.Migration):
    dependencies = [("eventos", "0001_inicial")]
    operations = [migrations.RunPython(crear, migrations.RunPython.noop)]
