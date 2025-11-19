# apps/ai_assistant/urls.py
from django.urls import path
from . import views

app_name = 'ai_assistant'

urlpatterns = [
    path('chat/', views.ai_chat, name='chat'),
    path('chat/send/', views.send_chat_message, name='send_message'),
    path('chat/history/', views.chat_history, name='chat_history'),
    path('analyze/idea/<int:idea_id>/', views.analyze_idea, name='analyze_idea'),
    path('analyze/survey/', views.analyze_survey, name='analyze_survey'),
    path('generate/ideas/', views.generate_ideas, name='generate_ideas'),
    path('generate/report/', views.generate_report, name='generate_report'),
    path('summarize/', views.summarize_content, name='summarize'),
    path('translate/', views.translate_content, name='translate'),
    path('suggestions/strategic/', views.strategic_suggestions, name='strategic_suggestions'),
]