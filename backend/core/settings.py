"""
Django settings for core project.
"""

from pathlib import Path
import os
import sys
from datetime import timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-dev-only-key-change-in-production')
if not os.getenv('SECRET_KEY') and os.getenv('DJANGO_ENV') == 'production':
    raise ValueError('SECRET_KEY environment variable must be set in production!')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv('DEBUG', 'False') == 'True'

ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1,testserver').split(',')

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third party apps
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',
    'channels',
    'storages',
    'django_prometheus',

    # Local apps
    'accounts',
    'tools',
    'payments',
    'api',
    'research',
    'rewards',
    'community',
    'agents.apps.AgentsConfig',
    'solutions',
]

MIDDLEWARE = [
    # Must be the FIRST middleware so it times the full request.
    'django_prometheus.middleware.PrometheusBeforeMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'core.middleware.AdminIPAllowlistMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'core.middleware.SecurityHeadersMiddleware',
    'core.middleware.RequestIDMiddleware',
    'core.middleware.RateLimitMiddleware',
    'core.middleware.UsageTrackingMiddleware',
    'core.middleware.APILoggingMiddleware',
    # Custom middleware for scaling
    'tools.middleware.RequestOptimizationMiddleware',
    'tools.middleware.HealthCheckMiddleware',
    # Must be the LAST middleware so it captures the final response/status.
    'django_prometheus.middleware.PrometheusAfterMiddleware',
]

# Metrics endpoint auth: Alloy scrapes /metrics with this bearer token. When
# unset in production the endpoint is denied (never exposed publicly by accident).
METRICS_TOKEN = os.getenv('METRICS_TOKEN', '')

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'
ASGI_APPLICATION = 'core.asgi.application'

# Database
# Prefer DATABASE_URL (used by Render/Heroku-style hosts); fall back to
# discrete DB_* variables for local/Docker development.
DATABASE_URL = os.getenv('DATABASE_URL', '')
if DATABASE_URL:
    import dj_database_url
    DATABASES = {
        'default': dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            ssl_require=os.getenv('DB_SSL_REQUIRE', 'True') == 'True',
        )
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('DB_NAME', 'ai_writing_platform'),
            'USER': os.getenv('DB_USER', 'postgres'),
            'PASSWORD': os.getenv('DB_PASSWORD', 'postgres'),
            'HOST': os.getenv('DB_HOST', 'localhost'),
            'PORT': os.getenv('DB_PORT', '5432'),
            'CONN_MAX_AGE': int(os.getenv('CONN_MAX_AGE', '600')),
            'CONN_HEALTH_CHECKS': True,
        }
    }

# Redis URL — single source of truth for cache, channels, celery, services
REDIS_URL = os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/1')

# Cache
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': REDIS_URL,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            'SOCKET_CONNECT_TIMEOUT': 5,
            'SOCKET_TIMEOUT': 5,
            'IGNORE_EXCEPTIONS': True,
        }
    }
}

# Database connection pooling — keep persistent connections for 10 minutes.
# (CONN_MAX_AGE / CONN_HEALTH_CHECKS also set in DATABASES['default'] above; this
# re-asserts them here for clarity and to keep settings grouped by concern.)
CONN_MAX_AGE = int(os.getenv('CONN_MAX_AGE', '600'))
DATABASES['default']['CONN_MAX_AGE'] = CONN_MAX_AGE
DATABASES['default']['CONN_HEALTH_CHECKS'] = True

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 8,
        }
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
# NOTE: storage backends are configured via the STORAGES dict lower down.
# DEFAULT_FILE_STORAGE / STATICFILES_STORAGE were removed in Django 5.1.

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Community rich media (used below for upload limits)
COMMUNITY_MODERATION_NEW_POSTS = (
    os.getenv('COMMUNITY_MODERATION_NEW_POSTS', 'False').lower() == 'true'
)
COMMUNITY_MAX_ATTACHMENTS_PER_POST = int(
    os.getenv('COMMUNITY_MAX_ATTACHMENTS_PER_POST', '6')
)
COMMUNITY_MAX_IMAGES_PER_POST = int(os.getenv('COMMUNITY_MAX_IMAGES_PER_POST', '4'))
COMMUNITY_MAX_VIDEOS_PER_POST = int(os.getenv('COMMUNITY_MAX_VIDEOS_PER_POST', '1'))
COMMUNITY_MAX_IMAGE_BYTES = int(
    os.getenv('COMMUNITY_MAX_IMAGE_BYTES', str(10 * 1024 * 1024))
)
COMMUNITY_MAX_VIDEO_BYTES = int(
    os.getenv('COMMUNITY_MAX_VIDEO_BYTES', str(100 * 1024 * 1024))
)
COMMUNITY_THUMBNAIL_MAX = int(os.getenv('COMMUNITY_THUMBNAIL_MAX', '640'))
COMMUNITY_POST_LIST_CACHE_TTL = int(os.getenv('COMMUNITY_POST_LIST_CACHE_TTL', '45'))

# File upload settings (large enough for community video uploads)
FILE_UPLOAD_MAX_MEMORY_SIZE = min(
    COMMUNITY_MAX_VIDEO_BYTES, 2621440
)  # stream big files to disk via temp
DATA_UPLOAD_MAX_MEMORY_SIZE = COMMUNITY_MAX_VIDEO_BYTES + (4 * 1024 * 1024)

# Allowed video formats
ALLOWED_VIDEO_EXTENSIONS = ['.mp4', '.mov', '.avi', '.mkv', '.webm', '.m4v', '.flv', '.wmv', '.mpg', '.mpeg']
MAX_VIDEO_SIZE = 50 * 1024 * 1024  # 50MB

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# REST Framework configuration
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        # JWT + session revocation via the user's token_version.
        'accounts.authentication.VersionedJWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle'
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '1000/hour',  # Raised so background/anon browsing during cold
                              # starts doesn't starve the shared anon bucket.
        'user': '2000/hour',  # Increased from 1000
        'public_tools': '5/day',  # Anonymous tool usage limit
        'community_upload': '120/hour',
        # Auth endpoints get their OWN buckets (via ScopedRateThrottle on the
        # views) so login/register are isolated from the global anon bucket —
        # otherwise invisible background requests could trip a false 429 on
        # sign-in. Still tight enough to bound brute-force / mass-signup abuse.
        'login': '30/min',
        'mfa': '10/min',
        'register': '15/min',
        # Agentic surface — generous for Pro, tight for free.
        'agent_chat': '120/hour',
        'agent_workflow': '40/hour',
    }
}

# JWT Settings
SIMPLE_JWT = {
    # Short-lived: the SPA keeps it in memory and silently refreshes via the
    # httpOnly refresh cookie.
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=int(os.getenv('JWT_ACCESS_MINUTES', '15'))),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'VERIFYING_KEY': None,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
}

# ─── Auth cookies, RBAC and two-factor ────────────────────────────────────
# Refresh token lives in an httpOnly cookie scoped to /api/auth/. In production
# the SPA reaches the API through a same-site proxy (Vercel rewrite of /api/*),
# so SameSite=Lax works in every browser, including Safari.
AUTH_REFRESH_COOKIE_NAME = 'mt_refresh'
AUTH_REFRESH_COOKIE_PATH = '/api/auth/'
AUTH_REFRESH_COOKIE_SECURE = os.getenv('AUTH_REFRESH_COOKIE_SECURE', str(not DEBUG)).lower() == 'true'
AUTH_REFRESH_COOKIE_SAMESITE = os.getenv('AUTH_REFRESH_COOKIE_SAMESITE', 'Lax')
# Lets clients still holding a localStorage refresh token migrate to the
# cookie once. Turn off after the migration window.
AUTH_ALLOW_BODY_REFRESH = os.getenv('AUTH_ALLOW_BODY_REFRESH', 'True').lower() == 'true'

# Staff (anyone with a role) must use 2FA before privileged actions work.
RBAC_REQUIRE_MFA = os.getenv('RBAC_REQUIRE_MFA', 'True').lower() == 'true'
MFA_ENCRYPTION_KEY = os.getenv('MFA_ENCRYPTION_KEY', '')
MFA_MAX_FAILURES = int(os.getenv('MFA_MAX_FAILURES', '5'))
MFA_LOCKOUT_SECONDS = int(os.getenv('MFA_LOCKOUT_SECONDS', '900'))
MFA_LOGIN_TOKEN_MAX_AGE = int(os.getenv('MFA_LOGIN_TOKEN_MAX_AGE', '300'))

# Django admin hardening: a non-default path and an optional IP allow-list
# (comma-separated IPs/CIDRs; empty = no restriction).
ADMIN_URL = os.getenv('ADMIN_URL', 'admin/').strip('/') + '/'
ADMIN_ALLOWED_IPS = [ip.strip() for ip in os.getenv('ADMIN_ALLOWED_IPS', '').split(',') if ip.strip()]

# CORS settings
CORS_ALLOW_ALL_ORIGINS = os.getenv('CORS_ALLOW_ALL_ORIGINS', 'False') == 'True'
CORS_ALLOWED_ORIGINS = os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:3000,http://127.0.0.1:3000').split(',')
CORS_ALLOW_CREDENTIALS = True

# Celery Configuration
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0'))
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0'))
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_ENABLE_UTC = True
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_TASK_TIME_LIMIT = 300
CELERY_TASK_SOFT_TIME_LIMIT = 240
CELERY_RESULT_EXPIRES = 86400

# When no dedicated Celery worker is running (e.g. free-tier deployment),
# run tasks synchronously inside the web process so email verification,
# password reset and research tasks still execute.
CELERY_TASK_ALWAYS_EAGER = os.getenv('CELERY_TASK_ALWAYS_EAGER', 'False').lower() == 'true'
CELERY_TASK_EAGER_PROPAGATES = False

# Channels
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            "hosts": [os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0')],
        },
    },
}

# Email Configuration (Resend preferred; SendGrid kept as a fallback option)
RESEND_API_KEY = os.getenv('RESEND_API_KEY', '')
if RESEND_API_KEY:
    EMAIL_BACKEND = 'core.email_backends.ResendEmailBackend'
elif os.getenv('SENDGRID_API_KEY'):
    EMAIL_BACKEND = 'sendgrid_backend.SendgridBackend'
    SENDGRID_API_KEY = os.getenv('SENDGRID_API_KEY', '')
    SENDGRID_SANDBOX_MODE_IN_DEBUG = False
else:
    # Fallback to console backend for development
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'noreply@montlify.com')
CONTACT_FORM_EMAIL = os.getenv('CONTACT_FORM_EMAIL', os.getenv('DEFAULT_FROM_EMAIL', 'noreply@montlify.com'))
API_CONTACT_EMAIL = os.getenv('API_CONTACT_EMAIL', os.getenv('DEFAULT_FROM_EMAIL', 'noreply@montlify.com'))

# Shared secret for /api/internal/cron/<group>/ (GitHub Actions scheduler). Empty = disabled.
CRON_SECRET = os.getenv('CRON_SECRET', '')
# Days of ToolUsage history kept by the daily cleanup job. 0 = keep forever.
TOOL_USAGE_RETENTION_DAYS = int(os.getenv('TOOL_USAGE_RETENTION_DAYS', '0'))

# Frontend URL for email links (verification, password reset, etc.)
FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:3000')

# Public site URL for sitemaps and canonical links
SITE_URL = os.getenv('SITE_URL', 'https://montlify.com')

# Google OAuth
GOOGLE_OAUTH_CLIENT_ID = os.getenv('GOOGLE_OAUTH_CLIENT_ID', '')

# Polar Configuration
POLAR_ACCESS_TOKEN = os.getenv('POLAR_ACCESS_TOKEN', '')
POLAR_WEBHOOK_SECRET = os.getenv('POLAR_WEBHOOK_SECRET', '')
POLAR_CUSTOMER_PORTAL_URL = os.getenv('POLAR_CUSTOMER_PORTAL_URL', 'https://polar.sh/portal')
POLAR_PRO_MONTHLY_PRODUCT_ID = os.getenv('POLAR_PRO_MONTHLY_PRODUCT_ID', '')

# Groq API Configuration with multiple keys support
GROQ_API_KEY = os.getenv('GROQ_API_KEY', '')
GROQ_MODEL = os.getenv('GROQ_MODEL', 'openai/gpt-oss-120b')

# Additional API keys for load balancing
for i in range(1, 11):  # Support up to 10 additional keys
    key_name = f'GROQ_API_KEY_{i}'
    key_value = os.getenv(key_name, '')
    if key_value:
        setattr(sys.modules[__name__], key_name, key_value)

# AI Service Configuration
USE_ASYNC_AI = os.getenv('USE_ASYNC_AI', 'True').lower() == 'true'
AI_CACHE_TTL = int(os.getenv('AI_CACHE_TTL', 86400))  # 24 hours default
AI_MAX_RETRIES = int(os.getenv('AI_MAX_RETRIES', 3))
AI_TIMEOUT = int(os.getenv('AI_TIMEOUT', 30))  # 30 seconds default

# ─── Agents (multi-provider LLM + planner/executor) ────────────────────────
# The "agents" app exposes a tool-calling planner that can run any registered
# AgentTool. Provider choice is layered: Groq is primary; OpenAI / Anthropic /
# Ollama are fallback only when configured.
AGENTS_DEFAULT_PROVIDER = os.getenv('AGENTS_DEFAULT_PROVIDER', 'groq')
AGENTS_PLANNER_MODEL = os.getenv('AGENTS_PLANNER_MODEL', 'openai/gpt-oss-120b')
AGENTS_MAX_STEPS = int(os.getenv('AGENTS_MAX_STEPS', '6'))
AGENTS_TOOL_TIMEOUT = int(os.getenv('AGENTS_TOOL_TIMEOUT', '60'))
AGENTS_FALLBACK_PROVIDERS = [
    p.strip()
    # Providers without a key are skipped, so listing openrouter is harmless.
    for p in os.getenv('AGENTS_FALLBACK_PROVIDERS', 'groq,openrouter').split(',')
    if p.strip()
]
AGENTS_ENABLE_MODERATION = os.getenv('AGENTS_ENABLE_MODERATION', 'True').lower() == 'true'
AGENTS_FREE_TIER_DAILY_LIMIT = int(os.getenv('AGENTS_FREE_TIER_DAILY_LIMIT', '50'))
AGENTS_PRO_TIER_DAILY_LIMIT = int(os.getenv('AGENTS_PRO_TIER_DAILY_LIMIT', '500'))
# Max number of agents a user can create (public starter agents don't count).
AGENTS_MAX_AGENTS_FREE = int(os.getenv('AGENTS_MAX_AGENTS_FREE', '20'))
AGENTS_MAX_AGENTS_PRO = int(os.getenv('AGENTS_MAX_AGENTS_PRO', '100'))

# Conversation-history budget sent to the LLM on every turn. Older messages
# beyond the window are folded into a rolling summary stored on the
# conversation (refreshed in batches, so it costs one small LLM call every
# AGENTS_HISTORY_SUMMARY_BATCH messages, not every turn).
AGENTS_HISTORY_MAX_MESSAGES = int(os.getenv('AGENTS_HISTORY_MAX_MESSAGES', '20'))
AGENTS_HISTORY_SUMMARY_BATCH = int(os.getenv('AGENTS_HISTORY_SUMMARY_BATCH', '10'))
AGENTS_HISTORY_MAX_CHARS = int(os.getenv('AGENTS_HISTORY_MAX_CHARS', '24000'))
AGENTS_HISTORY_TOOL_RESULT_CHARS = int(os.getenv('AGENTS_HISTORY_TOOL_RESULT_CHARS', '1500'))
# Tool results inside one run: the newest batch is sent up to
# AGENTS_TOOL_RESULT_MAX_CHARS, results the model already read are shortened to
# AGENTS_TOOL_RESULT_OLD_CHARS on later steps.
AGENTS_TOOL_RESULT_MAX_CHARS = int(os.getenv('AGENTS_TOOL_RESULT_MAX_CHARS', '8000'))
AGENTS_TOOL_RESULT_OLD_CHARS = int(os.getenv('AGENTS_TOOL_RESULT_OLD_CHARS', '2000'))
# When every LLM provider is rate-limited and asks for a wait of at most this
# many seconds, wait once and retry. 0 disables the retry.
AGENTS_RATE_LIMIT_MAX_WAIT_S = float(os.getenv('AGENTS_RATE_LIMIT_MAX_WAIT_S', '8'))
# Interrupted runs (server restart mid-run): a 'running' run with no saved
# step for AGENTS_STUCK_RUN_MINUTES is resumed by the frequent cron job, at
# most AGENTS_RESUME_BATCH per call and AGENTS_MAX_RESUMES times per run, while
# it is younger than AGENTS_RESUME_MAX_AGE_HOURS. Otherwise it is marked failed.
AGENTS_STUCK_RUN_MINUTES = int(os.getenv('AGENTS_STUCK_RUN_MINUTES', '15'))
AGENTS_RESUME_BATCH = int(os.getenv('AGENTS_RESUME_BATCH', '2'))
AGENTS_MAX_RESUMES = int(os.getenv('AGENTS_MAX_RESUMES', '1'))
AGENTS_RESUME_MAX_AGE_HOURS = float(os.getenv('AGENTS_RESUME_MAX_AGE_HOURS', '12'))

# Spend limits (accounts/budget.py). Each plan has a monthly AI budget in USD
# covering agent runs and tool calls; 0 means no budget.
AI_FREE_MONTHLY_BUDGET_USD = float(os.getenv('AI_FREE_MONTHLY_BUDGET_USD', '1.00'))
AI_PRO_MONTHLY_BUDGET_USD = float(os.getenv('AI_PRO_MONTHLY_BUDGET_USD', '10.00'))
AI_SPEND_CACHE_SECONDS = int(os.getenv('AI_SPEND_CACHE_SECONDS', '60'))
# Caps on one agent run. When the next LLM call could cross a cap, the agent is
# asked for its final answer instead; if even that doesn't fit, the run stops
# with status 'budget_exceeded'. 0 disables a cap.
AGENTS_RUN_MAX_TOKENS = int(os.getenv('AGENTS_RUN_MAX_TOKENS', '60000'))
AGENTS_RUN_MAX_COST_USD = float(os.getenv('AGENTS_RUN_MAX_COST_USD', '0.05'))
AGENTS_RUN_MAX_SECONDS = int(os.getenv('AGENTS_RUN_MAX_SECONDS', '240'))
# Circuit breaker: stop all agent runs for the rest of the UTC day once total
# agent spend reaches this. 0 disables it.
AGENTS_GLOBAL_DAILY_BUDGET_USD = float(os.getenv('AGENTS_GLOBAL_DAILY_BUDGET_USD', '5.00'))
# Approvals: how long a risky tool call waits for the user's OK before it
# expires (and is treated as declined). Checked by the frequent cron job.
AGENTS_APPROVAL_TTL_MINUTES = int(os.getenv('AGENTS_APPROVAL_TTL_MINUTES', '1440'))

# Memory (#23): longest block of saved facts put in an agent's system prompt.
AGENTS_MEMORY_PROMPT_MAX_CHARS = int(os.getenv('AGENTS_MEMORY_PROMPT_MAX_CHARS', '2500'))

# My Files (#25). Embeddings are optional: without a key search is keyword-only.
AGENTS_FILES_MAX_UPLOAD_MB = int(os.getenv('AGENTS_FILES_MAX_UPLOAD_MB', '10'))
EMBEDDINGS_PROVIDER = os.getenv('EMBEDDINGS_PROVIDER', 'auto')  # auto | gemini | openai | jina | none
EMBEDDINGS_DIMENSIONS = int(os.getenv('EMBEDDINGS_DIMENSIONS', '768'))
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
JINA_API_KEY = os.getenv('JINA_API_KEY', '')

# Routines (#27): the hourly cron runs due routines within this many seconds
# (the cron's HTTP call gives up at 240), at most this many per call.
AGENTS_ROUTINES_TIME_BUDGET_S = int(os.getenv('AGENTS_ROUTINES_TIME_BUDGET_S', '170'))
AGENTS_ROUTINES_BATCH = int(os.getenv('AGENTS_ROUTINES_BATCH', '5'))

# Google connector (#26): a Google OAuth "Web application" client created with
# "Use this client for an AI-powered agent". Leave empty to hide the feature.
GOOGLE_AGENT_CLIENT_ID = os.getenv('GOOGLE_AGENT_CLIENT_ID', '')
GOOGLE_AGENT_CLIENT_SECRET = os.getenv('GOOGLE_AGENT_CLIENT_SECRET', '')
# Defaults to BACKEND_URL + /api/agents/chat/connections/google/callback/
GOOGLE_AGENT_REDIRECT_URI = os.getenv('GOOGLE_AGENT_REDIRECT_URI', '')
BACKEND_URL = os.getenv('BACKEND_URL', 'http://localhost:8000')
# Fernet key for stored connector tokens; derived from SECRET_KEY when empty.
CONNECTOR_ENCRYPTION_KEY = os.getenv('CONNECTOR_ENCRYPTION_KEY', '')

# Web search for the agent's web_search / research_topic tools and the research
# app. 'auto' = first configured of tavily, brave, serper; Wikipedia is the
# always-available fallback.
WEB_SEARCH_PROVIDER = os.getenv('WEB_SEARCH_PROVIDER', 'auto')
TAVILY_API_KEY = os.getenv('TAVILY_API_KEY', '')
BRAVE_SEARCH_API_KEY = os.getenv('BRAVE_SEARCH_API_KEY', '')
SERPER_API_KEY = os.getenv('SERPER_API_KEY', '')
WEB_SEARCH_TIMEOUT = int(os.getenv('WEB_SEARCH_TIMEOUT', '10'))
WEB_SEARCH_CACHE_TTL = int(os.getenv('WEB_SEARCH_CACHE_TTL', '3600'))

# Optional fallback provider keys
# OpenRouter: used when Groq fails or is rate-limited. The defaults are free
# models that handle tool calling; OpenRouter tries the backups in order.
OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY', '')
OPENROUTER_MODEL = os.getenv('OPENROUTER_MODEL', 'nvidia/nemotron-3-ultra-550b-a55b:free')
OPENROUTER_FALLBACK_MODELS = [
    m.strip()
    for m in os.getenv(
        'OPENROUTER_FALLBACK_MODELS', 'nvidia/nemotron-3.5-super-vl:free,openrouter/free',
    ).split(',')
    if m.strip()
]
OPENROUTER_TIMEOUT = int(os.getenv('OPENROUTER_TIMEOUT', '60'))
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
ANTHROPIC_MODEL = os.getenv('ANTHROPIC_MODEL', 'claude-3-5-sonnet-latest')
OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', '')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'llama3.1:8b')

# Sentry — errors, tracing, logs and cron check-ins. No-op when SENTRY_DSN is empty.
SENTRY_DSN = os.getenv('SENTRY_DSN', '')
SENTRY_ENVIRONMENT = os.getenv('SENTRY_ENVIRONMENT') or ('development' if DEBUG else 'production')
if SENTRY_DSN:
    import logging as _logging

    import sentry_sdk
    from sentry_sdk.integrations.celery import CeleryIntegration
    from sentry_sdk.integrations.django import DjangoIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration
    from sentry_sdk.integrations.redis import RedisIntegration

    sentry_sdk.init(
        dsn=SENTRY_DSN,
        environment=SENTRY_ENVIRONMENT,
        # Render sets RENDER_GIT_COMMIT on every deploy; ties errors to a release.
        release=os.getenv('SENTRY_RELEASE') or os.getenv('RENDER_GIT_COMMIT') or None,
        integrations=[
            DjangoIntegration(),
            CeleryIntegration(),
            RedisIntegration(),
            LoggingIntegration(
                # Python log records at this level and above become Sentry Logs.
                level=getattr(_logging, os.getenv('SENTRY_LOGS_LEVEL', 'INFO').upper(), _logging.INFO),
                # logger.error(...) / logger.exception(...) also create Sentry issues.
                event_level=_logging.ERROR,
            ),
        ],
        # All traces in local dev, 10% in production (override with SENTRY_TRACES_SAMPLE_RATE).
        traces_sample_rate=float(os.getenv('SENTRY_TRACES_SAMPLE_RATE') or (1.0 if DEBUG else 0.1)),
        # Don't attach user emails/usernames to events.
        data_collection={'user_info': False},
    )

# Rate Limiting Configuration
RATE_LIMIT_ANONYMOUS = {
    'requests': 100,
    'window': 60  # 100 requests per minute for anonymous users
}

RATE_LIMIT_FREE = {
    'requests': 100,
    'window': 60  # 60 requests per minute for free users
}

RATE_LIMIT_PRO = {
    'requests': 300,
    'window': 60  # 300 requests per minute for pro users
}

# Usage Limits
USAGE_LIMIT_FREE = 50  # 50 uses per month for free users
USAGE_LIMIT_PRO = 2000  # 2000 uses per month for pro users (effectively unlimited)

# Marketplace settings
# If True, authenticated users can submit external tools for review.
MARKETPLACE_SUBMISSIONS_ENABLED = os.getenv('MARKETPLACE_SUBMISSIONS_ENABLED', 'True').lower() == 'true'

# Free tier tool slugs - these tools are available to free users
FREE_TOOL_SLUGS = [
    'paraphrase',
    'grammar-check',
    'summarizer',
    'writing-improver',
    'outline-generator',
    'translator',
    'title-generator',
    'citation-generator',
    'flashcard-creator',
    'meta-description-generator',
    'keyword-extractor',
    'linkedin-post-optimizer',
    'video-downloader',
    'roadmap-builder',
    'decision-matrix-builder',
    'itinerary-planner',
    'cover-letter-writer',
]

# Premium-only tool slugs - require Pro subscription
PREMIUM_TOOL_SLUGS = [
    'essay-writer',
    'essay-generator',
    'quiz-generator',
    'course-outline-creator',
    'research-assistant',
    'content-calendar',
    'visisense-ai',
    'video-chat',
    'image-comparison',
    'tone-analyzer',
    'plagiarism-check',
    'content-repurposer',
    'resume-builder',
    'code-generator',
    'blog-post-generator',
    'youtube-script-writer',
    'ad-copy-generator',
    'document-analyzer',
]

# Tell Django to trust X-Forwarded-Proto from nginx reverse proxy
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
CSRF_TRUSTED_ORIGINS = [
    'https://montlify.com',
    'https://www.montlify.com',
    'http://montlify.com',
    'http://www.montlify.com',
]
# Extra trusted origins (comma-separated) — e.g. the Vercel frontend URL.
CSRF_TRUSTED_ORIGINS += [
    o.strip() for o in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',') if o.strip()
]

# Security Settings (for production)
if not DEBUG:
    # Render terminates TLS at its edge and its internal health check uses
    # plain HTTP, so app-level SSL redirect is opt-in to avoid redirect loops
    # on the health check. Enable with SECURE_SSL_REDIRECT=True if needed.
    SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', 'False') == 'True'
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# Logging Configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'json': {
            '()': 'django.utils.log.ServerFormatter',
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'django.log',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console', 'file'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': os.getenv('DJANGO_LOG_LEVEL', 'INFO'),
            'propagate': False,
        },
        'agents': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'tools': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'solutions': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'celery': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# ── File storage (Django 5.x STORAGES API) ──────────────────────────────────
# Static files are always served by WhiteNoise. Media (user uploads: avatars,
# community attachments) go to S3-compatible object storage when configured,
# else local disk for development.
#
# IMPORTANT: on ephemeral hosts (e.g. Render free tier) the local media dir is
# wiped on every deploy/restart, so object storage is REQUIRED in production or
# user uploads will disappear.
#
# The S3 backend speaks the plain S3 API, so it works with AWS S3, Cloudflare
# R2, Supabase Storage and Backblaze B2 — only the env vars differ:
#   AWS_STORAGE_BUCKET_NAME   bucket name (presence of this enables S3)
#   AWS_ACCESS_KEY_ID         access key / key id
#   AWS_SECRET_ACCESS_KEY     secret key
#   AWS_S3_REGION_NAME        region ('auto' for R2; real region for AWS/Supabase)
#   AWS_S3_ENDPOINT_URL       custom endpoint for non-AWS providers (R2/Supabase/B2)
#   AWS_S3_CUSTOM_DOMAIN      public CDN/bucket host used to build file URLs
#   AWS_S3_ADDRESSING_STYLE   'path' or 'virtual' (Supabase needs 'path')
#   AWS_DEFAULT_ACL           'public-read' for AWS; leave unset for R2/Supabase
#   AWS_QUERYSTRING_AUTH      'True' to sign URLs (private buckets)
# Don't hard-fail collectstatic/serving if a referenced asset is missing from
# the manifest (keeps deploys resilient).
WHITENOISE_MANIFEST_STRICT = False

STORAGES = {
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

AWS_STORAGE_BUCKET_NAME = os.getenv('AWS_STORAGE_BUCKET_NAME', '')
if AWS_STORAGE_BUCKET_NAME:
    _s3_options = {
        'bucket_name': AWS_STORAGE_BUCKET_NAME,
        'access_key': os.getenv('AWS_ACCESS_KEY_ID', ''),
        'secret_key': os.getenv('AWS_SECRET_ACCESS_KEY', ''),
        'region_name': os.getenv('AWS_S3_REGION_NAME', 'auto'),
        'object_parameters': {'CacheControl': 'max-age=86400'},
        'file_overwrite': False,  # never clobber a different user's upload
        'querystring_auth': os.getenv('AWS_QUERYSTRING_AUTH', 'False') == 'True',
    }
    if os.getenv('AWS_S3_ENDPOINT_URL'):
        _s3_options['endpoint_url'] = os.getenv('AWS_S3_ENDPOINT_URL')
    if os.getenv('AWS_S3_CUSTOM_DOMAIN'):
        _s3_options['custom_domain'] = os.getenv('AWS_S3_CUSTOM_DOMAIN')
    if os.getenv('AWS_S3_ADDRESSING_STYLE'):
        _s3_options['addressing_style'] = os.getenv('AWS_S3_ADDRESSING_STYLE')
    if os.getenv('AWS_DEFAULT_ACL'):
        _s3_options['default_acl'] = os.getenv('AWS_DEFAULT_ACL')
    STORAGES['default'] = {
        'BACKEND': 'storages.backends.s3boto3.S3Boto3Storage',
        'OPTIONS': _s3_options,
    }
else:
    STORAGES['default'] = {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    }

# Create logs directory if it doesn't exist
os.makedirs(BASE_DIR / 'logs', exist_ok=True)