# apps/gamification/urls.py
from django.urls import path
from . import views

app_name = 'gamification'

urlpatterns = [
    path('leaderboard/', views.leaderboard, name='leaderboard'),
    path('leaderboard/daily/', views.daily_leaderboard, name='daily_leaderboard'),
    path('leaderboard/weekly/', views.weekly_leaderboard, name='weekly_leaderboard'),
    path('leaderboard/monthly/', views.monthly_leaderboard, name='monthly_leaderboard'),
    path('leaderboard/all-time/', views.all_time_leaderboard, name='all_time_leaderboard'),
    path('badges/', views.badges_list, name='badges'),
    path('my-badges/', views.my_badges, name='my_badges'),
    path('achievements/', views.achievements_list, name='achievements'),
    path('my-achievements/', views.my_achievements, name='my_achievements'),
    path('points-history/', views.points_history, name='points_history'),
    path('levels/', views.levels_info, name='levels'),
]