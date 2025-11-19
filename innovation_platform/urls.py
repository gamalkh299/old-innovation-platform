"""
URL configuration for innovation_platform project - Simple Version
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponse

#from apps.dashboard.views import dashboard_home
from apps.accounts.views import login_view

# URL patterns
urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    #path('accounts/', include('allauth.urls')),
    #path('', dashboard_home, name='home'),
    path('', login_view, name='home'),
    path('social/', include('apps.social.urls', namespace='social')),


]

# Try to include app URLs without namespace to avoid errors
# We'll add them one by one as we create the apps

# Helper function to safely include URLs
def safe_include(url_path, module_path, namespace=None):
    try:
        if namespace:
            return path(url_path, include((module_path, namespace)))
        else:
            return path(url_path, include(module_path))
    except Exception as e:
        print(f"Error including {module_path}: {e}")
        return path(url_path, lambda request: HttpResponse(f'<h1>{url_path} - قيد الإنشاء</h1>'))

# Add app URLs safely
urlpatterns += [

    safe_include('accounts/', 'apps.accounts.urls', 'accounts'),
    safe_include('groups/', 'apps.groups.urls', 'groups'),
    safe_include('messaging/', 'apps.messaging.urls', 'messaging'),
    safe_include('events/', 'apps.events.urls', 'events'),
    safe_include('ideas/', 'apps.ideas.urls', 'ideas'),
    safe_include('projects/', 'apps.projects.urls', 'projects'),
    safe_include('gamification/', 'apps.gamification.urls', 'gamification'),
    safe_include('ai/', 'apps.ai_assistant.urls', 'ai_assistant'),
    safe_include('dashboard/', 'apps.dashboard.urls', 'dashboard'),
    safe_include('notifications/', 'apps.notifications.urls', 'notifications'),
    safe_include('api/v1/', 'apps.api.urls', 'api'),
]

# Django auth URLs (built-in)
urlpatterns += [
    path('accounts/', include('django.contrib.auth.urls')),
]

# Serve static and media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Admin site customization
admin.site.site_header = "منصة الابتكار المؤسسي"
admin.site.site_title = "لوحة التحكم"
admin.site.index_title = "مرحباً بك في لوحة الإدارة"