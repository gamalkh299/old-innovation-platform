# apps/groups/admin.py

from django.contrib import admin
from .models import (
    Group,
    GroupPost,
    GroupPostComment,
    GroupPostShare,
    GroupJoinRequest
)


class GroupPostInline(admin.TabularInline):
    model = GroupPost
    extra = 0
    fields = ['author', 'content', 'created_at']
    readonly_fields = ['created_at']


class GroupJoinRequestInline(admin.TabularInline):
    model = GroupJoinRequest
    extra = 0
    fields = ['user', 'status', 'requested_at']
    readonly_fields = ['requested_at']


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ['name', 'privacy', 'creator', 'member_count', 'post_count', 'is_trending', 'created_at']
    list_filter = ['privacy', 'is_trending', 'created_at']
    search_fields = ['name', 'description', 'creator__username']
    filter_horizontal = ['admins', 'members']
    inlines = [GroupPostInline, GroupJoinRequestInline]

    def member_count(self, obj):
        return obj.member_count

    member_count.short_description = 'عدد الأعضاء'

    def post_count(self, obj):
        return obj.post_count

    post_count.short_description = 'عدد المنشورات'


class GroupPostCommentInline(admin.TabularInline):
    model = GroupPostComment
    extra = 0
    fields = ['author', 'content', 'created_at']
    readonly_fields = ['created_at']


@admin.register(GroupPost)
class GroupPostAdmin(admin.ModelAdmin):
    list_display = ['id', 'group', 'author', 'content_preview', 'likes_count', 'comments_count', 'created_at']
    list_filter = ['group', 'created_at']
    search_fields = ['content', 'author__username', 'group__name']
    filter_horizontal = ['likes']
    inlines = [GroupPostCommentInline]

    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content

    content_preview.short_description = 'المحتوى'

    def likes_count(self, obj):
        return obj.likes_count

    likes_count.short_description = 'الإعجابات'

    def comments_count(self, obj):
        return obj.comments_count

    comments_count.short_description = 'التعليقات'


@admin.register(GroupPostComment)
class GroupPostCommentAdmin(admin.ModelAdmin):
    list_display = ['id', 'post', 'author', 'content_preview', 'parent', 'created_at']
    list_filter = ['created_at', 'post__group']
    search_fields = ['content', 'author__username', 'post__content']
    raw_id_fields = ['post', 'parent']

    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content

    content_preview.short_description = 'التعليق'


@admin.register(GroupPostShare)
class GroupPostShareAdmin(admin.ModelAdmin):
    list_display = ['id', 'post', 'shared_by', 'platform', 'shared_at']
    list_filter = ['platform', 'shared_at']
    search_fields = ['shared_by__username', 'post__content']
    raw_id_fields = ['post']


@admin.register(GroupJoinRequest)
class GroupJoinRequestAdmin(admin.ModelAdmin):
    list_display = ['user', 'group', 'status', 'requested_at', 'reviewed_by']
    list_filter = ['status', 'requested_at', 'group']
    search_fields = ['user__username', 'group__name']
    actions = ['approve_requests', 'reject_requests']

    def approve_requests(self, request, queryset):
        for join_request in queryset.filter(status='pending'):
            join_request.status = 'approved'
            join_request.reviewed_by = request.user
            join_request.save()
            # Add user to group members
            join_request.group.members.add(join_request.user)
        self.message_user(request, f'{queryset.count()} طلبات تمت الموافقة عليها')

    approve_requests.short_description = 'الموافقة على الطلبات المحددة'

    def reject_requests(self, request, queryset):
        count = queryset.filter(status='pending').update(
            status='rejected',
            reviewed_by=request.user
        )
        self.message_user(request, f'{count} طلبات تم رفضها')

    reject_requests.short_description = 'رفض الطلبات المحددة'