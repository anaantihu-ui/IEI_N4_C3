from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from .api_docs import schema_view

urlpatterns = [
    path("web/", include("comunidad.web_urls")),
    path("", RedirectView.as_view(url="/web/", permanent=False)),
    path("api/", include("comunidad.urls")),
    path("api-auth/", include("rest_framework.urls")),
    path("admin/", admin.site.urls),
    path("swagger/", schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path("redoc/", schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    path("swagger.json", schema_view.without_ui(cache_timeout=0), {'format': '.json'}, name='schema-json'),
    path("swagger.yaml", schema_view.without_ui(cache_timeout=0), {'format': '.yaml'}, name='schema-yaml'),
]
