"""Configuración del proyecto Django IEI_N4_C3.

El .env publicado contiene solamente valores de EJEMPLO para la entrega.
Para utilizar claves reales en tu equipo, copia .env a .env.local y modifica
esa copia, que está excluida de Git; las variables del sistema tienen prioridad.
"""

from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from decouple import Config, RepositoryEnv

BASE_DIR = Path(__file__).resolve().parent.parent
PUBLIC_ENV_FILE = BASE_DIR / '.env'
PRIVATE_ENV_FILE = BASE_DIR / '.env.local'
ENV_FILE = PRIVATE_ENV_FILE if PRIVATE_ENV_FILE.exists() else PUBLIC_ENV_FILE

# Archivo privado local cuando existe; de lo contrario, plantilla pública.
config = Config(RepositoryEnv(str(ENV_FILE)))

SECRET_KEY = config('DJANGO_SECRET_KEY')
DEBUG = config('DJANGO_DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = [host.strip() for host in config(
    'DJANGO_ALLOWED_HOSTS', default='127.0.0.1,localhost'
).split(',') if host.strip()]
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in config(
    'DJANGO_CSRF_TRUSTED_ORIGINS', default=''
).split(',') if origin.strip()]
LOGIN_REDIRECT_URL = '/api/'

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'drf_yasg',
    'comunidad',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'drf.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'drf.wsgi.application'

# mysql: objetivo de la entrega. sqlite: alternativa aislada para las pruebas.
DB_ENGINE = config('DB_ENGINE', default='mysql').strip().lower()
if DB_ENGINE == 'mysql':
    # Esta entrega solo puede operar sobre su base; evita usar incidencias por error.
    if config('DB_NAME', default='voluntariados') != 'voluntariados':
        raise ImproperlyConfigured('DB_NAME debe ser voluntariados; no se permiten otras bases.')
    if config('DB_TEST_NAME', default='test_voluntariados') != 'test_voluntariados':
        raise ImproperlyConfigured('DB_TEST_NAME debe ser test_voluntariados.')
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': config('DB_NAME', default='voluntariados'),
            'USER': config('DB_USER', default='voluntariados_app'),
            'PASSWORD': config('DB_PASSWORD'),
            'HOST': config('DB_HOST', default='127.0.0.1'),
            'PORT': config('DB_PORT', default=3306, cast=int),
            'OPTIONS': {
                'charset': 'utf8mb4',
                'init_command': "SET sql_mode='STRICT_TRANS_TABLES', default_storage_engine='InnoDB'",
            },
            'TEST': {'NAME': config('DB_TEST_NAME', default='test_voluntariados')},
        }
    }
elif DB_ENGINE == 'sqlite':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    raise ValueError('DB_ENGINE debe ser mysql o sqlite')

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'es-cl'
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATICFILES_DIRS = [
    BASE_DIR / 'comunidad' / 'static',
]
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
    "DEFAULT_FILTER_BACKENDS": ["rest_framework.filters.SearchFilter", "rest_framework.filters.OrderingFilter"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.BasicAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
}

SWAGGER_SETTINGS = {
    'DEFAULT_AUTO_SCHEMA_CLASS': 'comunidad.schema.VoluntariadosAutoSchema',
    'USE_SESSION_AUTH': True,
    'LOGIN_URL': 'rest_framework:login',
    'LOGOUT_URL': 'rest_framework:logout',
    'SECURITY_DEFINITIONS': {'Basic': {'type': 'basic'}},
    'PERSIST_AUTH': False,
    'VALIDATOR_URL': None,
}
