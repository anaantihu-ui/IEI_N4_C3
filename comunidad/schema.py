"""Descripciones del contrato REST, sin ejecutar consultas de negocio."""
from drf_yasg import openapi
from drf_yasg.inspectors import SwaggerAutoSchema
from rest_framework import serializers
from .serializers import PerfilSerializer
from .access import METODOS_PERMISO, permiso_modelo


POLITICAS = {
    'organizacion': 'Consulta pública de organizaciones activas; escritura solo para administrador.',
    'categoria': 'Consulta pública; escritura solo para administrador.',
    'perfil': 'Administrador o titular. Solo el administrador crea/elimina cuentas. '
              'El titular no puede cambiar rol ni organización. password es obligatorio '
              'al crear, opcional al editar y nunca se devuelve.',
    'ubicacion': 'Administrador o coordinador de la misma organización.',
    'actividad': 'Consulta pública limitada a actividades visibles. Administrador o '
                 'coordinador de la organización para escribir. Se validan fechas, '
                 'cupos y transiciones de estado; cancelar conserva historial.',
    'inscripcion': 'Administrador, coordinador de la actividad o voluntario titular. '
                   'El voluntario puede omitir voluntario: se toma de su cuenta. '
                   'Se rechazan duplicados, sobrecupos e inscripciones fuera de plazo.',
    'asistencia': 'Administrador, coordinador o titular para consultar; escritura '
                 'solo para administrador/coordinador. Horas no negativas.',
    'recurso': 'Administrador o coordinador de la organización. El inventario no '
               'puede reducirse por debajo de las reservas simultáneas.',
    'asignacionrecurso': 'Administrador o coordinador de la organización. Se comprueba '
                         'disponibilidad del recurso durante el intervalo de la actividad.',
    'incidencia': 'El participante reporta y consulta sus incidencias; el coordinador '
                  'gestiona las de su organización. Se validan cambios de estado.',
    'eventoauditoria': 'Solo lectura. Administrador o coordinador de su organización '
                       '(sin historiales de perfiles). Generación automática al modificar datos.',
}

ACTIVIDAD_FILTROS = [
    openapi.Parameter('organizacion', openapi.IN_QUERY, type=openapi.TYPE_INTEGER, description='ID de organización.'),
    openapi.Parameter('categoria', openapi.IN_QUERY, type=openapi.TYPE_INTEGER, description='ID de categoría.'),
    openapi.Parameter('estado', openapi.IN_QUERY, type=openapi.TYPE_STRING, enum=['borrador', 'publicada', 'en_curso', 'finalizada', 'cancelada']),
    openapi.Parameter('desde', openapi.IN_QUERY, type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME, description='Inicio mínimo, ISO 8601.'),
    openapi.Parameter('hasta', openapi.IN_QUERY, type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME, description='Inicio máximo, ISO 8601.'),
]


class EstadoTotalSerializer(serializers.Serializer):
    estado = serializers.CharField()
    total = serializers.IntegerField()


class MesTotalSerializer(serializers.Serializer):
    mes = serializers.DateTimeField()
    total = serializers.IntegerField()


class IndicadoresSerializer(serializers.Serializer):
    actividades = serializers.IntegerField()
    actividades_por_estado = EstadoTotalSerializer(many=True)
    inscripciones = serializers.IntegerField()
    inscripciones_confirmadas = serializers.IntegerField()
    inscripciones_ultimos_30_dias = serializers.IntegerField()
    voluntarios_distintos = serializers.IntegerField()
    asistencias = serializers.IntegerField()
    horas_voluntariado = serializers.FloatField()
    ocupacion_porcentaje = serializers.FloatField()
    recursos_unidades_en_uso_ahora = serializers.IntegerField()
    recursos_unidades_totales = serializers.IntegerField()
    utilizacion_actual_porcentaje = serializers.FloatField()
    incidencias_pendientes = serializers.IntegerField()
    zona_horaria_tendencia = serializers.CharField(help_text='UTC para agrupar las inscripciones por mes.')
    inscripciones_por_mes = MesTotalSerializer(many=True)


class PerfilRespuestaSerializer(PerfilSerializer):
    """OpenAPI 2.0 no tiene writeOnly: separamos la respuesta sin contraseña."""
    class Meta(PerfilSerializer.Meta):
        fields = [field for field in PerfilSerializer.Meta.fields if field != 'password']


class PerfilCrearSerializer(PerfilSerializer):
    password = serializers.CharField(write_only=True, required=True, trim_whitespace=False)


class VoluntariadosAutoSchema(SwaggerAutoSchema):
    def get_request_serializer(self):
        serializer = super().get_request_serializer()
        if isinstance(serializer, PerfilSerializer) and self.method == 'POST':
            return PerfilCrearSerializer()
        if serializer is not None and self.method == 'PATCH':
            # Un PATCH acepta un subconjunto de campos. Una referencia separada
            # evita convertir también el esquema de PUT en opcional.
            base = type(serializer)
            meta = type('Meta', (base.Meta,), {'ref_name': base.__name__.removesuffix('Serializer') + 'Parcial'})
            partial = type(base.__name__ + 'Parcial', (base,), {'Meta': meta})(partial=True)
            for field in partial.fields.values():
                field.required = False
            return partial
        return serializer

    def get_default_response_serializer(self):
        serializer = super().get_default_response_serializer()
        if isinstance(serializer, PerfilSerializer):
            return PerfilRespuestaSerializer()
        return serializer

    def get_summary_and_description(self):
        summary, description = super().get_summary_and_description()
        model = self.view.get_serializer_class().Meta.model
        policy = POLITICAS.get(model._meta.model_name, '')
        operation = METODOS_PERMISO.get(self.method)
        required = f'Permiso de la cuenta autenticada: {permiso_modelo(model, operation)}. También se aplican las restricciones por perfil y organización.' if operation else ''
        if self.get_security() == []:
            required += ' La consulta sin sesión sigue siendo pública, limitada a los registros visibles.'
        return summary, '\n\n'.join(part for part in [description, policy, required] if part)

    def get_security(self):
        if (self.method == 'GET' and getattr(self.view, 'lectura_publica', False)
                and self.view.action != 'indicadores'):
            return []
        return super().get_security()

    def get_filter_parameters(self):
        parameters = super().get_filter_parameters()
        if self.view.action not in ['list', 'indicadores']:
            return parameters
        model = self.view.get_serializer_class().Meta.model
        if model._meta.model_name == 'actividad':
            parameters += ACTIVIDAD_FILTROS
        elif model._meta.model_name == 'eventoauditoria':
            parameters += [
                openapi.Parameter('entidad', openapi.IN_QUERY, type=openapi.TYPE_STRING),
                openapi.Parameter('accion', openapi.IN_QUERY, type=openapi.TYPE_STRING, enum=['crear', 'modificar', 'eliminar']),
                openapi.Parameter('objeto_id', openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
            ]
        return parameters

    def should_page(self):
        return self.view.action != 'indicadores' and super().should_page()

    def get_responses(self):
        responses = super().get_responses()
        detail = openapi.Schema(type=openapi.TYPE_OBJECT, properties={'detail': openapi.Schema(type=openapi.TYPE_STRING)})
        responses.setdefault('400', openapi.Response('Datos o filtros inválidos; errores por campo o non_field_errors.'))
        if self.get_security() != []:
            responses.setdefault('401', openapi.Response('Falta autenticación o las credenciales son inválidas.', detail))
        responses.setdefault('403', openapi.Response('La cuenta no tiene permiso o falta CSRF con sesión.', detail))
        if getattr(self.view, 'detail', False):
            responses.setdefault('404', openapi.Response('Registro inexistente o fuera del ámbito visible.', detail))
        if self.method == 'DELETE':
            responses.setdefault('409', openapi.Response('Hay relaciones protegidas: conserva el historial.', detail))
        return responses
