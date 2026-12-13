"""Control de acceso, roles, visibilidad y sincronización de grupos Django.

La fuente única de autoridad para los roles de dominio es:
- `user.is_superuser` -> Administrador global
- `Perfil.rol == 'coordinador'` con organización activa -> Coordinador de organización
- `Perfil.rol == 'voluntario'` -> Voluntario

Los grupos estándar de Django (`Administradores`, `Coordinadores`, `Voluntarios`)
se sincronizan automáticamente como reflejo de esa regla para evitar dos sistemas
de roles contradictorios. Los permisos asignados habilitan cada operación dentro
de ese ámbito; el rol por sí solo no basta para ejecutar el CRUD.
"""
from django.contrib.auth.models import Group, Permission
from django.db.models import Q
from rest_framework.exceptions import PermissionDenied
from .models import Actividad, Perfil

GRUPO_ADMINISTRADORES = 'Administradores'
GRUPO_COORDINADORES = 'Coordinadores'
GRUPO_VOLUNTARIOS = 'Voluntarios'
GRUPOS_SISTEMA = (GRUPO_ADMINISTRADORES, GRUPO_COORDINADORES, GRUPO_VOLUNTARIOS)
METODOS_PERMISO = {'GET': 'view', 'HEAD': 'view', 'OPTIONS': 'view',
                   'POST': 'add', 'PUT': 'change', 'PATCH': 'change', 'DELETE': 'delete'}


def permiso_modelo(model, operacion):
    """Nombre completo del permiso Django, sin consultar registros del dominio."""
    return f'{model._meta.app_label}.{operacion}_{model._meta.model_name}'

# Permisos de modelos Django alineados con cada rol del dominio.
PERMISOS_POR_GRUPO = {
    GRUPO_ADMINISTRADORES: None,  # Todos los permisos de comunidad y auth.group
    GRUPO_COORDINADORES: [
        'view_organizacion', 'view_categoria', 'view_perfil', 'change_perfil',
        'view_ubicacion', 'add_ubicacion', 'change_ubicacion', 'delete_ubicacion',
        'view_actividad', 'add_actividad', 'change_actividad', 'delete_actividad',
        'view_inscripcion', 'add_inscripcion', 'change_inscripcion', 'delete_inscripcion',
        'view_asistencia', 'add_asistencia', 'change_asistencia', 'delete_asistencia',
        'view_recurso', 'add_recurso', 'change_recurso', 'delete_recurso',
        'view_asignacionrecurso', 'add_asignacionrecurso', 'change_asignacionrecurso', 'delete_asignacionrecurso',
        'view_incidencia', 'add_incidencia', 'change_incidencia', 'delete_incidencia',
        'view_eventoauditoria',
    ],
    GRUPO_VOLUNTARIOS: [
        'view_organizacion', 'view_categoria',
        'view_perfil', 'change_perfil',
        'view_actividad',
        'view_inscripcion', 'add_inscripcion', 'change_inscripcion', 'delete_inscripcion',
        'view_asistencia',
        'view_incidencia', 'add_incidencia', 'change_incidencia', 'delete_incidencia',
    ],
}


def perfil(user):
    return getattr(user, 'perfil', None) if user.is_authenticated else None


def administrador(user):
    return bool(user.is_authenticated and user.is_superuser)


def coordinador(user):
    p = perfil(user)
    return bool(p and p.rol == Perfil.Rol.COORDINADOR and p.organizacion_id and p.organizacion.activa)


def voluntario(user):
    p = perfil(user)
    return bool(p and p.rol == Perfil.Rol.VOLUNTARIO)


def nombre_grupo_usuario(user):
    """Determina el grupo Django canónico según is_superuser o Perfil.rol."""
    if not user or not user.is_authenticated or not user.pk or not user.is_active:
        return None
    if user.is_superuser:
        return GRUPO_ADMINISTRADORES
    # Consultar el estado persistido evita un perfil cacheado antes de cambiar el rol.
    p = Perfil.objects.select_related('organizacion').filter(usuario_id=user.pk).first()
    if not p:
        return None
    if p.rol == Perfil.Rol.COORDINADOR:
        return GRUPO_COORDINADORES if p.organizacion_id and p.organizacion.activa else None
    return GRUPO_VOLUNTARIOS


def _asignar_permisos_grupo(group, codenames):
    if codenames is None:
        perms = Permission.objects.filter(
            Q(content_type__app_label='comunidad')
            | Q(content_type__app_label='auth', content_type__model='group')
        )
    else:
        perms = Permission.objects.filter(
            content_type__app_label='comunidad',
            codename__in=codenames,
        )
    group.permissions.set(perms)


def asegurar_grupos_sistema():
    """Asigna valores iniciales solo al crear; conserva permisos concedidos/revocados."""
    grupos = {}
    for nombre, codenames in PERMISOS_POR_GRUPO.items():
        group, created = Group.objects.get_or_create(name=nombre)
        if created:
            _asignar_permisos_grupo(group, codenames)
        grupos[nombre] = group
    return grupos


def sincronizar_grupo_usuario(user):
    """Mantiene alineada la pertenencia de grupo Django con el rol efectivo del usuario."""
    if not user or not user.pk:
        return
    for cache in ['_perm_cache', '_group_perm_cache', '_user_perm_cache']:
        user.__dict__.pop(cache, None)
    target_name = nombre_grupo_usuario(user)
    if not target_name:
        user.groups.remove(*Group.objects.filter(name__in=GRUPOS_SISTEMA))
        return
    group, created = Group.objects.get_or_create(name=target_name)
    if created:
        _asignar_permisos_grupo(group, PERMISOS_POR_GRUPO[target_name])
    otros = list(user.groups.filter(name__in=GRUPOS_SISTEMA).exclude(name=target_name))
    if otros:
        user.groups.remove(*otros)
    if not user.groups.filter(pk=group.pk).exists():
        user.groups.add(group)


def exigir_gestion(user, organizacion):
    if administrador(user):
        return
    p = perfil(user)
    if not coordinador(user) or p.organizacion_id != organizacion.pk:
        raise PermissionDenied('Solo el coordinador de esta organización puede realizar esta operación.')


def actividades_visibles(user):
    qs = Actividad.objects.select_related('organizacion', 'ubicacion', 'categoria', 'coordinador')
    if administrador(user):
        return qs
    publicas = Q(publica=True) & ~Q(estado=Actividad.Estado.BORRADOR) & Q(organizacion__activa=True)
    p = perfil(user)
    if coordinador(user):
        return qs.filter(publicas | Q(organizacion_id=p.organizacion_id))
    if p:
        internas = Q(organizacion_id=p.organizacion_id, organizacion__activa=True) & ~Q(estado=Actividad.Estado.BORRADOR) if p.organizacion_id else Q(pk__in=[])
        # Se mantiene acceso a actividades históricas en las que participó.
        return qs.filter(publicas | internas | Q(inscripciones__voluntario=p)).distinct()
    return qs.filter(publicas)
