from datetime import time
from django.db import migrations,models


def configurar(apps,schema_editor):
    # Una sola vez. No toca fechas, horas ni asignaciones de las reuniones.
    turnos = apps.get_model("eventos","Horario").objects.using(schema_editor.connection.alias)
    turnos.all().update(activo=False)
    for hora in (17,19):
        turnos.update_or_create(inicio=time(hora),fin=time(hora+1),defaults={"activo":True})


class Migration(migrations.Migration):
    dependencies = [("eventos","0007_distritos")]
    operations = [
        migrations.RunPython(configurar,migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="horario",
            constraint=models.CheckConstraint(
                condition=models.Q(activo=False) | models.Q(
                    inicio__minute=0, inicio__second=0, fin__minute=0, fin__second=0,
                    fin__hour=models.F("inicio__hour") + 1,
                ),
                name="turno_activo_de_una_hora",
                violation_error_message="El turno activo debe empezar en punto y durar una hora.",
            ),
        ),
    ]
