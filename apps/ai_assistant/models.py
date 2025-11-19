from django.db import models
from django.conf import settings
from apps.ideas.models import Idea


class AIConversation(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ai_conversations',
        verbose_name='المستخدم'
    )

    idea = models.ForeignKey(
        Idea,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_conversations',
        verbose_name='الفكرة المرتبطة'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ البدء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخر تحديث')

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'محادثة ذكاء اصطناعي'
        verbose_name_plural = 'محادثات الذكاء الاصطناعي'


class AIMessage(models.Model):
    MESSAGE_ROLES = (
        ('user', 'المستخدم'),
        ('assistant', 'المساعد'),
        ('system', 'النظام'),
    )

    conversation = models.ForeignKey(
        AIConversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='المحادثة'
    )

    role = models.CharField(
        max_length=10,
        choices=MESSAGE_ROLES,
        verbose_name='الدور'
    )

    content = models.TextField(verbose_name='المحتوى')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='وقت الإرسال')

    class Meta:
        ordering = ['created_at']
        verbose_name = 'رسالة ذكاء اصطناعي'
        verbose_name_plural = 'رسائل الذكاء الاصطناعي'


class AIAnalysis(models.Model):
    ANALYSIS_TYPES = (
        ('idea_evaluation', 'تقييم فكرة'),
        ('survey_analysis', 'تحليل استبيان'),
        ('content_summary', 'تلخيص محتوى'),
        ('trend_analysis', 'تحليل اتجاهات'),
        ('strategic_alignment', 'المواءمة الاستراتيجية'),
    )

    analysis_type = models.CharField(
        max_length=20,
        choices=ANALYSIS_TYPES,
        verbose_name='نوع التحليل'
    )

    target_model = models.CharField(max_length=50, verbose_name='النموذج المستهدف')
    target_id = models.IntegerField(verbose_name='معرف الهدف')

    input_data = models.JSONField(verbose_name='البيانات المدخلة')
    output_data = models.JSONField(verbose_name='البيانات المخرجة')

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='ai_analyses',
        verbose_name='طالب التحليل'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التحليل')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'تحليل ذكاء اصطناعي'
        verbose_name_plural = 'تحليلات الذكاء الاصطناعي'