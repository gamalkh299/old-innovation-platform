# apps/accounts/models.py

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """نموذج المستخدم المخصص مع مستويات الصلاحيات"""

    # مستويات المستخدمين
    USER_ROLES = (
        ('admin', 'مدير النظام'),
        ('executive', 'مدير تنفيذي ابتكار'),
        ('committee', 'عضو لجنة ابتكار'),
        ('employee', 'موظف'),
    )

    # حقل المستوى/الدور
    role = models.CharField(
        max_length=20,
        choices=USER_ROLES,
        default='employee',
        verbose_name='مستوى المستخدم'
    )

    # حقول إضافية
    bio = models.TextField(max_length=500, blank=True, verbose_name='نبذة تعريفية')
    job_title = models.CharField(max_length=100, blank=True, verbose_name='المسمى الوظيفي')
    department = models.CharField(max_length=100, blank=True, verbose_name='القسم')
    phone = models.CharField(max_length=20, blank=True, verbose_name='رقم الهاتف')
    employee_id = models.CharField(max_length=50, blank=True, unique=True, null=True, verbose_name='رقم الموظف')

    # تاريخ الانضمام للابتكار
    innovation_join_date = models.DateField(null=True, blank=True, verbose_name='تاريخ الانضمام للابتكار')

    # صور الملف الشخصي
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        verbose_name='الصورة الشخصية'
    )
    cover_image = models.ImageField(
        upload_to='covers/',
        blank=True,
        null=True,
        verbose_name='صورة الغلاف'
    )

    # نظام النقاط والمستوى
    points = models.IntegerField(default=0, verbose_name='النقاط')
    level = models.IntegerField(default=1, verbose_name='المستوى')

    # صلاحيات إضافية للمدراء التنفيذيين
    can_approve_ideas = models.BooleanField(default=False, verbose_name='يمكنه الموافقة على الأفكار')
    can_manage_committees = models.BooleanField(default=False, verbose_name='يمكنه إدارة اللجان')
    can_view_reports = models.BooleanField(default=False, verbose_name='يمكنه عرض التقارير')

    # الحالة
    is_online = models.BooleanField(default=False, verbose_name='متصل')
    last_seen = models.DateTimeField(auto_now=True, verbose_name='آخر ظهور')
    is_active = models.BooleanField(default=True, verbose_name='نشط')

    # المتابعون - علاقة صحيحة
    followers = models.ManyToManyField(
        'self',
        symmetrical=False,
        related_name='following',
        blank=True,
        verbose_name='المتابعون'
    )

    # الإعدادات
    email_notifications = models.BooleanField(default=True, verbose_name='إشعارات البريد')
    push_notifications = models.BooleanField(default=True, verbose_name='الإشعارات الفورية')

    # إضافة related_name لحل مشكلة التعارض مع auth.User
    groups = models.ManyToManyField(
        'auth.Group',
        related_name='custom_user_set',
        blank=True,
        help_text='The groups this user belongs to.',
        verbose_name='groups'
    )

    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='custom_user_set',
        blank=True,
        help_text='Specific permissions for this user.',
        verbose_name='user permissions'
    )

    class Meta:
        verbose_name = 'مستخدم'
        verbose_name_plural = 'المستخدمون'
        swappable = 'AUTH_USER_MODEL'

    def __str__(self):
        return f"{self.get_full_name() or self.username} - {self.get_role_display()}"

    def get_followers_count(self):
        """عدد المتابعين"""
        return self.followers.count()

    def get_following_count(self):
        """عدد الأشخاص الذين يتابعهم المستخدم"""
        return self.following.count()

    def is_following(self, user):
        """التحقق من متابعة مستخدم معين"""
        return self.following.filter(id=user.id).exists()

    def follow(self, user):
        """متابعة مستخدم"""
        user.followers.add(self)

    def unfollow(self, user):
        """إلغاء متابعة مستخدم"""
        user.followers.remove(self)

    # دوال للتحقق من المستوى
    def is_admin(self):
        """التحقق من كون المستخدم مدير نظام"""
        return self.role == 'admin' or self.is_superuser

    def is_executive(self):
        """التحقق من كون المستخدم مدير تنفيذي ابتكار"""
        return self.role == 'executive' or self.is_admin()

    def is_committee_member(self):
        """التحقق من كون المستخدم عضو لجنة ابتكار"""
        return self.role in ['committee', 'executive'] or self.is_admin()

    def is_employee(self):
        """التحقق من كون المستخدم موظف عادي"""
        return self.role == 'employee'

    def get_dashboard_url(self):
        """الحصول على رابط لوحة التحكم حسب المستوى"""
        if self.is_admin():
            #return '/admin/dashboard/'
            return '/dashboard/'
        elif self.role == 'executive':
            return '/dashboard/'
        elif self.role == 'committee':
            return '/dashboard/'
        else:
            return '/dashboard/'

    def get_permissions_list(self):
        """الحصول على قائمة الصلاحيات حسب المستوى"""
        permissions = []

        if self.is_admin():
            permissions = [
                'إدارة كاملة للنظام',
                'إدارة المستخدمين',
                'عرض جميع التقارير',
                'إدارة الإعدادات',
                'الموافقة النهائية على الأفكار'
            ]
        elif self.role == 'executive':
            permissions = [
                'إدارة اللجان',
                'الموافقة على الأفكار',
                'عرض التقارير التنفيذية',
                'تقييم الأفكار المتقدمة',
                'إدارة الفعاليات'
            ]
        elif self.role == 'committee':
            permissions = [
                'تقييم الأفكار',
                'عرض تقارير اللجنة',
                'التصويت على الأفكار',
                'إضافة تعليقات تقييمية'
            ]
        else:  # employee
            permissions = [
                'تقديم الأفكار',
                'عرض الأفكار الخاصة',
                'المشاركة في المناقشات',
                'متابعة حالة الأفكار'
            ]

        return permissions

    def save(self, *args, **kwargs):
        """تحديث الصلاحيات بناءً على المستوى"""
        if self.role == 'executive':
            self.can_approve_ideas = True
            self.can_manage_committees = True
            self.can_view_reports = True
        elif self.role == 'committee':
            self.can_approve_ideas = False
            self.can_manage_committees = False
            self.can_view_reports = True
        elif self.role == 'admin':
            self.can_approve_ideas = True
            self.can_manage_committees = True
            self.can_view_reports = True
            self.is_staff = True
        else:  # employee
            self.can_approve_ideas = False
            self.can_manage_committees = False
            self.can_view_reports = False

        super().save(*args, **kwargs)