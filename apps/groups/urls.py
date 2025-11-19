# apps/groups/urls.py

from django.urls import path
from . import views

app_name = 'groups'  # This is required for the namespace to work

urlpatterns = [
    # List and Search
    path('', views.groups_list, name='list'),
    path('search/', views.search_groups, name='search'),
    path('trending/', views.trending_groups, name='trending'),
    path('recommended/', views.recommended_groups, name='recommended'),
    path('my-groups/', views.my_groups, name='my_groups'),

    # Group CRUD
    path('create/', views.create_group, name='create'),
    path('<int:group_id>/', views.group_detail, name='detail'),
    path('<int:group_id>/edit/', views.edit_group, name='edit'),
    path('<int:group_id>/delete/', views.delete_group, name='delete'),
    path('<int:group_id>/settings/', views.group_settings, name='settings'),

    # Membership
    path('<int:group_id>/join/', views.join_group, name='join'),
    path('<int:group_id>/leave/', views.leave_group, name='leave'),
    path('<int:group_id>/members/', views.group_members, name='members'),

    # Posts
    path('<int:group_id>/post/', views.create_group_post, name='post_create'),
    path('post/<int:post_id>/delete/', views.delete_group_post, name='post_delete'),

    # Post Interactions (if you've added these views)
    path('post/<int:post_id>/like/', views.toggle_like_post, name='post_like'),
    path('post/<int:post_id>/comment/', views.add_comment, name='post_comment'),
    path('post/<int:post_id>/comments/', views.get_post_comments, name='post_comments'),
    path('comment/<int:comment_id>/delete/', views.delete_comment, name='comment_delete'),
    path('post/<int:post_id>/share/', views.share_post, name='post_share'),
]