from django.contrib import admin
from .models import Equipo, Horario, Reunion

admin.site.register(Equipo)
from .forms import HorarioForm


@admin.register(Horario)
class HorarioAdmin(admin.ModelAdmin):
    form = HorarioForm

    def save_model(self, request, obj, form, change):
        from .views import bloquear_agenda
        if change and {"inicio", "fin"}.intersection(form.changed_data):
            bloquear_agenda()
            Reunion.objects.filter(horario=obj).update(horario=None)
        super().save_model(request, obj, form, change)



@admin.register(Reunion)
class ReunionAdmin(admin.ModelAdmin):  # aquí se cancela o borra una reunión
    list_display = ["nombre", "fecha_hora", "hora_fin", "equipo", "cancelada"]

    def save_model(self, request, obj, form, change):
        if not change:
            obj.registrado_por = request.user
        super().save_model(request, obj, form, change)
