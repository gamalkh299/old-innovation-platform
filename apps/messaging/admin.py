# =====================================
# apps/messaging/admin.py
# =====================================

from django.contrib import admin
from .models import Conversation, Message


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('id', 'participants_list', 'messages_count', 'last_message_preview',
                    'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('participants__username',)
    filter_horizontal = ('participants',)
    readonly_fields = ('created_at', 'updated_at')

    def participants_list(self, obj):
        participants = obj.participants.all()[:3]
        names = [p.username for p in participants]
        if obj.participants.count() > 3:
            names.append(f'+{obj.participants.count() - 3}')
        return ', '.join(names)

    participants_list.short_description = 'المشاركون'

    def messages_count(self, obj):
        return obj.messages.count()

    messages_count.short_description = 'الرسائل'

    def last_message_preview(self, obj):
        last_msg = obj.messages.first()
        if last_msg:
            return f"{last_msg.sender.username}: {last_msg.content[:30]}..."
        return "لا توجد رسائل"

    last_message_preview.short_description = 'آخر رسالة'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'conversation', 'sender', 'content_preview',
                    'is_read', 'has_image', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('content', 'sender__username')
    raw_id_fields = ('conversation', 'sender')
    filter_horizontal = ('read_by',)
    readonly_fields = ('created_at',)

    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content

    content_preview.short_description = 'الرسالة'

    def has_image(self, obj):
        if obj.image:
            return format_html('<span style="color: green;">✓</span>')
        return format_html('<span style="color: gray;">✗</span>')

    has_image.short_description = 'صورة'

    actions = ['mark_as_read', 'mark_as_unread']

    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
        self.message_user(request, 'تم تعيين كمقروءة')

    mark_as_read.short_description = 'تعيين كمقروءة'

    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
        self.message_user(request, 'تم تعيين كغير مقروءة')

    mark_as_unread.short_description = 'تعيين كغير مقروءة'
