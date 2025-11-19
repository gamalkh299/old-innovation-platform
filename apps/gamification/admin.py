# =====================================
# apps/gamification/admin.py
# =====================================

from django.contrib import admin
from django.utils.html import format_html
from .models import Badge, UserBadge, Achievement, Leaderboard


@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ('name', 'badge_type_display', 'points_required', 'users_count')
    list_filter = ('badge_type',)
    search_fields = ('name', 'description')
    ordering = ('points_required',)

    def badge_type_display(self, obj):
        colors = {
            'bronze': '#CD7F32',
            'silver': '#C0C0C0',
            'gold': '#FFD700',
            'platinum': '#E5E4E2'
        }
        return format_html(
            '<span style="background-color: {}; padding: 3px 10px; border-radius: 3px; color: black;">{}</span>',
            colors.get(obj.badge_type, 'gray'), obj.get_badge_type_display()
        )

    badge_type_display.short_description = 'النوع'

    def users_count(self, obj):
        return UserBadge.objects.filter(badge=obj).count()

    users_count.short_description = 'عدد الحاصلين'


@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ('user', 'badge', 'badge_type', 'earned_at')
    list_filter = ('badge__badge_type', 'earned_at')
    search_fields = ('user__username', 'badge__name')
    raw_id_fields = ('user', 'badge')
    readonly_fields = ('earned_at',)

    def badge_type(self, obj):
        return obj.badge.get_badge_type_display()

    badge_type.short_description = 'نوع الشارة'


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ('user', 'action_type', 'points', 'description', 'created_at')
    list_filter = ('action_type', 'created_at')
    search_fields = ('user__username', 'description')
    date_hierarchy = 'created_at'
    raw_id_fields = ('user',)
    readonly_fields = ('created_at',)

    actions = ['double_points']

    def double_points(self, request, queryset):
        for achievement in queryset:
            achievement.points *= 2
            achievement.save()
            achievement.user.points += achievement.points
            achievement.user.save()
        self.message_user(request, 'تم مضاعفة النقاط')

    double_points.short_description = 'مضاعفة النقاط'


@admin.register(Leaderboard)
class LeaderboardAdmin(admin.ModelAdmin):
    list_display = ('period', 'start_date', 'end_date', 'top_users', 'created_at')
    list_filter = ('period', 'created_at')
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'rankings')

    def top_users(self, obj):
        if obj.rankings:
            top_3 = list(obj.rankings.values())[:3]
            names = [user.get('username', 'Unknown') for user in top_3]
            return ', '.join(names)
        return 'لا يوجد'

    top_users.short_description = 'أفضل 3 مستخدمين'