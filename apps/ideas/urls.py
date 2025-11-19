# apps/ideas/urls.py
from django.urls import path
from . import views

app_name = 'ideas'

urlpatterns = [
    path('', views.ideas_list, name='list'),
    path('submit/', views.submit_idea, name='submit'),
    path('<int:idea_id>/', views.idea_detail, name='detail'),
    path('<int:idea_id>/edit/', views.edit_idea, name='edit'),
    path('<int:idea_id>/delete/', views.delete_idea, name='delete'),
    path('<int:idea_id>/vote/', views.vote_idea, name='vote'),
    path('<int:idea_id>/comment/', views.add_comment, name='comment'),
    #path('<int:idea_id>/evaluate/', views.evaluate_idea, name='evaluate'),
    path('<int:idea_id>/approve/', views.approve_idea, name='approve'),
    path('<int:idea_id>/reject/', views.reject_idea, name='reject'),
    path('<int:idea_id>/register-ip/', views.register_ip, name='register_ip'),
    path('categories/', views.categories_list, name='categories'),
    path('category/<int:category_id>/', views.category_ideas, name='category_ideas'),
    path('my-ideas/', views.my_ideas, name='my_ideas'),
    path('trending/', views.trending_ideas, name='trending'),
    path('search/', views.search_ideas, name='search'),
    path('ai-suggestions/', views.ai_suggestions, name='ai_suggestions'),

    path('<int:idea_id>/evaluate/', views.evaluate_idea, name='evaluate'),
    path('<int:idea_id>/manual-evaluation/<int:evaluation_id>/result/',
         views.manual_evaluation_result, name='manual_evaluation_result'),
    path('<int:idea_id>/evaluation-history/',
         views.evaluation_history, name='evaluation_history'),

]

from django.urls import path


# أضف هذه المسارات إلى urlpatterns الموجود
ai_evaluation_patterns = [

    # مسارات التقييم بالذكاء الاصطناعي
    path('<int:idea_id>/ai-evaluate/', views.ai_evaluation_form, name='ai_evaluation_form'),
    path('<int:idea_id>/ai-evaluate/submit/', views.ai_evaluate_submit, name='ai_evaluate_submit'),
    path('<int:idea_id>/ai-evaluation/<int:evaluation_id>/result/', views.ai_evaluation_result, name='ai_evaluation_result'),
    path('<int:idea_id>/ai-evaluations/', views.ai_evaluation_history, name='ai_evaluation_history'),
]


urlpatterns += ai_evaluation_patterns
