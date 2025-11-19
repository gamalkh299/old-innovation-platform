# =====================================
# apps/ideas/admin.py
# =====================================

from django.contrib import admin
from django.utils.html import format_html
from .models import IdeaCategory, IdeaTag, Idea, IdeaComment


@admin.register(IdeaCategory)
class IdeaCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'color_display', 'icon', 'ideas_count')
    search_fields = ('name', 'description')

    def color_display(self, obj):
        return format_html(
            '<span style="background-color: {}; padding: 3px 10px; border-radius: 3px; color: white;">{}</span>',
            obj.color, obj.color
        )

    color_display.short_description = 'اللون'

    def ideas_count(self, obj):
        return obj.ideas.count()

    ideas_count.short_description = 'عدد الأفكار'


@admin.register(IdeaTag)
class IdeaTagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'ideas_count')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

    def ideas_count(self, obj):
        return obj.ideas.count()

    ideas_count.short_description = 'عدد الأفكار'


@admin.register(Idea)
class IdeaAdmin(admin.ModelAdmin):
    list_display = ('title', 'submitter', 'category', 'status_display', 'idea_type',
                    'vote_score', 'ai_score_display', 'is_ip', 'created_at')
    list_filter = ('status', 'idea_type', 'category', 'is_intellectual_property', 'created_at')
    search_fields = ('title', 'description', 'submitter__username')
    date_hierarchy = 'created_at'
    raw_id_fields = ('submitter',)
    filter_horizontal = ('contributors', 'tags', 'upvotes', 'downvotes')
    readonly_fields = ('created_at', 'updated_at', 'get_vote_score', 'ai_score', 'ai_feedback')

    fieldsets = (
        ('معلومات الفكرة', {
            'fields': ('title', 'description', 'category', 'idea_type', 'tags')
        }),
        ('التفاصيل', {
            'fields': ('problem_statement', 'proposed_solution', 'expected_impact')
        }),
        ('الحالة والتقييم', {
            'fields': ('status', 'submitter', 'contributors', 'attachments')
        }),
        ('التصويت', {
            'fields': ('upvotes', 'downvotes', 'get_vote_score'),
            'classes': ('collapse',)
        }),
        ('تقييم الذكاء الاصطناعي', {
            'fields': ('ai_score', 'ai_feedback'),
            'classes': ('collapse',)
        }),
        ('الملكية الفكرية', {
            'fields': ('is_intellectual_property', 'ip_registration_date'),
            'classes': ('collapse',)
        }),
        ('التواريخ', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def status_display(self, obj):
        colors = {
            'draft': 'gray',
            'submitted': 'blue',
            'under_review': 'orange',
            'approved': 'green',
            'rejected': 'red',
            'in_progress': 'purple',
            'completed': 'darkgreen'
        }
        return format_html(
            '<span style="background-color: {}; padding: 3px 8px; border-radius: 3px; color: white;">{}</span>',
            colors.get(obj.status, 'gray'), obj.get_status_display()
        )

    status_display.short_description = 'الحالة'

    def ai_score_display(self, obj):
        if obj.ai_score >= 80:
            color = 'green'
        elif obj.ai_score >= 60:
            color = 'orange'
        else:
            color = 'red'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}%</span>',
            color, obj.ai_score
        )

    ai_score_display.short_description = 'تقييم AI'

    def is_ip(self, obj):
        if obj.is_intellectual_property:
            return format_html('<span style="color: green;">✓</span>')
        return format_html('<span style="color: gray;">✗</span>')

    is_ip.short_description = 'ملكية فكرية'

    def get_vote_score(self, obj):
        return obj.vote_score

    get_vote_score.short_description = 'نقاط التصويت'

    actions = ['approve_ideas', 'reject_ideas', 'mark_as_ip']

    def approve_ideas(self, request, queryset):
        queryset.update(status='approved')
        self.message_user(request, 'تم اعتماد الأفكار المحددة')

    approve_ideas.short_description = 'اعتماد الأفكار'

    def reject_ideas(self, request, queryset):
        queryset.update(status='rejected')
        self.message_user(request, 'تم رفض الأفكار المحددة')

    reject_ideas.short_description = 'رفض الأفكار'

    def mark_as_ip(self, request, queryset):
        from django.utils import timezone
        queryset.update(is_intellectual_property=True, ip_registration_date=timezone.now().date())
        self.message_user(request, 'تم تسجيل كملكية فكرية')

    mark_as_ip.short_description = 'تسجيل كملكية فكرية'


@admin.register(IdeaComment)
class IdeaCommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'idea', 'author', 'content_preview', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('content', 'author__username', 'idea__title')
    raw_id_fields = ('idea', 'author')
    readonly_fields = ('created_at',)

    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content

    content_preview.short_description = 'التعليق'