# apps/events/urls.py
from django.urls import path
from . import views

app_name = 'events'

urlpatterns = [
    path('', views.events_list, name='list'),
    path('create/', views.create_event, name='create'),
    path('<int:event_id>/', views.event_detail, name='detail'),
    path('<int:event_id>/edit/', views.edit_event, name='edit'),
    path('<int:event_id>/delete/', views.delete_event, name='delete'),
    path('<int:event_id>/join/', views.join_event, name='join'),
    path('<int:event_id>/leave/', views.leave_event, name='leave'),
    path('<int:event_id>/participants/', views.event_participants, name='participants'),
    path('calendar/', views.events_calendar, name='calendar'),
    path('upcoming/', views.upcoming_events, name='upcoming'),
    path('past/', views.past_events, name='past'),
    path('my-events/', views.my_events, name='my_events'),

    # Competition URLs
    path('competitions/', views.competitions_list, name='competitions'),
    path('competition/<int:competition_id>/', views.competition_detail, name='competition_detail'),
    path('competition/<int:competition_id>/register/', views.register_competition, name='competition_register'),
    path('competition/<int:competition_id>/teams/', views.competition_teams, name='competition_teams'),
    path('competition/<int:competition_id>/create-team/', views.create_team, name='create_team'),
    path('team/<int:team_id>/join/', views.join_team, name='join_team'),
]