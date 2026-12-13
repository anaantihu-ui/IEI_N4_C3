"""Adaptador compartido: los formularios conservan permisos, reglas y auditoría REST.

No hace solicitudes HTTP internas. Reutiliza los serializers y los métodos de
persistencia de los ViewSets dentro del mismo bloqueo que utiliza la API.
"""
from types import SimpleNamespace
from django.core.exceptions import PermissionDenied
from django.contrib.auth.models import Group
from django.db import transaction
from django.shortcuts import get_object_or_404
from . import forms as f, views as api, models as m
from .access import administrador, coordinador, perfil, permiso_modelo

# slug: título, formulario, ViewSet
ENTIDADES = {
    'organizaciones': ('Organizaciones', f.OrganizacionForm, api.OrganizacionViewSet),
    'perfiles': ('Personas y perfiles', f.PerfilForm, api.PerfilViewSet),
    'categorias': ('Categorías', f.CategoriaForm, api.CategoriaViewSet),
    'ubicaciones': ('Ubicaciones', f.UbicacionForm, api.UbicacionViewSet),
    'actividades': ('Actividades', f.ActividadForm, api.ActividadViewSet),
    'inscripciones': ('Inscripciones', f.InscripcionForm, api.InscripcionViewSet),
    'asistencias': ('Asistencias', f.AsistenciaForm, api.AsistenciaViewSet),
    'recursos': ('Recursos', f.RecursoForm, api.RecursoViewSet),
    'asignaciones': ('Asignación de recursos', f.AsignacionRecursoForm, api.AsignacionRecursoViewSet),
    'incidencias': ('Incidencias', f.IncidenciaForm, api.IncidenciaViewSet),
}

SECCIONES_EXTRA = [
    ('auditoria', 'Auditoría'),
    ('grupos', 'Grupos'),
]

VISTAS_VOLUNTARIO = {'organizaciones', 'perfiles', 'categorias', 'actividades', 'inscripciones', 'asistencias', 'incidencias'}
ACCIONES_PERMISO = {'ver': 'view', 'crear': 'add', 'editar': 'change', 'eliminar': 'delete'}


def permiso_entidad(entidad, accion):
    if entidad == 'grupos':
        model = Group
    elif entidad == 'auditoria':
        model = m.EventoAuditoria
    else:
        model = ENTIDADES[entidad][2].serializer_class.Meta.model
    return permiso_modelo(model, ACCIONES_PERMISO[accion])


def viewset(entidad, request):
    view = ENTIDADES[entidad][2]()
    view.request = SimpleNamespace(user=request.user, query_params=getattr(request, 'GET', {}))
    view.format_kwarg = None
    view.args, view.kwargs = (), {}
    return view


def puede_ver(entidad, user):
    if not user.is_authenticated or not user.has_perm(permiso_entidad(entidad, 'ver')):
        return False
    if administrador(user):
        return True
    if entidad == 'grupos':
        return False
    if coordinador(user):
        return True
    if perfil(user):
        return entidad in VISTAS_VOLUNTARIO
    return False


def menu_para(user):
    if not user.is_authenticated:
        return []
    items = [(slug, config[0]) for slug, config in ENTIDADES.items() if puede_ver(slug, user)]
    for slug, label in SECCIONES_EXTRA:
        if puede_ver(slug, user):
            items.append((slug, label))
    return items


def puede_escribir(entidad, user, accion, obj=None):
    if accion == 'ver':
        return puede_ver(entidad, user)
    if not user.is_authenticated or not user.has_perm(permiso_entidad(entidad, accion)):
        return False
    if entidad == 'auditoria':
        return False
    if administrador(user):
        return True
    if entidad in ['grupos', 'organizaciones', 'categorias']:
        return False
    if entidad == 'perfiles':
        return accion == 'editar' and (obj is None or obj.usuario_id == user.pk)
    if entidad == 'inscripciones':
        if coordinador(user):
            return obj is None or api.organization_id(obj) == user.perfil.organizacion_id
        if perfil(user):
            return True if accion == 'crear' else (obj is None or obj.voluntario.usuario_id == user.pk)
        return False
    if entidad == 'incidencias':
        if coordinador(user):
            return obj is None or api.organization_id(obj) == user.perfil.organizacion_id
        if perfil(user):
            if accion == 'crear':
                return True
            return obj is None or (obj.reportante_id == user.pk and obj.estado == m.Incidencia.Estado.ABIERTA)
        return False
    if not coordinador(user):
        return False
    return obj is None or api.organization_id(obj) == user.perfil.organizacion_id


def exigir_permiso(entidad, user, accion, obj=None):
    if not puede_escribir(entidad, user, accion, obj):
        raise PermissionDenied('Tus permisos o tu perfil no permiten esta operación.')


@transaction.atomic
def guardar(entidad, request, payload, pk=None):
    list(m.Organizacion.objects.select_for_update().order_by('pk').values_list('pk', flat=True))
    view = viewset(entidad, request)
    # Recargar: ModelForm modifica su instancia durante is_valid(). Necesitamos
    # los valores originales para comprobar relaciones inmutables y auditar.
    obj = get_object_or_404(view.get_queryset(), pk=pk) if pk else None
    exigir_permiso(entidad, request.user, 'editar' if pk else 'crear', obj)
    serializer = view.get_serializer(instance=obj, data=payload)
    serializer.is_valid(raise_exception=True)
    if obj:
        view.perform_update(serializer)
    else:
        view.perform_create(serializer)
    return serializer.instance


@transaction.atomic
def eliminar(entidad, request, pk):
    list(m.Organizacion.objects.select_for_update().order_by('pk').values_list('pk', flat=True))
    view = viewset(entidad, request)
    obj = get_object_or_404(view.get_queryset(), pk=pk)
    exigir_permiso(entidad, request.user, 'eliminar', obj)
    view.perform_destroy(obj)
