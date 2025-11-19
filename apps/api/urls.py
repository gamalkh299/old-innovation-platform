# apps/api/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'api'

router = DefaultRouter()
router.register(r'users', views.UserViewSet, basename='user')
router.register(r'ideas', views.IdeaViewSet, basename='idea')
router.register(r'projects', views.ProjectViewSet, basename='project')
router.register(r'events', views.EventViewSet, basename='event')
router.register(r'groups', views.GroupViewSet, basename='group')
router.register(r'posts', views.PostViewSet, basename='post')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/', include('rest_framework.urls')),
    path('token/', views.obtain_auth_token, name='token'),
    path('refresh-token/', views.refresh_token, name='refresh_token'),
    path('stats/', views.statistics_api, name='stats'),
    path('search/', views.global_search, name='search'),
]