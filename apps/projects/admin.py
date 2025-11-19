# =====================================
# apps/projects/admin.py
# =====================================

from django.contrib import admin
from django.utils.html import format_html
from .models import Project, Task


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'status_display', 'project_manager', 'progress_bar',
                    'start_date', 'end_date', 'budget', 'team_size')
    list_filter = ('status', 'start_date', 'end_date')
    search_fields = ('name', 'description', 'project_manager__username')
    date_hierarchy = 'start_date'
    raw_id_fields = ('idea', 'project_manager')
    filter_horizontal = ('team_members',)
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('معلومات المشروع', {
            'fields': ('name', 'description', 'idea', 'status')
        }),
        ('الجدولة', {
            'fields': ('start_date', 'end_date', 'actual_end_date', 'progress')
        }),
        ('الفريق والميزانية', {
            'fields': ('project_manager', 'team_members', 'budget')
        }),
        ('معلومات إضافية', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def status_display(self, obj):
        colors = {
            'planning': 'blue',
            'in_progress': 'orange',
            'on_hold': 'gray',
            'completed': 'green',
            'cancelled': 'red'
        }
        return format_html(
            '<span style="background-color: {}; padding: 3px 8px; border-radius: 3px; color: white;">{}</span>',
            colors.get(obj.status, 'gray'), obj.get_status_display()
        )

    status_display.short_description = 'الحالة'

    def progress_bar(self, obj):
        color = 'green' if obj.progress >= 80 else 'orange' if obj.progress >= 50 else 'red'
        return format_html(
            '<div style="width: 100px; height: 20px; background-color: #f0f0f0; border-radius: 3px;">'
            '<div style="width: {}%; height: 100%; background-color: {}; border-radius: 3px; text-align: center; color: white;">'
            '{}%</div></div>',
            obj.progress, color, obj.progress
        )

    progress_bar.short_description = 'التقدم'

    def team_size(self, obj):
        return obj.team_members.count()

    team_size.short_description = 'حجم الفريق'

    actions = ['mark_as_completed', 'mark_as_on_hold']

    def mark_as_completed(self, request, queryset):
        from django.utils import timezone
        queryset.update(status='completed', actual_end_date=timezone.now().date(), progress=100)
        self.message_user(request, 'تم تعيين المشاريع كمكتملة')

    mark_as_completed.short_description = 'تعيين كمكتمل'

    def mark_as_on_hold(self, request, queryset):
        queryset.update(status='on_hold')
        self.message_user(request, 'تم تعليق المشاريع')

    mark_as_on_hold.short_description = 'تعليق المشروع'


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'priority_display', 'status_display',
                    'assigned_count', 'due_date', 'is_overdue')
    list_filter = ('priority', 'status', 'due_date')
    search_fields = ('title', 'description', 'project__name')
    date_hierarchy = 'due_date'
    raw_id_fields = ('project',)
    filter_horizontal = ('assigned_to',)
    readonly_fields = ('created_at', 'updated_at', 'completed_at')

    def priority_display(self, obj):
        colors = {
            'low': 'gray',
            'medium': 'blue',
            'high': 'orange',
            'critical': 'red'
        }
        return format_html(
            '<span style="background-color: {}; padding: 3px 8px; border-radius: 3px; color: white;">{}</span>',
            colors.get(obj.priority, 'gray'), obj.get_priority_display()
        )

    priority_display.short_description = 'الأولوية'

    def status_display(self, obj):
        colors = {
            'pending': 'gray',
            'in_progress': 'orange',
            'completed': 'green',
            'cancelled': 'red'
        }
        return format_html(
            '<span style="background-color: {}; padding: 3px 8px; border-radius: 3px; color: white;">{}</span>',
            colors.get(obj.status, 'gray'), obj.get_status_display()
        )

    status_display.short_description = 'الحالة'

    def assigned_count(self, obj):
        return obj.assigned_to.count()

    assigned_count.short_description = 'المكلفون'

    def is_overdue(self, obj):
        from django.utils import timezone
        if obj.status != 'completed' and obj.due_date < timezone.now():
            return format_html('<span style="color: red;">✗</span> متأخرة')
        return format_html('<span style="color: green;">✓</span> في الوقت')

    is_overdue.short_description = 'الموعد النهائي'

    actions = ['mark_as_completed', 'increase_priority']

    def mark_as_completed(self, request, queryset):
        from django.utils import timezone
        queryset.update(status='completed', completed_at=timezone.now())
        self.message_user(request, 'تم إكمال المهام')

    mark_as_completed.short_description = 'تعيين كمكتملة'

    def increase_priority(self, request, queryset):
        for task in queryset:
            if task.priority == 'low':
                task.priority = 'medium'
            elif task.priority == 'medium':
                task.priority = 'high'
            elif task.priority == 'high':
                task.priority = 'critical'
            task.save()
        self.message_user(request, 'تم رفع أولوية المهام')

    increase_priority.short_description = 'رفع الأولوية'