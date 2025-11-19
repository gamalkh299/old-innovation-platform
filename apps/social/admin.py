# apps/social/admin.py
from django.contrib import admin
from django.utils.html import format_html
from .models import Profile, Follow, FollowRequest, PostTag, Post, Comment, Story, Notification, Message, Conversation

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'display_avatar', 'followers_count', 'following_count', 'posts_count', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'user__email', 'user__first_name', 'user__last_name', 'bio']
    readonly_fields = ['created_at', 'followers_count', 'following_count', 'posts_count']

    fieldsets = (
        ('معلومات المستخدم', {'fields': ('user', 'avatar', 'bio')}),
        ('التواريخ والإحصائيات', {'fields': ('created_at', 'followers_count', 'following_count', 'posts_count')}),
    )

    def display_avatar(self, obj):
        if obj.avatar:
            return format_html('<img src="{}" width="50" height="50" style="border-radius:50%;" />', obj.avatar.url)
        return '-'
    display_avatar.short_description = 'الصورة'

    # قيم مشتقة
    def followers_count(self, obj):
        from .models import Follow
        return Follow.objects.filter(following=obj.user).count()
    followers_count.short_description = 'المتابعون'

    def following_count(self, obj):
        from .models import Follow
        return Follow.objects.filter(follower=obj.user).count()
    following_count.short_description = 'يتابع'

    def posts_count(self, obj):
        return obj.user.posts.count()
    posts_count.short_description = 'المنشورات'


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ['follower', 'following', 'created_at']
    list_filter = ['created_at']
    search_fields = ['follower__username', 'following__username']
    date_hierarchy = 'created_at'


@admin.register(FollowRequest)
class FollowRequestAdmin(admin.ModelAdmin):
    list_display = ['from_user', 'to_user', 'created_at']
    list_filter = ['created_at']
    search_fields = ['from_user__username', 'to_user__username']
    date_hierarchy = 'created_at'


@admin.register(PostTag)
class PostTagAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    search_fields = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['id', 'author', 'content_preview', 'display_image', 'likes_count', 'comments_count', 'created_at']
    list_filter = ['created_at']
    search_fields = ['author__username', 'content']
    filter_horizontal = ['tags', 'likes']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('معلومات أساسية', {'fields': ('author', 'content')}),
        ('الوسائط', {'fields': ('image',)}),
        ('الوسوم', {'fields': ('tags',)}),
        ('التفاعلات', {'fields': ('likes',)}),
        ('التواريخ', {'fields': ('created_at', 'updated_at')}),
    )

    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'المحتوى'

    def display_image(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="100" height="100" style="object-fit:cover;" />', obj.image.url)
        return '-'
    display_image.short_description = 'الصورة'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['id', 'author', 'post', 'content_preview', 'created_at']
    list_filter = ['created_at']
    search_fields = ['author__username', 'content', 'post__content']
    filter_horizontal = ['likes']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'

    def content_preview(self, obj):
        return obj.content[:80] + '...' if len(obj.content) > 80 else obj.content
    content_preview.short_description = 'التعليق'


@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'viewers_count', 'is_expired', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'caption']
    filter_horizontal = ['viewers']  # بدون through الآن، فلا مشكلة
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('معلومات أساسية', {'fields': ('user', 'image', 'caption')}),
        ('الإعدادات', {'fields': ('expires_at',)}),
        ('المشاهدات', {'fields': ('viewers',)}),
        ('التواريخ', {'fields': ('created_at',)}),
    )

    def viewers_count(self, obj):
        return obj.viewers.count()
    viewers_count.short_description = 'المشاهدات'


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['id', 'recipient', 'sender', 'notification_type', 'is_read', 'is_seen', 'created_at']
    list_filter = ['notification_type', 'is_read', 'is_seen', 'created_at']
    search_fields = ['recipient__username', 'sender__username', 'message']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'sender', 'recipient', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['sender__username', 'recipient__username', 'content']
    readonly_fields = ['created_at', 'read_at']
    date_hierarchy = 'created_at'


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ['id', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['participants__username']
    filter_horizontal = ['participants']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'updated_at'
