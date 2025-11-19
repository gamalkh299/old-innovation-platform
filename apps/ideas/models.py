# apps/ideas/models.py

from django.db import models
from django.conf import settings
from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator

User = get_user_model()


class IdeaCategory(models.Model):
    """فئة الفكرة"""
    name = models.CharField(max_length=100, verbose_name='الاسم')
    description = models.TextField(blank=True, verbose_name='الوصف')
    icon = models.CharField(max_length=50, blank=True, verbose_name='الأيقونة')
    color = models.CharField(max_length=7, default='#007bff', verbose_name='اللون')

    class Meta:
        verbose_name = 'فئة فكرة'
        verbose_name_plural = 'فئات الأفكار'

    def __str__(self):
        return self.name


class IdeaTag(models.Model):
    """وسم للأفكار - بديل عن django-taggit"""
    name = models.CharField(max_length=50, unique=True, verbose_name='الوسم')
    slug = models.SlugField(max_length=50, unique=True, verbose_name='الاسم المختصر')

    class Meta:
        verbose_name = 'وسم'
        verbose_name_plural = 'الوسوم'

    def __str__(self):
        return self.name


class Idea(models.Model):
    """نموذج الفكرة"""
    IDEA_STATUS = (
        ('draft', 'مسودة'),
        ('submitted', 'مقدمة'),
        ('under_review', 'قيد المراجعة'),
        ('approved', 'معتمدة'),
        ('rejected', 'مرفوضة'),
        ('in_progress', 'قيد التنفيذ'),
        ('completed', 'مكتملة'),
    )

    IDEA_TYPES = (
        ('product', 'منتج'),
        ('service', 'خدمة'),
        ('process', 'إجراء إداري'),
        ('technology', 'تقنية'),
        ('other', 'أخرى'),
    )

    title = models.CharField(max_length=200, verbose_name='العنوان')
    description = models.TextField(verbose_name='الوصف')
    problem_statement = models.TextField(verbose_name='بيان المشكلة', blank=True)
    proposed_solution = models.TextField(verbose_name='الحل المقترح', blank=True)
    expected_impact = models.TextField(verbose_name='الأثر المتوقع', blank=True)

    category = models.ForeignKey(
        IdeaCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ideas',
        verbose_name='الفئة'
    )

    idea_type = models.CharField(
        max_length=20,
        choices=IDEA_TYPES,
        default='other',
        verbose_name='نوع الفكرة'
    )

    status = models.CharField(
        max_length=20,
        choices=IDEA_STATUS,
        default='draft',
        verbose_name='الحالة'
    )

    submitter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submitted_ideas',
        verbose_name='المقدم'
    )

    contributors = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='contributed_ideas',
        blank=True,
        verbose_name='المساهمون'
    )

    # استخدام علاقة ManyToMany بدلاً من TaggableManager
    tags = models.ManyToManyField(
        IdeaTag,
        blank=True,
        related_name='ideas',
        verbose_name='الوسوم'
    )

    attachments = models.FileField(
        upload_to='ideas/attachments/',
        blank=True,
        null=True,
        verbose_name='المرفقات'
    )

    upvotes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='upvoted_ideas',
        blank=True,
        verbose_name='التصويت الإيجابي'
    )

    downvotes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='downvoted_ideas',
        blank=True,
        verbose_name='التصويت السلبي'
    )

    ai_score = models.FloatField(null=True, blank=True, default=None, verbose_name='تقييم الذكاء الاصطناعي')
    ai_feedback = models.TextField(blank=True, verbose_name='ملاحظات الذكاء الاصطناعي')

    is_intellectual_property = models.BooleanField(
        default=False,
        verbose_name='ملكية فكرية'
    )
    ip_registration_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='تاريخ تسجيل الملكية الفكرية'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'فكرة'
        verbose_name_plural = 'الأفكار'

    def __str__(self):
        return self.title

    @property
    def vote_score(self):
        return self.upvotes.count() - self.downvotes.count()


class IdeaComment(models.Model):
    """تعليق على الفكرة"""
    idea = models.ForeignKey(
        Idea,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='الفكرة'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='الكاتب'
    )
    content = models.TextField(verbose_name='التعليق')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التعليق')

    class Meta:
        ordering = ['created_at']
        verbose_name = 'تعليق على فكرة'
        verbose_name_plural = 'التعليقات على الأفكار'

    def __str__(self):
        return f'{self.author.username} - {self.idea.title}'


class IdeaAIEvaluation(models.Model):
    """نموذج تقييم الأفكار بالذكاء الاصطناعي"""

    idea = models.ForeignKey(
        'Idea',
        on_delete=models.CASCADE,
        related_name='ai_evaluations',
        verbose_name='الفكرة'
    )

    evaluator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='idea_evaluations',
        verbose_name='المقيّم'
    )

    # النتائج الرئيسية
    total_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='النتيجة الإجمالية'
    )

    impact_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='نتيجة الأثر المتوقع'
    )

    feasibility_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='نتيجة القابلية والنطاق'
    )

    innovation_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='نتيجة الابتكار'
    )

    # تفاصيل التقييم
    criteria_config = models.JSONField(
        default=dict,
        verbose_name='إعدادات المعايير'
    )

    detailed_results = models.JSONField(
        default=dict,
        verbose_name='النتائج التفصيلية'
    )

    recommendations = models.TextField(
        blank=True,
        verbose_name='التوصيات'
    )

    executive_summary = models.TextField(
        blank=True,
        verbose_name='الملخص التنفيذي'
    )

    # معلومات التقييم
    model_used = models.CharField(
        max_length=50,
        default='gpt-3.5-turbo',
        verbose_name='نموذج AI المستخدم'
    )

    language = models.CharField(
        max_length=10,
        default='ar',
        choices=[
            ('ar', 'العربية'),
            ('en', 'English')
        ],
        verbose_name='لغة التقييم'
    )

    evaluation_time = models.FloatField(
        null=True,
        blank=True,
        verbose_name='وقت التقييم (ثانية)'
    )

    # التواريخ
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاريخ التقييم'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخر تحديث'
    )

    class Meta:
        verbose_name = 'تقييم AI للفكرة'
        verbose_name_plural = 'تقييمات AI للأفكار'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['idea', '-created_at']),
            models.Index(fields=['evaluator', '-created_at']),
        ]

    def __str__(self):
        return f"تقييم {self.idea.title} - {self.total_score}%"

    def get_score_category(self):
        """الحصول على تصنيف النتيجة"""
        if self.total_score >= 80:
            return 'ممتاز'
        elif self.total_score >= 60:
            return 'جيد'
        elif self.total_score >= 40:
            return 'مقبول'
        else:
            return 'يحتاج تحسين'

    def get_score_color(self):
        """الحصول على لون النتيجة"""
        if self.total_score >= 80:
            return 'success'
        elif self.total_score >= 60:
            return 'warning'
        elif self.total_score >= 40:
            return 'orange'
        else:
            return 'danger'


class ManualEvaluation(models.Model):
    """نموذج التقييم اليدوي للأفكار"""

    idea = models.ForeignKey(
        'Idea',
        on_delete=models.CASCADE,
        related_name='manual_evaluations',
        verbose_name='الفكرة'
    )

    evaluator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='manual_idea_evaluations',
        verbose_name='المقيّم'
    )

    # النتائج الرئيسية
    total_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='النتيجة الإجمالية'
    )

    # نتائج المعايير الرئيسية
    impact_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='نتيجة الأثر المتوقع'
    )

    feasibility_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='نتيجة القابلية والنطاق'
    )

    innovation_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='نتيجة الابتكار'
    )

    # التفاصيل الفرعية للأثر المتوقع
    impact_vision_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='مشروعية الفكرة والتوافق مع الرؤية',
        default=70
    )

    impact_goals_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='تحقيق الأهداف الإستراتيجية',
        default=70
    )

    impact_challenges_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='معالجة التحديات',
        default=70
    )

    impact_feedback = models.TextField(
        blank=True,
        verbose_name='ملاحظات على الأثر المتوقع'
    )

    # التفاصيل الفرعية للقابلية والنطاق
    feasibility_resources_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='توفر الموارد',
        default=70
    )

    feasibility_scalability_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='قابلية التطبيق على مجالات أخرى',
        default=70
    )

    feasibility_speed_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='سرعة التطبيق',
        default=70
    )

    feasibility_feedback = models.TextField(
        blank=True,
        verbose_name='ملاحظات على القابلية والنطاق'
    )

    # التفاصيل الفرعية للابتكار
    innovation_novelty_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='الجدة والاستثنائية',
        default=70
    )

    innovation_sustainability_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='استمرارية التطبيق',
        default=70
    )

    innovation_transformation_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='التغيير الجذري',
        default=70
    )

    innovation_feedback = models.TextField(
        blank=True,
        verbose_name='ملاحظات على الابتكار'
    )

    # القرار والملاحظات العامة
    status = models.CharField(
        max_length=20,
        choices=Idea.IDEA_STATUS,
        default='under_review',
        verbose_name='حالة الفكرة'
    )

    overall_feedback = models.TextField(
        blank=True,
        verbose_name='الملاحظات والتوصيات العامة'
    )

    # مقارنة مع تقييم AI إن وجد
    ai_evaluation_reference = models.ForeignKey(
        'IdeaAIEvaluation',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='manual_evaluations',
        verbose_name='مرجع تقييم AI'
    )

    evaluation_type = models.CharField(
        max_length=20,
        choices=[
            ('initial', 'تقييم أولي'),
            ('final', 'تقييم نهائي'),
            ('review', 'مراجعة'),
        ],
        default='final',
        verbose_name='نوع التقييم'
    )

    # التواريخ
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاريخ التقييم'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخر تحديث'
    )

    class Meta:
        verbose_name = 'تقييم يدوي للفكرة'
        verbose_name_plural = 'التقييمات اليدوية للأفكار'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['idea', '-created_at']),
            models.Index(fields=['evaluator', '-created_at']),
        ]

    def __str__(self):
        return f"تقييم يدوي: {self.idea.title} - {self.total_score}%"

    def calculate_scores(self):
        """حساب النتائج الإجمالية للمعايير"""
        # حساب نتيجة الأثر المتوقع
        self.impact_score = (
                self.impact_vision_score * 0.4 +
                self.impact_goals_score * 0.4 +
                self.impact_challenges_score * 0.2
        )

        # حساب نتيجة القابلية والنطاق
        self.feasibility_score = (
                self.feasibility_resources_score * 0.4 +
                self.feasibility_scalability_score * 0.2 +
                self.feasibility_speed_score * 0.4
        )

        # حساب نتيجة الابتكار
        self.innovation_score = (
                self.innovation_novelty_score * 0.3 +
                self.innovation_sustainability_score * 0.3 +
                self.innovation_transformation_score * 0.4
        )

        # حساب النتيجة الكلية
        self.total_score = (
                self.impact_score * 0.4 +
                self.feasibility_score * 0.3 +
                self.innovation_score * 0.3
        )

    def save(self, *args, **kwargs):
        """حساب النتائج قبل الحفظ"""
        self.calculate_scores()
        super().save(*args, **kwargs)

    def get_score_category(self):
        """الحصول على تصنيف النتيجة"""
        if self.total_score >= 80:
            return 'ممتاز'
        elif self.total_score >= 60:
            return 'جيد'
        elif self.total_score >= 40:
            return 'مقبول'
        else:
            return 'يحتاج تحسين'

    def get_comparison_with_ai(self):
        """مقارنة مع تقييم AI إن وجد"""
        if self.ai_evaluation_reference:
            return {
                'total_difference': self.total_score - self.ai_evaluation_reference.total_score,
                'impact_difference': self.impact_score - self.ai_evaluation_reference.impact_score,
                'feasibility_difference': self.feasibility_score - self.ai_evaluation_reference.feasibility_score,
                'innovation_difference': self.innovation_score - self.ai_evaluation_reference.innovation_score,
            }
        return None