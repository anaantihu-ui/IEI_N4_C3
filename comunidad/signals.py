"""Los grupos reservados reflejan el rol; no conceden roles por pertenencia manual."""
from contextvars import ContextVar
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connections
from django.db.models.signals import m2m_changed, post_delete, post_migrate, post_save
from django.dispatch import receiver
from .access import GRUPOS_SISTEMA, asegurar_grupos_sistema, sincronizar_grupo_usuario
from .models import Organizacion, Perfil


_sincronizando = ContextVar('sincronizando_grupos_comunidad', default=False)


def _sincronizar(user):
    if _sincronizando.get():
        return
    token = _sincronizando.set(True)
    try:
        sincronizar_grupo_usuario(user)
    finally:
        _sincronizando.reset(token)


@receiver(post_save, sender=Perfil)
@receiver(post_delete, sender=Perfil)
def al_cambiar_perfil(sender, instance, raw=False, **kwargs):
    if not raw and instance.usuario_id:
        user = get_user_model().objects.filter(pk=instance.usuario_id).first()
        if user:
            _sincronizar(user)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def al_guardar_usuario(sender, instance, raw=False, **kwargs):
    # Incluye desactivar cuentas y retirar privilegios de superusuario.
    if not raw:
        _sincronizar(instance)


@receiver(post_save, sender=Organizacion)
def al_cambiar_organizacion(sender, instance, raw=False, **kwargs):
    if not raw:
        for p in Perfil.objects.filter(organizacion=instance, rol=Perfil.Rol.COORDINADOR).select_related('usuario'):
            _sincronizar(p.usuario)


@receiver(m2m_changed, sender=get_user_model().groups.through)
def al_cambiar_pertenencia(sender, instance, action, reverse, pk_set, **kwargs):
    if _sincronizando.get():
        return
    if reverse:
        if instance.name not in GRUPOS_SISTEMA:
            return
        if action == 'pre_clear':
            instance._usuarios_antes_de_limpiar = list(instance.user_set.values_list('pk', flat=True))
            return
        ids = pk_set if pk_set is not None else getattr(instance, '_usuarios_antes_de_limpiar', [])
        users = get_user_model().objects.filter(pk__in=ids)
    else:
        users = [instance]
    if action in ['post_add', 'post_remove', 'post_clear']:
        for user in users:
            _sincronizar(user)


@receiver(post_migrate)
def preparar_grupos_existentes(sender, using='default', **kwargs):
    if sender.label != 'comunidad' or using != 'default':
        return
    if Perfil._meta.db_table not in connections[using].introspection.table_names():
        return
    asegurar_grupos_sistema()
    for user in get_user_model().objects.iterator():
        _sincronizar(user)
