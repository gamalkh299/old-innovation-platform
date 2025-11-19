# apps/social/urls.py - النسخة الموسعة

from django.urls import path
from . import views
from . import views_extended as ext_views

app_name = 'social'

urlpatterns = [
    # الصفحات الأساسية (موجودة)
    path('', views.feed_view, name='feed'),
    path('explore/', views.explore, name='explore'),
    path('trending/', views.trending, name='trending'),

    # المنشورات (موجودة)
    path('post/create/', views.create_post, name='post_create'),
    path('post/<int:post_id>/', views.post_detail, name='post_detail'),
    path('post/<int:post_id>/edit/', views.edit_post, name='post_edit'),
    path('post/<int:post_id>/delete/', views.delete_post, name='post_delete'),
    path('post/<int:post_id>/like/', views.like_post, name='post_like'),
    path('post/<int:post_id>/share/', views.share_post, name='post_share'),
    path('post/<int:post_id>/comment/', views.add_comment, name='add_comment'),

    # التعليقات (موجودة)
    path('comment/<int:comment_id>/like/', views.like_comment, name='comment_like'),
    path('comment/<int:comment_id>/delete/', views.delete_comment, name='comment_delete'),

    # الملف الشخصي (جديد)
    path('profile/<str:username>/', ext_views.user_profile, name='profile'),
    path('profile/edit/', ext_views.edit_profile, name='edit_profile'),

    # المتابعة (جديد)
    path('follow/<int:user_id>/', ext_views.follow_user, name='follow'),
    path('unfollow/<int:user_id>/', ext_views.unfollow_user, name='unfollow'),
    path('follow-requests/', ext_views.follow_requests, name='follow_requests'),
    path('follow-request/<int:request_id>/accept/', ext_views.accept_follow_request, name='accept_follow_request'),
    path('follow-request/<int:request_id>/reject/', ext_views.reject_follow_request, name='reject_follow_request'),
    path('<str:username>/followers/', ext_views.followers_list, name='followers'),
    path('<str:username>/following/', ext_views.following_list, name='following'),

    # الإشعارات (جديد)
    path('notifications/', ext_views.notifications_list, name='notifications'),
    path('notification/<int:notification_id>/read/', ext_views.mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', ext_views.mark_all_notifications_read, name='mark_all_notifications_read'),
    path('notifications/unread-count/', ext_views.get_unread_notifications_count, name='unread_notifications_count'),

    # الرسائل الخاصة (جديد)
    path('messages/', ext_views.messages_inbox, name='messages_inbox'),
    path('messages/<int:user_id>/', ext_views.conversation_view, name='conversation'),
    path('messages/<int:user_id>/send/', ext_views.send_message, name='send_message'),
    path('message/<int:message_id>/delete/', ext_views.delete_message, name='delete_message'),

    # القصص المتقدمة (جديد)
    path('stories/', ext_views.stories_viewer, name='stories_viewer'),
    path('story/create/', ext_views.create_story_advanced, name='story_create'),
    path('story/<int:story_id>/', ext_views.view_story_advanced, name='story_view'),
    path('stories/highlight/create/', ext_views.create_highlight, name='create_highlight'),
]