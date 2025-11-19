# apps/messaging/urls.py
from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    path('', views.conversations_list, name='conversations'),
    path('conversation/<int:user_id>/', views.conversation_detail, name='conversation'),
    path('conversation/<int:conversation_id>/messages/', views.get_messages, name='get_messages'),
    path('send/', views.send_message, name='send_message'),
    path('message/<int:message_id>/read/', views.mark_as_read, name='mark_read'),
    path('conversation/<int:conversation_id>/delete/', views.delete_conversation, name='delete_conversation'),
    path('search/', views.search_conversations, name='search'),
    path('new/', views.new_conversation, name='new_conversation'),
    path('unread-count/', views.unread_count, name='unread_count'),
]