# apps/accounts/urls.py
from django.urls import path, include
from . import views

app_name = 'accounts'

urlpatterns = [
    # Authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboards - لوحات التحكم حسب المستوى
    path('dashboard/', views.dashboard_redirect, name='dashboard'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('executive/dashboard/', views.executive_dashboard, name='executive_dashboard'),
    path('committee/dashboard/', views.committee_dashboard, name='committee_dashboard'),
    path('employee/dashboard/', views.employee_dashboard, name='employee_dashboard'),

    # User Management - إدارة المستخدمين (للمدراء فقط)
    path('admin/users/', views.manage_users, name='manage_users'),
    path('admin/users/<int:user_id>/change-role/', views.change_user_role, name='change_user_role'),
    path('admin/users/<int:user_id>/toggle-status/', views.toggle_user_status, name='toggle_user_status'),

    # Profile
    path('profile/<str:username>/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_edit, name='profile_edit'),
    path('settings/', views.settings_view, name='settings'),

    # Follow/Unfollow
    path('follow/<int:user_id>/', views.follow_user, name='follow'),
    path('unfollow/<int:user_id>/', views.unfollow_user, name='unfollow'),
    path('followers/', views.followers_list, name='followers'),
    path('following/', views.following_list, name='following'),

    # Users List
    path('users/', views.users_list, name='users_list'),
]