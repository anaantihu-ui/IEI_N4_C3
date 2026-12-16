"""Contrato documentado y permisos: el esquema no necesita datos del dominio."""
from django.test import SimpleTestCase, TestCase, Client
from swagger_spec_validator.validator20 import validate_spec
from .tests import fixtures


class SchemaTests(SimpleTestCase):
    def schema(self):
        # SimpleTestCase prohíbe consultas: la documentación anónima debe funcionar
        # incluso antes de configurar la base de datos del estudiante.
        with self.assertNoLogs('drf_yasg', level='WARNING'):
            response = self.client.get('/swagger.json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        validate_spec(data)
        return data

    def test_swagger_and_redoc_render(self):
        self.assertContains(self.client.get('/swagger/'), 'swagger-ui')
        self.assertContains(self.client.get('/redoc/'), 'redoc')

    def test_schema_documents_all_crud_and_read_only_audit(self):
        data = self.schema()
        self.assertEqual(data['swagger'], '2.0')
        self.assertEqual(data['basePath'], '/api')
        resources = ['organizaciones', 'perfiles', 'categorias', 'ubicaciones',
                     'actividades', 'inscripciones', 'asistencias', 'recursos',
                     'asignaciones', 'incidencias']
        for resource in resources:
            with self.subTest(resource=resource):
                paths = data['paths']
                self.assertTrue({'get', 'post'} <= paths[f'/{resource}/'].keys())
                self.assertTrue({'get', 'put', 'patch', 'delete'} <= paths[f'/{resource}/{{id}}/'].keys())
        for path in ['/auditoria/', '/auditoria/{id}/']:
            self.assertEqual(set(data['paths'][path]) - {'parameters'}, {'get'})
        self.assertFalse(any('/web/' in path or '/admin/' in path for path in data['paths']))

    def test_filters_indicators_and_business_errors(self):
        data = self.schema()
        paths = data['paths']
        for path in ['/actividades/', '/actividades/indicadores/']:
            names = {p['name'] for p in paths[path]['get']['parameters']}
            self.assertTrue({'organizacion', 'categoria', 'estado', 'desde', 'hasta', 'search'} <= names)
        operation = paths['/actividades/indicadores/']['get']
        response = operation['responses']['200']['schema']
        self.assertEqual(response['$ref'], '#/definitions/Indicadores')
        self.assertIn('inscripciones_por_mes', data['definitions']['Indicadores']['properties'])
        self.assertEqual(data['definitions']['Actividad']['properties']['cupos_disponibles']['type'], 'integer')
        self.assertIn('400', paths['/inscripciones/']['post']['responses'])
        self.assertIn('409', paths['/actividades/{id}/']['delete']['responses'])
        self.assertIn('comunidad.add_recurso', paths['/recursos/']['post']['description'])
        self.assertIn('comunidad.change_recurso', paths['/recursos/{id}/']['patch']['description'])
        audit_params = {p['name'] for p in paths['/auditoria/']['get']['parameters']}
        self.assertTrue({'entidad', 'accion', 'objeto_id'} <= audit_params)

    def test_public_docs_do_not_allow_private_api_access(self):
        data = self.schema()
        self.assertEqual(data['paths']['/actividades/']['get']['security'], [])
        self.assertNotEqual(data['paths']['/actividades/indicadores/']['get'].get('security', data.get('security')), [])
        self.assertEqual(data['securityDefinitions']['Basic']['type'], 'basic')
        self.assertEqual(self.client.get('/api/perfiles/').status_code, 401)
        self.assertEqual(self.client.post('/api/categorias/', {'nombre': 'Sin permiso'}).status_code, 401)

    def test_password_is_input_only_and_patch_fields_are_optional(self):
        data = self.schema()
        definitions = data['definitions']
        self.assertNotIn('password', definitions['PerfilRespuesta']['properties'])
        self.assertIn('password', definitions['PerfilCrear']['required'])
        post = data['paths']['/perfiles/']['post']
        self.assertEqual(post['responses']['201']['schema']['$ref'], '#/definitions/PerfilRespuesta')
        patch = data['paths']['/actividades/{id}/']['patch']
        body = next(p for p in patch['parameters'] if p['in'] == 'body')
        definition = definitions[body['schema']['$ref'].split('/')[-1]]
        self.assertFalse(definition.get('required'))


class AuthenticatedSchemaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        fixtures(cls)

    def test_schema_contains_contract_not_private_records(self):
        for user in [self.admin, self.coord_user, self.vol_user]:
            with self.subTest(user=user.username):
                self.client.force_login(user)
                with self.assertNoLogs('drf_yasg', level='WARNING'):
                    response = self.client.get('/swagger.json')
                self.assertEqual(response.status_code, 200)
                validate_spec(response.json())
                self.assertNotContains(response, self.org.nombre)
                self.assertNotContains(response, self.activity.titulo)
                self.assertIn('/auditoria/', response.json()['paths'])

    def test_swagger_session_supplies_csrf_for_authorized_writes(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.get('/swagger/').status_code, 200)
        token = client.cookies['csrftoken'].value
        payload = {'nombre': 'Categoría de prueba Swagger'}
        self.assertEqual(client.post('/api/categorias/', payload, content_type='application/json').status_code, 403)
        response = client.post('/api/categorias/', payload, content_type='application/json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 201)
        detail = f"/api/categorias/{response.json()['id']}/"
        self.assertEqual(client.get(detail).json()['nombre'], payload['nombre'])
        self.assertEqual(client.delete(detail, HTTP_X_CSRFTOKEN=token).status_code, 204)
        self.assertEqual(client.get(detail).status_code, 404)
