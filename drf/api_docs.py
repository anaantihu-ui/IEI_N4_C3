"""Documentación pública del contrato; los datos conservan sus permisos."""
from django.urls import include, path
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework.permissions import AllowAny


schema_view = get_schema_view(
    openapi.Info(
        title='Plataforma de Voluntariados y Actividades Comunitarias',
        default_version='v1',
        description=(
            'API REST para organizaciones, personas, actividades, inscripciones, '
            'asistencia y recursos. Las cuentas autenticadas necesitan el permiso Django '
            'view/add/change/delete correspondiente, además del perfil y organización autorizados. '
            'La lectura pública sin sesión se limita a los catálogos y actividades visibles. '
            'Usa Authorize con una cuenta Django (Basic Auth en la demostración local), '
            'o inicia sesión y envía el token CSRF en operaciones de escritura. '
            'Las fechas usan ISO 8601; las listas se paginan de 50 en 50. '
            'Una eliminación puede rechazarse para conservar el historial. '
            'Esta documentación describe operaciones; no concede acceso a los datos.'
        ),
    ),
    # Solo se documenta el Router REST, no el admin ni las vistas HTML.
    patterns=[path('api/', include('comunidad.urls'))],
    public=True,
    permission_classes=[AllowAny],
)
