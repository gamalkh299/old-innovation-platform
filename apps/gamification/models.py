from django.db import models
from django.conf import settings


class Badge(models.Model):
    BADGE_TYPES = (
        ('bronze', 'برونزي'),
        ('silver', 'فضي'),
        ('gold', 'ذهبي'),
        ('platinum', 'بلاتيني'),
    )

    name = models.CharField(max_length=100, verbose_name='الاسم')
    description = models.TextField(verbose_name='الوصف')
    icon = models.ImageField(upload_to='badges/', verbose_name='الأيقونة')

    badge_type = models.CharField(
        max_length=10,
        choices=BADGE_TYPES,
        default='bronze',
        verbose_name='النوع'
    )

    points_required = models.IntegerField(default=0, verbose_name='النقاط المطلوبة')

    class Meta:
        ordering = ['points_required']
        verbose_name = 'شارة'
        verbose_name_plural = 'الشارات'

    def __str__(self):
        return self.name


class UserBadge(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='badges',
        verbose_name='المستخدم'
    )
    badge = models.ForeignKey(
        Badge,
        on_delete=models.CASCADE,
        verbose_name='الشارة'
    )
    earned_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الحصول')

    class Meta:
        unique_together = ['user', 'badge']
        verbose_name = 'شارة مستخدم'
        verbose_name_plural = 'شارات المستخدمين'


class Achievement(models.Model):
    ACTION_TYPES = (
        ('post_created', 'إنشاء منشور'),
        ('idea_submitted', 'تقديم فكرة'),
        ('project_completed', 'إكمال مشروع'),
        ('event_attended', 'حضور فعالية'),
        ('comment_made', 'كتابة تعليق'),
        ('badge_earned', 'كسب شارة'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='achievements',
        verbose_name='المستخدم'
    )

    action_type = models.CharField(
        max_length=20,
        choices=ACTION_TYPES,
        verbose_name='نوع الإنجاز'
    )

    points = models.IntegerField(default=0, verbose_name='النقاط المكتسبة')
    description = models.CharField(max_length=200, verbose_name='الوصف')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='التاريخ')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'إنجاز'
        verbose_name_plural = 'الإنجازات'


class Leaderboard(models.Model):
    PERIOD_CHOICES = (
        ('daily', 'يومي'),
        ('weekly', 'أسبوعي'),
        ('monthly', 'شهري'),
        ('yearly', 'سنوي'),
        ('all_time', 'دائم'),
    )

    period = models.CharField(
        max_length=10,
        choices=PERIOD_CHOICES,
        default='monthly',
        verbose_name='الفترة'
    )

    start_date = models.DateField(verbose_name='تاريخ البداية')
    end_date = models.DateField(verbose_name='تاريخ النهاية')

    rankings = models.JSONField(default=dict, verbose_name='الترتيب')

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'لوحة المتصدرين'
        verbose_name_plural = 'لوحات المتصدرين'