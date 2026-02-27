"""
Test settings — overrides for running pytest with SQLite and no external services.
"""
from .settings import *  # noqa: F401,F403

# Ensure DEBUG-like behaviour so SecurityMiddleware doesn't redirect to HTTPS
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_HSTS_SECONDS = 0

# Use SQLite for fast, isolated test runs
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Disable Redis cache — use in-memory LocMemCache
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

# Use console email backend
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# Disable Celery during tests
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Speed up password hashing for tests
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

# Disable throttling during tests
REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = []  # noqa: F405
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {}  # noqa: F405

# Strip heavy middleware that depends on Redis / external services
MIDDLEWARE = [
    m for m in MIDDLEWARE  # noqa: F405
    if m not in (
        'core.middleware.RateLimitMiddleware',
        'core.middleware.UsageTrackingMiddleware',
        'tools.middleware.RequestOptimizationMiddleware',
        'tools.middleware.HealthCheckMiddleware',
    )
]

# Channels — use in-memory layer
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    }
}

# Static files — use simple storage for tests
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'

# Groq — force mock mode
GROQ_API_KEY = ''

# Faster tests: no log I/O
LOGGING = {
    'version': 1,
    'disable_existing_loggers': True,
    'handlers': {
        'null': {
            'class': 'logging.NullHandler',
        },
    },
    'root': {
        'handlers': ['null'],
        'level': 'CRITICAL',
    },
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
