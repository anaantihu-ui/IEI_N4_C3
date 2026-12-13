from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Group, Permission
from django.test import TestCase
from django.urls import reverse
from . import models as m
from .access import (GRUPOS_SISTEMA, GRUPO_ADMINISTRADORES, GRUPO_COORDINADORES,
                     GRUPO_VOLUNTARIOS, nombre_grupo_usuario)
from .signals import preparar_grupos_existentes
from .tests import fixtures


class GruposTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        fixtures(cls)

    def canonicos(self, user):
        return set(user.groups.filter(name__in=GRUPOS_SISTEMA).values_list('name', flat=True))

    def test_grupos_reflejan_roles_y_permisos(self):
        self.assertIsNone(nombre_grupo_usuario(AnonymousUser()))
        for user, group in [(self.admin, GRUPO_ADMINISTRADORES), (self.coord_user, GRUPO_COORDINADORES), (self.vol_user, GRUPO_VOLUNTARIOS)]:
            self.assertEqual(self.canonicos(user), {group})
        self.assertTrue(self.coord_user.has_perm('comunidad.add_actividad'))
        self.assertFalse(self.vol_user.has_perm('comunidad.add_actividad'))
        self.assertFalse(self.coord_user.has_perm('auth.change_group'))

    def test_cambio_de_rol_no_usa_perfil_cacheado(self):
        self.assertEqual(self.vol_user.perfil.rol, 'voluntario')
        self.vol.rol = 'coordinador'
        self.vol.save()
        self.assertEqual(self.canonicos(self.vol_user), {GRUPO_COORDINADORES})
        self.vol.rol = 'voluntario'
        self.vol.save()
        self.assertEqual(self.canonicos(self.vol_user), {GRUPO_VOLUNTARIOS})

    def test_retirar_superusuario_inactividad_y_borrar_perfil(self):
        self.admin.is_superuser = False
        self.admin.save()
        self.assertEqual(self.canonicos(self.admin), set())
        self.vol_user.is_active = False
        self.vol_user.save()
        self.assertEqual(self.canonicos(self.vol_user), set())
        self.vol_user.is_active = True
        self.vol_user.save()
        self.assertEqual(self.canonicos(self.vol_user), {GRUPO_VOLUNTARIOS})
        # El perfil de la fixture tiene inscripciones protegidas: usar uno sin historial.
        user = get_user_model().objects.create_user('sin_historial')
        profile = m.Perfil.objects.create(usuario=user, organizacion=self.org)
        self.assertEqual(self.canonicos(user), {GRUPO_VOLUNTARIOS})
        profile.delete()
        self.assertEqual(self.canonicos(user), set())

    def test_organizacion_inactiva_actualiza_coordinador(self):
        self.org.activa = False
        self.org.save()
        self.assertEqual(self.canonicos(self.coord_user), set())
        self.org.activa = True
        self.org.save()
        self.assertEqual(self.canonicos(self.coord_user), {GRUPO_COORDINADORES})

    def test_asignacion_manual_no_eleva_rol_y_conserva_grupos_personalizados(self):
        custom = Group.objects.create(name='Comité')
        self.vol_user.groups.set([custom, Group.objects.get(name=GRUPO_ADMINISTRADORES)])
        self.assertEqual(self.canonicos(self.vol_user), {GRUPO_VOLUNTARIOS})
        self.assertTrue(self.vol_user.groups.filter(pk=custom.pk).exists())
        self.vol_user.groups.clear()
        self.assertEqual(self.canonicos(self.vol_user), {GRUPO_VOLUNTARIOS})
        self.client.force_login(self.vol_user)
        self.assertEqual(self.client.post('/api/categorias/', {'nombre': 'Sin permiso'}).status_code, 403)

    def test_asignacion_inversa_y_limpieza_respetan_rol(self):
        admins = Group.objects.get(name=GRUPO_ADMINISTRADORES)
        admins.user_set.add(self.vol_user)
        self.assertEqual(self.canonicos(self.vol_user), {GRUPO_VOLUNTARIOS})
        voluntarios = Group.objects.get(name=GRUPO_VOLUNTARIOS)
        voluntarios.user_set.clear()
        self.assertEqual(self.canonicos(self.vol_user), {GRUPO_VOLUNTARIOS})

    def test_migrate_repara_grupos_de_cuentas_existentes_idempotentemente(self):
        # Simular cuentas previas a la instalación de las señales.
        through = self.vol_user.groups.through
        through.objects.filter(user_id=self.vol_user.pk).delete()
        for _ in range(2):
            preparar_grupos_existentes(apps.get_app_config('comunidad'))
        self.assertEqual(self.canonicos(self.vol_user), {GRUPO_VOLUNTARIOS})
        self.assertEqual(Group.objects.filter(name__in=GRUPOS_SISTEMA).count(), 3)

    def test_crud_grupos_personalizados_auditado(self):
        self.client.force_login(self.admin)
        perm = Permission.objects.get(content_type__app_label='comunidad', codename='view_actividad')
        data = {'name': 'Comité nuevo', 'permissions': [perm.pk], 'usuarios': [self.vol_user.pk]}
        response = self.client.post('/web/grupos/nuevo/', data)
        self.assertEqual(response.status_code, 302)
        group = Group.objects.get(name=data['name'])
        self.assertContains(self.client.get(response.url), data['name'])
        self.assertTrue(group.user_set.filter(pk=self.vol_user.pk).exists())
        data['name'] = 'Comité editado'
        self.assertEqual(self.client.post(f'/web/grupos/{group.pk}/editar/', data).status_code, 302)
        event = m.EventoAuditoria.objects.get(entidad='group', accion='modificar')
        self.assertEqual(event.anterior['name'], 'Comité nuevo')
        self.assertEqual(event.posterior['name'], 'Comité editado')
        self.assertEqual(self.client.get(f'/web/grupos/{group.pk}/eliminar/').status_code, 200)
        self.assertTrue(Group.objects.filter(pk=group.pk).exists())
        self.assertEqual(self.client.post(f'/web/grupos/{group.pk}/eliminar/').status_code, 302)
        self.assertFalse(Group.objects.filter(pk=group.pk).exists())
        self.assertEqual(m.EventoAuditoria.objects.filter(entidad='group').count(), 3)

    def test_grupos_reservados_no_se_renombran_ni_eliminan(self):
        self.client.force_login(self.admin)
        for name in GRUPOS_SISTEMA:
            group = Group.objects.get(name=name)
            permisos = list(group.permissions.values_list('pk', flat=True))
            usuarios = set(group.user_set.values_list('pk', flat=True))
            response = self.client.post(f'/web/grupos/{group.pk}/editar/', {
                'name': 'Otro', 'permissions': permisos, 'usuarios': [self.vol_user.pk],
            })
            self.assertEqual(response.status_code, 302)
            group.refresh_from_db()
            self.assertEqual(group.name, name)
            self.assertEqual(set(group.user_set.values_list('pk', flat=True)), usuarios)
            self.assertEqual(self.client.post(f'/web/grupos/{group.pk}/eliminar/').status_code, 404)
            self.assertContains(self.client.get(f'/web/grupos/{group.pk}/'), name)

    def test_grupos_restringidos_y_menu_por_rol(self):
        self.assertEqual(self.client.get('/web/grupos/').status_code, 302)
        for user in [self.coord_user, self.vol_user]:
            self.client.force_login(user)
            self.assertEqual(self.client.get('/web/grupos/').status_code, 403)
            self.assertEqual(self.client.post('/web/grupos/nuevo/', {'name': 'Ataque'}).status_code, 403)
            self.assertNotContains(self.client.get('/web/'), 'href="/web/grupos/"')
        self.assertNotContains(self.client.get('/web/'), 'href="/web/auditoria/"')
        self.client.force_login(self.admin)
        self.assertContains(self.client.get('/web/'), 'href="/web/grupos/"')

    def test_staff_sin_superusuario_no_accede_admin_global(self):
        self.coord_user.is_staff = True
        self.coord_user.save()
        self.client.force_login(self.coord_user)
        for path in ['/admin/comunidad/perfil/', '/admin/comunidad/eventoauditoria/', '/admin/auth/group/', '/admin/auth/user/']:
            self.assertEqual(self.client.get(path).status_code, 403)

    def test_auditoria_web_privada_inmutable_y_filtrada(self):
        own = m.EventoAuditoria.objects.create(organizacion_id=self.org.pk, entidad='actividad', objeto_id=self.activity.pk, accion='modificar', actor_nombre='Coordinador')
        other = m.EventoAuditoria.objects.create(organizacion_id=self.other_org.pk, entidad='actividad', objeto_id=9, accion='crear', actor_nombre='Otra persona')
        private = m.EventoAuditoria.objects.create(organizacion_id=self.org.pk, entidad='perfil', objeto_id=self.vol.pk, accion='crear', actor_nombre='Privado')
        self.client.force_login(self.coord_user)
        self.assertContains(self.client.get('/web/auditoria/'), 'Coordinador')
        self.assertEqual(self.client.get(f'/web/auditoria/{own.pk}/').status_code, 200)
        for event in [other, private]:
            self.assertEqual(self.client.get(f'/web/auditoria/{event.pk}/').status_code, 404)
        self.assertEqual(self.client.post(f'/web/auditoria/{own.pk}/', {}).status_code, 405)
        self.client.force_login(self.vol_user)
        self.assertEqual(self.client.get('/web/auditoria/').status_code, 403)

    def test_filtros_invalidos_devuelven_400_en_web(self):
        self.client.force_login(self.admin)
        for path in ['/web/actividades/?organizacion=abc', '/web/auditoria/?objeto_id=abc']:
            self.assertEqual(self.client.get(path).status_code, 400)
