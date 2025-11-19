from django.db import models
from django.conf import settings


class Conversation(models.Model):
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='conversations',
        verbose_name='المشاركون'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخر تحديث')

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'محادثة'
        verbose_name_plural = 'المحادثات'

    def get_last_message(self):
        return self.messages.first()


class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='المحادثة'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        verbose_name='المرسل'
    )
    content = models.TextField(verbose_name='المحتوى')

    image = models.ImageField(
        upload_to='messages/',
        blank=True,
        null=True,
        verbose_name='الصورة'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='وقت الإرسال')
    is_read = models.BooleanField(default=False, verbose_name='مقروءة')

    read_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='read_messages',
        blank=True,
        verbose_name='قرأها'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'رسالة'
        verbose_name_plural = 'الرسائل'