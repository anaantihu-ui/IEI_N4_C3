from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group
from . import models

# Las operaciones de negocio se realizan por API: este panel permite inspección.
# Así se evita que ediciones administrativas omitan validaciones y auditoría.
class SoloLecturaAdmin(admin.ModelAdmin):
    # El admin no aplica los filtros por organización de la API: solo inspección global.
    def has_module_permission(self, request):
        return request.user.is_superuser
    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

for model in [models.Organizacion, models.Perfil, models.Categoria, models.Ubicacion,
              models.Actividad, models.Inscripcion, models.Asistencia, models.Recurso,
              models.AsignacionRecurso, models.Incidencia, models.EventoAuditoria]:
    admin.site.register(model, SoloLecturaAdmin)


class GrupoLecturaAdmin(SoloLecturaAdmin, GroupAdmin):
    pass  # Las escrituras de grupos pasan por /web/grupos/ y generan auditoría.


class UsuarioGlobalAdmin(UserAdmin):
    def has_module_permission(self, request):
        return request.user.is_superuser
    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser
    def has_add_permission(self, request):
        return request.user.is_superuser
    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


admin.site.unregister(Group)
admin.site.register(Group, GrupoLecturaAdmin)
admin.site.unregister(get_user_model())
admin.site.register(get_user_model(), UsuarioGlobalAdmin)
