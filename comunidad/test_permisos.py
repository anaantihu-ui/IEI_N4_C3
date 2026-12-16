"""Permisos efectivos, además del ámbito del perfil, por sesión y por API."""
from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.sessions.models import Session
from django.test import Client, TestCase
from rest_framework.test import APIClient
from . import models as m
from .access import asegurar_grupos_sistema
from .signals import preparar_grupos_existentes
from .tests import fixtures, PASSWORD


class PermisosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        fixtures(cls)

    def setUp(self):
        self.group = Group.objects.get(name='Coordinadores')
        self.web = Client()
        self.web.force_login(self.coord_user)
        self.api = APIClient()
        self.api.force_login(self.coord_user)
        self.client.force_login(self.admin)
        self.payload = {'organizacion': self.org.pk, 'nombre': 'Material autorizado',
                        'cantidad_total': 3, 'descripcion': 'Prueba'}

    def perm(self, codename):
        return Permission.objects.get(content_type__app_label='comunidad', codename=codename)

    def revoke(self, codename):
        permission = self.perm(codename)
        self.group.permissions.remove(permission)
        return permission

    def test_retirar_y_reponer_add_desde_web_cambia_acceso_sin_reiniciar_sesion(self):
        permission = self.perm('add_recurso')
        all_permissions = list(self.group.permissions.values_list('pk', flat=True))
        url = f'/web/grupos/{self.group.pk}/editar/'
        response = self.client.post(url, {'permissions': [p for p in all_permissions if p != permission.pk]})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(get_user_model().objects.get(pk=self.coord_user.pk).has_perm('comunidad.add_recurso'))
        count = m.Recurso.objects.count()
        self.assertEqual(self.web.get('/web/recursos/nuevo/').status_code, 403)
        self.assertEqual(self.web.post('/web/recursos/nuevo/', self.payload).status_code, 403)
        self.assertEqual(self.api.post('/api/recursos/', self.payload, format='json').status_code, 403)
        self.assertEqual(m.Recurso.objects.count(), count)
        self.assertFalse(m.EventoAuditoria.objects.filter(entidad='recurso').exists())
        self.assertNotContains(self.web.get('/web/recursos/'), 'href="/web/recursos/nuevo/"')
        event = m.EventoAuditoria.objects.get(entidad='group', accion='modificar')
        self.assertIn('add_recurso', event.anterior['permissions'])
        self.assertNotIn('add_recurso', event.posterior['permissions'])
        self.assertEqual(self.client.post(url, {'permissions': all_permissions}).status_code, 302)
        self.assertEqual(self.web.get('/web/recursos/nuevo/').status_code, 200)
        self.assertEqual(self.web.post('/web/recursos/nuevo/', self.payload).status_code, 302)
        self.payload['nombre'] = 'Material API autorizado'
        self.assertEqual(self.api.post('/api/recursos/', self.payload, format='json').status_code, 201)

    def test_view_controla_listado_detalle_y_menu(self):
        permission = self.revoke('view_recurso')
        for url in ['/web/recursos/', f'/web/recursos/{self.resource.pk}/']:
            self.assertEqual(self.web.get(url).status_code, 403)
        for url in ['/api/recursos/', f'/api/recursos/{self.resource.pk}/']:
            self.assertEqual(self.api.get(url).status_code, 403)
        self.assertNotContains(self.web.get('/web/'), 'href="/web/recursos/"')
        self.group.permissions.add(permission)
        self.assertEqual(self.web.get('/web/recursos/').status_code, 200)
        self.assertEqual(self.api.get(f'/api/recursos/{self.resource.pk}/').status_code, 200)

    def test_change_controla_post_web_put_patch_y_botones(self):
        permission = self.revoke('change_recurso')
        web_url = f'/web/recursos/{self.resource.pk}/editar/'
        api_url = f'/api/recursos/{self.resource.pk}/'
        original = self.resource.nombre
        for response in [self.web.get(web_url), self.web.post(web_url, self.payload),
                         self.api.put(api_url, self.payload, format='json'),
                         self.api.patch(api_url, {'nombre': 'Sin permiso'}, format='json')]:
            self.assertEqual(response.status_code, 403)
        self.resource.refresh_from_db()
        self.assertEqual(self.resource.nombre, original)
        self.assertFalse(m.EventoAuditoria.objects.filter(entidad='recurso').exists())
        self.assertNotContains(self.web.get(f'/web/recursos/{self.resource.pk}/'), f'href="{web_url}"')
        self.group.permissions.add(permission)
        self.assertEqual(self.web.post(web_url, self.payload).status_code, 302)
        self.assertEqual(self.api.put(api_url, self.payload, format='json').status_code, 200)
        self.assertEqual(self.api.patch(api_url, {'nombre': 'Con permiso'}, format='json').status_code, 200)
        self.resource.refresh_from_db()
        self.assertEqual(self.resource.nombre, 'Con permiso')

    def test_delete_controla_confirmacion_post_y_delete_api(self):
        permission = self.revoke('delete_recurso')
        web_url = f'/web/recursos/{self.resource.pk}/eliminar/'
        api_url = f'/api/recursos/{self.resource.pk}/'
        for response in [self.web.get(web_url), self.web.post(web_url), self.api.delete(api_url)]:
            self.assertEqual(response.status_code, 403)
        self.assertTrue(m.Recurso.objects.filter(pk=self.resource.pk).exists())
        self.assertFalse(m.EventoAuditoria.objects.filter(entidad='recurso').exists())
        self.group.permissions.add(permission)
        self.assertEqual(self.web.get(web_url).status_code, 200)
        self.assertEqual(self.web.post(web_url).status_code, 302)
        other = m.Recurso.objects.create(organizacion=self.org, nombre='Borrar API', cantidad_total=1)
        self.assertEqual(self.api.delete(f'/api/recursos/{other.pk}/').status_code, 204)
        self.assertFalse(m.Recurso.objects.filter(pk__in=[self.resource.pk, other.pk]).exists())

    def test_permiso_directo_y_grupos_personalizados_se_suman(self):
        permission = self.revoke('add_recurso')
        self.coord_user.user_permissions.add(permission)
        self.assertEqual(self.web.get('/web/recursos/nuevo/').status_code, 200)
        self.coord_user.user_permissions.remove(permission)
        custom = Group.objects.create(name='Apoyo recursos')
        custom.permissions.add(permission)
        self.coord_user.groups.add(custom)
        self.assertEqual(self.api.post('/api/recursos/', self.payload, format='json').status_code, 201)
        self.coord_user.groups.remove(custom)
        self.assertEqual(self.web.get('/web/recursos/nuevo/').status_code, 403)

    def test_grupo_personalizado_se_administra_y_habilita_usuario_desde_web(self):
        permission = self.revoke('add_recurso')
        response = self.client.post('/web/grupos/nuevo/', {
            'name': 'Equipo de materiales', 'permissions': [permission.pk], 'usuarios': [self.coord_user.pk],
        })
        self.assertEqual(response.status_code, 302)
        group = Group.objects.get(name='Equipo de materiales')
        self.assertEqual(self.web.get('/web/recursos/nuevo/').status_code, 200)
        self.assertEqual(self.client.post(f'/web/grupos/{group.pk}/editar/', {
            'name': group.name, 'permissions': [permission.pk], 'usuarios': [],
        }).status_code, 302)
        self.assertEqual(self.web.get('/web/recursos/nuevo/').status_code, 403)

    def test_permiso_no_permite_operar_en_otra_organizacion(self):
        foreign = m.Recurso.objects.create(organizacion=self.other_org, nombre='Ajeno', cantidad_total=1)
        self.assertEqual(self.web.get(f'/web/recursos/{foreign.pk}/editar/').status_code, 404)
        self.assertEqual(self.api.patch(f'/api/recursos/{foreign.pk}/', {'nombre': 'Ataque'}, format='json').status_code, 404)
        self.payload['organizacion'] = self.other_org.pk
        self.assertEqual(self.api.post('/api/recursos/', self.payload, format='json').status_code, 403)
        foreign.refresh_from_db()
        self.assertEqual(foreign.nombre, 'Ajeno')

    def test_coordinador_edita_solo_su_perfil_y_puede_perder_ese_permiso(self):
        url = f'/api/perfiles/{self.coord.pk}/'
        self.assertEqual(self.api.patch(url, {'telefono': '123'}, format='json').status_code, 200)
        self.assertEqual(self.api.patch(f'/api/perfiles/{self.vol.pk}/', {'telefono': 'Ajeno'}, format='json').status_code, 404)
        self.revoke('change_perfil')
        self.assertEqual(self.api.patch(url, {'telefono': '456'}, format='json').status_code, 403)
        self.assertEqual(self.web.get(f'/web/perfiles/{self.coord.pk}/editar/').status_code, 403)
        self.coord.refresh_from_db()
        self.assertEqual(self.coord.telefono, '123')

    def test_conceder_permisos_no_eleva_rol_ni_admin_global(self):
        self.vol_user.user_permissions.add(self.perm('add_recurso'), self.perm('add_categoria'), self.perm('view_eventoauditoria'))
        self.web.force_login(self.vol_user)
        self.api.force_login(self.vol_user)
        self.assertEqual(self.web.get('/web/recursos/nuevo/').status_code, 403)
        self.assertEqual(self.api.post('/api/recursos/', self.payload, format='json').status_code, 403)
        self.assertEqual(self.api.post('/api/categorias/', {'nombre': 'Escalada'}, format='json').status_code, 403)
        self.assertEqual(self.api.get('/api/auditoria/').status_code, 403)
        self.vol_user.user_permissions.add(Permission.objects.get(content_type__app_label='auth', codename='change_group'))
        self.assertEqual(self.web.get(f'/web/grupos/{self.group.pk}/editar/').status_code, 403)

    def test_migrate_login_y_cambio_de_perfil_no_reponen_permisos_revocados(self):
        permission = self.revoke('add_recurso')
        for _ in range(2):
            asegurar_grupos_sistema()
            preparar_grupos_existentes(apps.get_app_config('comunidad'))
        self.coord.telefono = '999'
        self.coord.save()
        self.web.logout()
        self.assertTrue(self.web.login(username=self.coord_user.username, password=PASSWORD))
        self.assertFalse(self.group.permissions.filter(pk=permission.pk).exists())
        self.assertEqual(self.web.get('/web/recursos/nuevo/').status_code, 403)

    def test_auditoria_requiere_view_y_sigue_inmutable(self):
        permission = self.revoke('view_eventoauditoria')
        self.assertEqual(self.web.get('/web/auditoria/').status_code, 403)
        self.assertEqual(self.api.get('/api/auditoria/').status_code, 403)
        self.group.permissions.add(permission)
        self.assertEqual(self.web.get('/web/auditoria/').status_code, 200)
        self.assertEqual(self.api.get('/api/auditoria/').status_code, 200)
        self.assertEqual(self.client.post('/api/auditoria/', {}, content_type='application/json').status_code, 405)

    def test_lectura_publica_indicadores_y_documentacion(self):
        self.revoke('view_actividad')
        self.assertEqual(self.api.get('/api/actividades/').status_code, 403)
        self.assertEqual(self.api.get('/api/actividades/indicadores/').status_code, 403)
        anonymous = Client()
        self.assertEqual(anonymous.get('/api/actividades/').status_code, 200)
        self.assertEqual(anonymous.get('/api/actividades/indicadores/').status_code, 401)
        self.assertEqual(anonymous.get('/api/recursos/').status_code, 401)
        self.assertEqual(anonymous.get('/web/recursos/').status_code, 302)
        self.assertEqual(self.web.get('/swagger/').status_code, 200)
        self.assertEqual(self.web.get('/redoc/').status_code, 200)

    def test_login_rota_sesion_y_logout_invalida_acceso_con_csrf(self):
        client = Client(enforce_csrf_checks=True)
        previous = client.session.session_key
        client.get('/web/ingresar/')
        token = client.cookies['csrftoken'].value
        response = client.post('/web/ingresar/', {'username': 'coord', 'password': PASSWORD}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 302)
        current = client.session.session_key
        self.assertNotEqual(previous, current)
        self.assertFalse(Session.objects.filter(session_key=previous).exists())
        self.assertEqual(client.get('/web/recursos/').status_code, 200)
        self.assertEqual(client.get('/web/salir/').status_code, 405)
        self.assertEqual(client.post('/web/salir/').status_code, 403)
        token = client.cookies['csrftoken'].value
        self.assertEqual(client.post('/web/salir/', HTTP_X_CSRFTOKEN=token).status_code, 302)
        self.assertFalse(Session.objects.filter(session_key=current).exists())
        self.assertEqual(client.get('/web/recursos/').status_code, 302)
        self.assertEqual(client.get('/api/recursos/').status_code, 401)

    def test_login_rechaza_clave_incorrecta_y_usuario_inactivo(self):
        client = Client()
        response = client.post('/web/ingresar/', {'username': 'coord', 'password': 'Incorrecta'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', client.session)
        self.coord_user.is_active = False
        self.coord_user.save()
        self.assertFalse(client.login(username='coord', password=PASSWORD))
        self.assertEqual(client.get('/web/recursos/').status_code, 302)

    def test_edicion_de_permisos_exige_csrf_y_no_es_accesible_a_coordinador(self):
        url = f'/web/grupos/{self.group.pk}/editar/'
        admin = Client(enforce_csrf_checks=True)
        admin.force_login(self.admin)
        before = set(self.group.permissions.values_list('pk', flat=True))
        self.assertEqual(admin.post(url, {'permissions': []}).status_code, 403)
        self.assertEqual(self.web.post(url, {'permissions': []}).status_code, 403)
        self.assertEqual(set(self.group.permissions.values_list('pk', flat=True)), before)
