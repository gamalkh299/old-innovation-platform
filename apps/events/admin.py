# =====================================
# apps/events/admin.py
# =====================================

from django.contrib import admin
from django.utils.html import format_html
from .models import Event, Competition, Team


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'event_type', 'start_date', 'location',
                    'participants_count', 'is_upcoming', 'organizer')
    list_filter = ('event_type', 'start_date')
    search_fields = ('title', 'description', 'location', 'speaker')
    date_hierarchy = 'start_date'
    raw_id_fields = ('organizer',)
    filter_horizontal = ('participants',)
    readonly_fields = ('created_at', 'get_participant_count')

    fieldsets = (
        ('معلومات الفعالية', {
            'fields': ('title', 'description', 'event_type', 'banner')
        }),
        ('التوقيت والمكان', {
            'fields': ('start_date', 'end_date', 'location')
        }),
        ('التفاصيل', {
            'fields': ('speaker', 'max_participants', 'organizer')
        }),
        ('المشاركون', {
            'fields': ('participants', 'get_participant_count'),
            'classes': ('collapse',)
        }),
        ('معلومات إضافية', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

    def participants_count(self, obj):
        count = obj.participants.count()
        max_count = obj.max_participants
        if count >= max_count:
            return format_html('<span style="color: red;">{}/{}</span>', count, max_count)
        elif count >= max_count * 0.8:
            return format_html('<span style="color: orange;">{}/{}</span>', count, max_count)
        else:
            return format_html('<span style="color: green;">{}/{}</span>', count, max_count)

    participants_count.short_description = 'المشاركون'

    def is_upcoming(self, obj):
        from django.utils import timezone
        if obj.start_date > timezone.now():
            return format_html('<span style="color: green;">✓</span> قادمة')
        return format_html('<span style="color: gray;">✗</span> منتهية')

    is_upcoming.short_description = 'الحالة'

    def get_participant_count(self, obj):
        return obj.participants.count()

    get_participant_count.short_description = 'عدد المشاركين'

    actions = ['export_participants']

    def export_participants(self, request, queryset):
        # يمكن إضافة كود التصدير هنا
        self.message_user(request, 'تم تصدير قائمة المشاركين')

    export_participants.short_description = 'تصدير المشاركين'


@admin.register(Competition)
class CompetitionAdmin(admin.ModelAdmin):
    list_display = ('event', 'registration_deadline', 'prize_pool', 'teams_count')
    list_filter = ('registration_deadline',)
    search_fields = ('event__title', 'challenges')
    raw_id_fields = ('event',)
    readonly_fields = ('get_teams_count',)

    def teams_count(self, obj):
        return obj.teams.count()

    teams_count.short_description = 'عدد الفرق'

    def get_teams_count(self, obj):
        return obj.teams.count()

    get_teams_count.short_description = 'إجمالي الفرق'


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'competition', 'mentor', 'members_count', 'created_at')
    list_filter = ('created_at', 'competition')
    search_fields = ('name', 'competition__event__title')
    raw_id_fields = ('competition', 'mentor')
    filter_horizontal = ('members',)
    readonly_fields = ('created_at',)

    def members_count(self, obj):
        return obj.members.count()

    members_count.short_description = 'عدد الأعضاء'
