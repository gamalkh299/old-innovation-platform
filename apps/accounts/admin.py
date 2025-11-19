# apps/accounts/admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.db.models import Count, Sum, Q
from django.contrib import messages
from .models import User
import csv
from django.http import HttpResponse
from datetime import datetime


class UserRoleFilter(admin.SimpleListFilter):
    """فلتر مخصص لمستويات المستخدمين"""
    title = _('مستوى المستخدم')
    parameter_name = 'user_role'

    def lookups(self, request, model_admin):
        return User.USER_ROLES

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(role=self.value())
        return queryset


class UserActivityFilter(admin.SimpleListFilter):
    """فلتر النشاط"""
    title = _('حالة النشاط')
    parameter_name = 'activity'

    def lookups(self, request, model_admin):
        return (
            ('active', _('نشط (آخر 30 يوم)')),
            ('inactive', _('غير نشط')),
            ('online', _('متصل الآن')),
        )

    def queryset(self, request, queryset):
        from datetime import timedelta
        from django.utils import timezone

        if self.value() == 'active':
            date_threshold = timezone.now() - timedelta(days=30)
            return queryset.filter(last_seen__gte=date_threshold)
        elif self.value() == 'inactive':
            date_threshold = timezone.now() - timedelta(days=30)
            return queryset.filter(last_seen__lt=date_threshold)
        elif self.value() == 'online':
            return queryset.filter(is_online=True)
        return queryset


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """واجهة إدارة المستخدمين المخصصة والشاملة"""

    # عرض القائمة
    list_display = (
        'avatar_tag',
        'username',
        'get_colored_full_name',
        'email',
        'get_role_badge',
        'job_title',
        'department',
        'get_points_display',
        'get_level_display',
        'is_online_display',
        'get_stats_display',
        'is_staff',
        'date_joined'
    )

    list_filter = (
        UserRoleFilter,
        UserActivityFilter,
        'is_staff',
        'is_superuser',
        'is_active',
        'department',
        'level',
        'email_notifications',
        'push_notifications',
        ('date_joined', admin.DateFieldListFilter),
        ('last_seen', admin.DateFieldListFilter),
    )

    search_fields = (
        'username',
        'first_name',
        'last_name',
        'email',
        'job_title',
        'department',
        'employee_id',
        'phone',
    )

    ordering = ('-date_joined',)

    # تخصيص العرض في النموذج
    fieldsets = (
        (None, {
            'fields': ('username', 'password')
        }),
        (_('المعلومات الشخصية'), {
            'fields': (
                ('first_name', 'last_name'),
                'email',
                'phone',
                'bio',
                'avatar_preview',
                'avatar',
                'cover_image',
            )
        }),
        (_('المعلومات الوظيفية'), {
            'fields': (
                'role',
                'employee_id',
                'job_title',
                'department',
                'innovation_join_date',
            ),
            'classes': ('wide',)
        }),
        (_('نظام التلعيب'), {
            'fields': (
                ('points', 'level'),
                'get_achievements_display',
                'get_badges_display',
            ),
            'classes': ('collapse',)
        }),
        (_('الصلاحيات المتقدمة'), {
            'fields': (
                'is_active',
                'is_staff',
                'is_superuser',
                'can_approve_ideas',
                'can_manage_committees',
                'can_view_reports',
                'groups',
                'user_permissions',
            ),
            'classes': ('collapse',)
        }),
        (_('الحالة والنشاط'), {
            'fields': (
                'is_online',
                'last_seen',
                'get_activity_summary',
                'get_followers_display',
                'get_following_display',
            )
        }),
        (_('الإعدادات'), {
            'fields': (
                'email_notifications',
                'push_notifications',
            )
        }),
        (_('تواريخ مهمة'), {
            'fields': (
                'last_login',
                'date_joined',
            )
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username',
                'email',
                'password1',
                'password2',
            ),
        }),
        (_('المعلومات الأساسية'), {
            'fields': (
                ('first_name', 'last_name'),
                'role',
                'job_title',
                'department',
                'employee_id',
            )
        }),
    )

    readonly_fields = (
        'last_seen',
        'date_joined',
        'last_login',
        'avatar_preview',
        'get_achievements_display',
        'get_badges_display',
        'get_activity_summary',
        'get_followers_display',
        'get_following_display',
    )

    # الإجراءات المخصصة
    actions = [
        'reset_points',
        'set_offline',
        'set_online',
        'promote_to_committee',
        'promote_to_executive',
        'export_as_csv',
        'send_notification',
        'activate_users',
        'deactivate_users',
    ]

    # تخصيص العرض في القائمة
    def avatar_tag(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" width="30" height="30" style="border-radius: 50%;" />',
                obj.avatar.url
            )
        return format_html(
            '<div style="width:30px;height:30px;border-radius:50%;background:linear-gradient(135deg,#667eea,#764ba2);display:flex;align-items:center;justify-content:center;color:white;font-weight:bold;">{}</div>',
            obj.username[0].upper()
        )

    avatar_tag.short_description = ''

    def get_colored_full_name(self, obj):
        name = obj.get_full_name() or obj.username
        if obj.is_superuser:
            return format_html('<strong style="color: #d63031;">{}</strong>', name)
        elif obj.role == 'executive':
            return format_html('<strong style="color: #0984e3;">{}</strong>', name)
        elif obj.role == 'committee':
            return format_html('<strong style="color: #00b894;">{}</strong>', name)
        return name

    get_colored_full_name.short_description = 'الاسم'
    get_colored_full_name.admin_order_field = 'first_name'

    def get_role_badge(self, obj):
        colors = {
            'admin': '#d63031',
            'executive': '#0984e3',
            'committee': '#00b894',
            'employee': '#636e72'
        }
        color = colors.get(obj.role, '#636e72')
        return format_html(
            '<span style="background:{}; color:white; padding:3px 10px; border-radius:15px; font-size:11px; font-weight:600;">{}</span>',
            color,
            obj.get_role_display()
        )

    get_role_badge.short_description = 'المستوى'

    def get_points_display(self, obj):
        return format_html(
            '<span style="color: #f39c12; font-weight: bold;">⭐ {}</span>',
            obj.points
        )

    get_points_display.short_description = 'النقاط'
    get_points_display.admin_order_field = 'points'

    def get_level_display(self, obj):
        level_colors = {
            1: '#95a5a6',
            2: '#3498db',
            3: '#9b59b6',
            4: '#e74c3c',
            5: '#f39c12',
        }
        color = level_colors.get(min(obj.level, 5), '#f39c12')
        return format_html(
            '<span style="background:{}; color:white; padding:2px 8px; border-radius:10px; font-size:11px;">مستوى {}</span>',
            color,
            obj.level
        )

    get_level_display.short_description = 'المستوى'
    get_level_display.admin_order_field = 'level'

    def is_online_display(self, obj):
        if obj.is_online:
            return format_html(
                '<span style="color: #27ae60; font-size: 16px;">●</span> <small>متصل</small>'
            )
        return format_html(
            '<span style="color: #95a5a6; font-size: 16px;">●</span> <small>غير متصل</small>'
        )

    is_online_display.short_description = 'الحالة'

    def get_stats_display(self, obj):
        # حساب الإحصائيات
        ideas_count = 0
        projects_count = 0

        try:
            ideas_count = obj.submitted_ideas.count()
        except:
            pass

        try:
            from apps.projects.models import Project
            projects_count = Project.objects.filter(
                Q(manager=obj) | Q(team_members=obj)
            ).distinct().count()
        except:
            pass

        return format_html(
            '<div style="font-size:11px;">'
            '<span title="الأفكار">💡 {}</span> | '
            '<span title="المشاريع">📁 {}</span> | '
            '<span title="المتابعون">👥 {}</span>'
            '</div>',
            ideas_count,
            projects_count,
            obj.get_followers_count()
        )

    get_stats_display.short_description = 'الإحصائيات'

    # حقول للعرض في النموذج
    def avatar_preview(self, obj):
        if obj.avatar:
            return mark_safe(
                f'<img src="{obj.avatar.url}" width="100" height="100" '
                f'style="border-radius: 50%; border: 3px solid #ddd;" />'
            )
        return "لا توجد صورة"

    avatar_preview.short_description = 'معاينة الصورة'

    def get_achievements_display(self, obj):
        try:
            from apps.gamification.models import Achievement
            achievements = Achievement.objects.filter(user=obj).count()
            return format_html(
                '<span style="color: #e74c3c;">🏆 {} إنجاز</span>',
                achievements
            )
        except:
            return "غير متاح"

    get_achievements_display.short_description = 'الإنجازات'

    def get_badges_display(self, obj):
        try:
            badges_count = obj.badges.count()
            return format_html(
                '<span style="color: #f39c12;">🎖️ {} شارة</span>',
                badges_count
            )
        except:
            return "غير متاح"

    get_badges_display.short_description = 'الشارات'

    def get_activity_summary(self, obj):
        from django.utils import timezone
        from datetime import timedelta

        now = timezone.now()
        last_seen = obj.last_seen

        if obj.is_online:
            status = format_html('<span style="color:green;">متصل الآن</span>')
        elif (now - last_seen) < timedelta(hours=1):
            status = format_html('<span style="color:orange;">منذ أقل من ساعة</span>')
        elif (now - last_seen) < timedelta(days=1):
            status = format_html('<span style="color:#3498db;">اليوم</span>')
        elif (now - last_seen) < timedelta(days=7):
            status = format_html('<span style="color:#9b59b6;">هذا الأسبوع</span>')
        else:
            status = format_html('<span style="color:#95a5a6;">{}</span>', last_seen.strftime('%Y-%m-%d'))

        return status

    get_activity_summary.short_description = 'آخر نشاط'

    def get_followers_display(self, obj):
        count = obj.get_followers_count()
        return format_html(
            '<span style="color: #3498db;">👥 {} متابع</span>',
            count
        )

    get_followers_display.short_description = 'المتابعون'

    def get_following_display(self, obj):
        count = obj.get_following_count()
        return format_html(
            '<span style="color: #9b59b6;">👤 يتابع {}</span>',
            count
        )

    get_following_display.short_description = 'يتابع'

    # الإجراءات المخصصة
    def reset_points(self, request, queryset):
        count = queryset.update(points=0, level=1)
        self.message_user(
            request,
            f'تم إعادة تعيين النقاط لـ {count} مستخدم',
            messages.SUCCESS
        )

    reset_points.short_description = '🔄 إعادة تعيين النقاط'

    def set_offline(self, request, queryset):
        count = queryset.update(is_online=False)
        self.message_user(
            request,
            f'تم تعيين {count} مستخدم كغير متصل',
            messages.SUCCESS
        )

    set_offline.short_description = '🔴 تعيين كغير متصل'

    def set_online(self, request, queryset):
        count = queryset.update(is_online=True)
        self.message_user(
            request,
            f'تم تعيين {count} مستخدم كمتصل',
            messages.SUCCESS
        )

    set_online.short_description = '🟢 تعيين كمتصل'

    def promote_to_committee(self, request, queryset):
        count = queryset.filter(role='employee').update(role='committee')
        self.message_user(
            request,
            f'تم ترقية {count} مستخدم إلى عضو لجنة',
            messages.SUCCESS
        )

    promote_to_committee.short_description = '⬆️ ترقية لعضو لجنة'

    def promote_to_executive(self, request, queryset):
        count = queryset.filter(role__in=['employee', 'committee']).update(
            role='executive',
            can_approve_ideas=True,
            can_manage_committees=True,
            can_view_reports=True
        )
        self.message_user(
            request,
            f'تم ترقية {count} مستخدم إلى مدير تنفيذي',
            messages.SUCCESS
        )

    promote_to_executive.short_description = '⭐ ترقية لمدير تنفيذي'

    def export_as_csv(self, request, queryset):
        """تصدير البيانات كملف CSV"""
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="users_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        response.write('\ufeff'.encode('utf8'))  # BOM for Excel

        writer = csv.writer(response)
        writer.writerow([
            'الاسم',
            'اسم المستخدم',
            'البريد الإلكتروني',
            'المستوى',
            'القسم',
            'المسمى الوظيفي',
            'النقاط',
            'المستوى',
            'تاريخ الانضمام'
        ])

        for user in queryset:
            writer.writerow([
                user.get_full_name(),
                user.username,
                user.email,
                user.get_role_display(),
                user.department,
                user.job_title,
                user.points,
                user.level,
                user.date_joined.strftime('%Y-%m-%d')
            ])

        return response

    export_as_csv.short_description = '📥 تصدير كـ CSV'

    def send_notification(self, request, queryset):
        """إرسال إشعار للمستخدمين المحددين"""
        count = queryset.count()
        # هنا يمكنك إضافة كود إرسال الإشعارات
        self.message_user(
            request,
            f'سيتم إرسال إشعار إلى {count} مستخدم',
            messages.INFO
        )

    send_notification.short_description = '📧 إرسال إشعار'

    def activate_users(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(
            request,
            f'تم تفعيل {count} مستخدم',
            messages.SUCCESS
        )

    activate_users.short_description = '✅ تفعيل المستخدمين'

    def deactivate_users(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(
            request,
            f'تم إلغاء تفعيل {count} مستخدم',
            messages.WARNING
        )

    deactivate_users.short_description = '❌ إلغاء التفعيل'

    # تخصيص صلاحيات العرض
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        # يمكن للمدراء التنفيذيين رؤية موظفي أقسامهم فقط
        if not request.user.is_superuser and hasattr(request.user, 'role'):
            if request.user.role == 'executive':
                return qs.filter(department=request.user.department)
        return qs

    def has_delete_permission(self, request, obj=None):
        # فقط المدراء يمكنهم حذف المستخدمين
        if request.user.is_superuser:
            return True
        return False

    def save_model(self, request, obj, form, change):
        """تخصيص حفظ النموذج"""
        if not change:  # مستخدم جديد
            # إضافة رسالة ترحيب
            messages.success(
                request,
                f'تم إنشاء حساب المستخدم {obj.username} بنجاح!'
            )
        super().save_model(request, obj, form, change)

    # تخصيص واجهة الإدارة
    class Media:
        css = {
            'all': ('admin/css/custom_admin.css',)
        }
        js = ('admin/js/custom_admin.js',)

# تسجيل نماذج إضافية إذا لزم الأمر
# admin.site.register(AnotherModel, AnotherModelAdmin)