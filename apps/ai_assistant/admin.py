# =====================================
# apps/ai_assistant/admin.py
# =====================================

from django.contrib import admin
from .models import AIConversation, AIMessage, AIAnalysis


@admin.register(AIConversation)
class AIConversationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'idea', 'messages_count', 'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('user__username', 'idea__title')
    raw_id_fields = ('user', 'idea')
    readonly_fields = ('created_at', 'updated_at')

    def messages_count(self, obj):
        return obj.messages.count()

    messages_count.short_description = 'عدد الرسائل'


@admin.register(AIMessage)
class AIMessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'conversation', 'role', 'content_preview', 'created_at')
    list_filter = ('role', 'created_at')
    search_fields = ('content',)
    raw_id_fields = ('conversation',)
    readonly_fields = ('created_at',)

    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content

    content_preview.short_description = 'المحتوى'


@admin.register(AIAnalysis)
class AIAnalysisAdmin(admin.ModelAdmin):
    list_display = ('id', 'analysis_type', 'target_model', 'target_id',
                    'requested_by', 'created_at')
    list_filter = ('analysis_type', 'created_at')
    search_fields = ('target_model', 'requested_by__username')
    raw_id_fields = ('requested_by',)
    readonly_fields = ('created_at', 'input_data', 'output_data')

    fieldsets = (
        ('معلومات التحليل', {
            'fields': ('analysis_type', 'target_model', 'target_id', 'requested_by')
        }),
        ('البيانات', {
            'fields': ('input_data', 'output_data'),
            'classes': ('collapse',)
        }),
        ('معلومات إضافية', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )


# =====================================
# تخصيص واجهة الإدارة الرئيسية
# =====================================

admin.site.site_header = "منصة الابتكار المؤسسي - لوحة التحكم"
admin.site.site_title = "إدارة منصة الابتكار"
admin.site.index_title = "مرحباً بك في لوحة التحكم"