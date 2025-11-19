# apps/projects/urls.py
from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    path('', views.projects_list, name='list'),
    path('create/', views.create_project, name='create'),
    path('<int:project_id>/', views.project_detail, name='detail'),
    path('<int:project_id>/edit/', views.edit_project, name='edit'),
    path('<int:project_id>/delete/', views.delete_project, name='delete'),
    path('<int:project_id>/dashboard/', views.project_dashboard, name='dashboard'),
    path('<int:project_id>/add-member/', views.add_member, name='add_member'),
    path('<int:project_id>/remove-member/', views.remove_member, name='remove_member'),
    path('<int:project_id>/update-progress/', views.update_progress, name='update_progress'),

    # Task URLs
    path('<int:project_id>/tasks/', views.tasks_list, name='tasks_list'),
    path('<int:project_id>/task/create/', views.create_task, name='task_create'),
    path('task/<int:task_id>/', views.task_detail, name='task_detail'),
    path('task/<int:task_id>/edit/', views.edit_task, name='task_edit'),
    path('task/<int:task_id>/delete/', views.delete_task, name='task_delete'),
    path('task/<int:task_id>/complete/', views.complete_task, name='task_complete'),
    path('task/<int:task_id>/assign/', views.assign_task, name='task_assign'),

    path('my-projects/', views.my_projects, name='my_projects'),
    path('active/', views.active_projects, name='active'),
    path('completed/', views.completed_projects, name='completed'),
]