from django.db import models
from django.conf import settings
from apps.ideas.models import Idea


class Project(models.Model):
    PROJECT_STATUS = (
        ('planning', 'التخطيط'),
        ('in_progress', 'قيد التنفيذ'),
        ('on_hold', 'معلق'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغى'),
    )

    name = models.CharField(max_length=200, verbose_name='اسم المشروع')
    description = models.TextField(verbose_name='الوصف')

    idea = models.OneToOneField(
        Idea,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='project',
        verbose_name='الفكرة المرتبطة'
    )

    status = models.CharField(
        max_length=20,
        choices=PROJECT_STATUS,
        default='planning',
        verbose_name='الحالة'
    )

    start_date = models.DateField(verbose_name='تاريخ البداية')
    end_date = models.DateField(verbose_name='تاريخ النهاية المتوقع')
    actual_end_date = models.DateField(null=True, blank=True, verbose_name='تاريخ النهاية الفعلي')

    budget = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='الميزانية'
    )

    project_manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='managed_projects',
        verbose_name='مدير المشروع'
    )

    team_members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='project_teams',
        blank=True,
        verbose_name='أعضاء الفريق'
    )

    progress = models.IntegerField(default=0, verbose_name='نسبة الإنجاز')

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'مشروع'
        verbose_name_plural = 'المشاريع'

    def __str__(self):
        return self.name


class Task(models.Model):
    TASK_PRIORITY = (
        ('low', 'منخفضة'),
        ('medium', 'متوسطة'),
        ('high', 'عالية'),
        ('critical', 'حرجة'),
    )

    TASK_STATUS = (
        ('pending', 'معلقة'),
        ('in_progress', 'قيد التنفيذ'),
        ('completed', 'مكتملة'),
        ('cancelled', 'ملغاة'),
    )

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='tasks',
        verbose_name='المشروع'
    )

    title = models.CharField(max_length=200, verbose_name='العنوان')
    description = models.TextField(verbose_name='الوصف')

    priority = models.CharField(
        max_length=10,
        choices=TASK_PRIORITY,
        default='medium',
        verbose_name='الأولوية'
    )

    status = models.CharField(
        max_length=20,
        choices=TASK_STATUS,
        default='pending',
        verbose_name='الحالة'
    )

    assigned_to = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='assigned_tasks',
        blank=True,
        verbose_name='المسند إليهم'
    )

    due_date = models.DateTimeField(verbose_name='تاريخ الاستحقاق')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الإكمال')

    attachments = models.FileField(
        upload_to='tasks/',
        blank=True,
        null=True,
        verbose_name='المرفقات'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        ordering = ['due_date']
        verbose_name = 'مهمة'
        verbose_name_plural = 'المهام'

    def __str__(self):
        return self.title