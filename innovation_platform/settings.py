"""
Django settings for innovation_platform project.
"""

from pathlib import Path
import os

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-your-secret-key-here-change-this-in-production'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['*']  # للتطوير فقط

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'apps.accounts',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',



    # يمكنك إضافة التطبيقات تدريجياً عند إنشائها

     'apps.social',
     'apps.groups',
     'apps.messaging',
     'apps.events',
     'apps.ideas',
     'apps.projects',
     'apps.gamification',
     'apps.ai_assistant',
     'apps.dashboard',
     'apps.notifications',
     'apps.api',
    'django.contrib.sites',  # ضروري لـ allauth

]

#AUTH_USER_MODEL = 'accounts.User'

AUTH_USER_MODEL = 'accounts.User'
LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'accounts:dashboard'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    'apps.accounts.middleware.RoleBasedAccessMiddleware',
    'apps.accounts.middleware.UpdateLastActivityMiddleware',
]

ROOT_URLCONF = 'innovation_platform.urls'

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
                'apps.messaging.context_processors.unread_messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'innovation_platform.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'ar'

TIME_ZONE = 'Asia/Riyadh'

USE_I18N = True

USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
] if os.path.exists(BASE_DIR / 'static') else []

# Media files
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# للتطوير فقط - إضافة إعدادات بسيطة
if DEBUG:
    # إظهار أخطاء أكثر تفصيلاً
    import logging

    logging.basicConfig(level=logging.INFO)

print("✅ تم تحميل الإعدادات بنجاح!")

SITE_ID = 1

# OpenAI API Configuration
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')

# AI Evaluation Settings
AI_EVALUATION_SETTINGS = {
    'DEFAULT_MODEL': 'GPT-4',  # أو 'gpt-4' للحصول على نتائج أفضل
    'DEFAULT_LANGUAGE': 'ar',
    'CACHE_TIMEOUT': 3600,  # ساعة واحدة
    'MAX_TOKENS': 500,
    'TEMPERATURE': 0.3,
    'ENABLE_CACHING': True,
}