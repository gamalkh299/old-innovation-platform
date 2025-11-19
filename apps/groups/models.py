# apps/groups/models.py

from django.db import models
from django.conf import settings
from imagekit.models import ProcessedImageField
from imagekit.processors import ResizeToFill


class Group(models.Model):
    """نموذج المجموعة"""
    PRIVACY_CHOICES = (
        ('public', 'عامة'),
        ('private', 'خاصة'),
    )

    name = models.CharField(max_length=100, verbose_name='اسم المجموعة')
    description = models.TextField(verbose_name='الوصف')

    cover_image = ProcessedImageField(
        upload_to='groups/covers/',
        processors=[ResizeToFill(1200, 400)],
        format='JPEG',
        options={'quality': 90},
        blank=True,
        null=True,
        verbose_name='صورة الغلاف'
    )

    privacy = models.CharField(
        max_length=10,
        choices=PRIVACY_CHOICES,
        default='public',
        verbose_name='الخصوصية'
    )

    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_groups',
        verbose_name='المنشئ'
    )

    admins = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='admin_groups',
        blank=True,
        verbose_name='المدراء'
    )

    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='joined_groups',
        blank=True,
        verbose_name='الأعضاء'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    is_trending = models.BooleanField(default=False, verbose_name='رائجة')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'مجموعة'
        verbose_name_plural = 'المجموعات'

    def __str__(self):
        return self.name

    @property
    def member_count(self):
        return self.members.count()

    @property
    def post_count(self):
        return self.group_posts.count()


class GroupPost(models.Model):
    """منشورات المجموعة"""
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name='group_posts',
        verbose_name='المجموعة'
    )

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='الكاتب'
    )

    content = models.TextField(verbose_name='المحتوى')

    image = ProcessedImageField(
        upload_to='groups/posts/',
        processors=[ResizeToFill(1200, 1200)],
        format='JPEG',
        options={'quality': 90},
        blank=True,
        null=True,
        verbose_name='الصورة'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ النشر')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    likes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='liked_group_posts',
        blank=True,
        verbose_name='الإعجابات'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'منشور مجموعة'
        verbose_name_plural = 'منشورات المجموعات'

    def __str__(self):
        return f"{self.author.username} في {self.group.name}: {self.content[:50]}"

    @property
    def likes_count(self):
        return self.likes.count()

    @property
    def comments_count(self):
        return self.comments.count()


class GroupPostComment(models.Model):
    """تعليقات منشورات المجموعة"""

    post = models.ForeignKey(
        GroupPost,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='المنشور'
    )

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='الكاتب'
    )

    content = models.TextField(verbose_name='المحتوى')

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التعليق')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التعديل')

    # Optional: parent for nested comments (replies)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
        verbose_name='الرد على'
    )

    class Meta:
        ordering = ['created_at']  # Oldest first for comments
        verbose_name = 'تعليق'
        verbose_name_plural = 'التعليقات'

    def __str__(self):
        return f'{self.author.username} على {self.post.id}: {self.content[:50]}'

    @property
    def is_reply(self):
        return self.parent is not None


class GroupPostShare(models.Model):
    """مشاركات منشورات المجموعة"""

    PLATFORM_CHOICES = [
        ('internal', 'داخلي'),
        ('facebook', 'فيسبوك'),
        ('twitter', 'تويتر'),
        ('whatsapp', 'واتساب'),
        ('telegram', 'تيليجرام'),
        ('link', 'رابط'),
    ]

    post = models.ForeignKey(
        GroupPost,
        on_delete=models.CASCADE,
        related_name='shares',
        verbose_name='المنشور'
    )

    shared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='تمت المشاركة بواسطة'
    )

    shared_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ المشاركة')

    platform = models.CharField(
        max_length=50,
        choices=PLATFORM_CHOICES,
        default='internal',
        verbose_name='المنصة'
    )

    message = models.TextField(
        blank=True,
        null=True,
        verbose_name='رسالة المشاركة'
    )

    class Meta:
        ordering = ['-shared_at']
        verbose_name = 'مشاركة'
        verbose_name_plural = 'المشاركات'
        # Prevent duplicate shares by same user on same platform
        unique_together = ['post', 'shared_by', 'platform']

    def __str__(self):
        return f'{self.shared_by.username} شارك {self.post.id} على {self.get_platform_display()}'


class GroupJoinRequest(models.Model):
    """طلبات الانضمام للمجموعات الخاصة"""

    STATUS_CHOICES = [
        ('pending', 'قيد الانتظار'),
        ('approved', 'موافق عليه'),
        ('rejected', 'مرفوض'),
    ]

    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name='join_requests',
        verbose_name='المجموعة'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='group_join_requests',
        verbose_name='المستخدم'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='الحالة'
    )

    message = models.TextField(
        blank=True,
        null=True,
        verbose_name='رسالة الطلب'
    )

    requested_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الطلب')
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ المراجعة')

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_join_requests',
        verbose_name='تمت المراجعة بواسطة'
    )

    class Meta:
        ordering = ['-requested_at']
        verbose_name = 'طلب انضمام'
        verbose_name_plural = 'طلبات الانضمام'
        # Prevent duplicate requests
        unique_together = ['group', 'user']

    def __str__(self):
        return f'{self.user.username} -> {self.group.name} ({self.get_status_display()})'