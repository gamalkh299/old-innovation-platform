# apps/events/forms.py

from django import forms
from django.utils import timezone
from django.core.exceptions import ValidationError
from datetime import datetime, timedelta
from .models import Event, Competition, Team


class EventForm(forms.ModelForm):
    """نموذج إنشاء وتعديل الفعاليات"""

    # حقول إضافية
    tags = forms.CharField(
        max_length=500,
        required=False,
        widget=forms.HiddenInput(),
        help_text="الوسوم مفصولة بفاصلة"
    )

    registration_required = forms.BooleanField(
        required=False,
        initial=True,
        label="يتطلب التسجيل المسبق"
    )

    approval_required = forms.BooleanField(
        required=False,
        label="يتطلب موافقة المنظم على التسجيل"
    )

    certificates_available = forms.BooleanField(
        required=False,
        label="توفير شهادات حضور"
    )

    recording_available = forms.BooleanField(
        required=False,
        label="سيتم تسجيل الفعالية"
    )

    location_type = forms.ChoiceField(
        choices=[
            ('physical', 'مكان فعلي'),
            ('online', 'أونلاين'),
            ('hybrid', 'هجين')
        ],
        initial='physical',
        label="نوع المكان"
    )

    fee = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        initial=0,
        min_value=0,
        label="رسوم المشاركة",
        help_text="اتركه 0 للفعاليات المجانية"
    )

    target_audience = forms.ChoiceField(
        choices=[
            ('all', 'الجميع'),
            ('students', 'الطلاب'),
            ('professionals', 'المحترفون'),
            ('entrepreneurs', 'رواد الأعمال'),
            ('developers', 'المطورون'),
            ('designers', 'المصممون')
        ],
        initial='all',
        label="الفئة المستهدفة"
    )

    speaker_bio = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        label="نبذة عن المتحدث"
    )

    requirements = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        label="المتطلبات والتحضيرات"
    )

    laptop_required = forms.BooleanField(
        required=False,
        label="يتطلب إحضار حاسوب محمول"
    )

    prerequisites = forms.BooleanField(
        required=False,
        label="يتطلب معرفة مسبقة"
    )

    class Meta:
        model = Event
        fields = [
            'title', 'event_type', 'description', 'banner',
            'start_date', 'end_date', 'location', 'speaker',
            'max_participants'
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'أدخل عنوان واضح وجذاب للفعالية',
                'maxlength': 200
            }),
            'event_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'اكتب وصفاً تفصيلياً للفعالية، الأهداف، والمحاور الرئيسية'
            }),
            'start_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'end_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'أدخل عنوان المكان أو رابط الاجتماع'
            }),
            'speaker': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'اسم المتحدث أو المدرب'
            }),
            'max_participants': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'value': 50
            }),
            'banner': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            })
        }

        labels = {
            'title': 'عنوان الفعالية',
            'event_type': 'نوع الفعالية',
            'description': 'الوصف التفصيلي',
            'start_date': 'تاريخ البداية',
            'end_date': 'تاريخ النهاية',
            'location': 'المكان',
            'speaker': 'المتحدث الرئيسي',
            'max_participants': 'الحد الأقصى للمشاركين',
            'banner': 'صورة الفعالية'
        }

        help_texts = {
            'title': 'اختر عنواناً واضحاً يصف الفعالية (الحد الأقصى 200 حرف)',
            'max_participants': 'اتركه فارغاً إذا لم يكن هناك حد أقصى',
            'banner': 'PNG, JPG, GIF حتى 5MB'
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # تخصيص الحقول بناءً على نوع المستخدم
        if self.user and not self.user.is_staff:
            self.fields['max_participants'].initial = 30

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        # التحقق من التواريخ
        if start_date and end_date:
            if end_date <= start_date:
                raise ValidationError('تاريخ النهاية يجب أن يكون بعد تاريخ البداية')

            if start_date < timezone.now():
                raise ValidationError('لا يمكن إنشاء فعالية بتاريخ ماضي')

            duration = end_date - start_date
            if duration > timedelta(days=30):
                raise ValidationError('مدة الفعالية لا يمكن أن تتجاوز 30 يوماً')

        # التحقق من عدد المشاركين
        max_participants = cleaned_data.get('max_participants')
        event_type = cleaned_data.get('event_type')

        if event_type == 'meeting' and max_participants and max_participants > 100:
            raise ValidationError('الاجتماعات لا يمكن أن تستوعب أكثر من 100 مشارك')

        return cleaned_data

    def clean_banner(self):
        banner = self.cleaned_data.get('banner')
        if banner:
            # التحقق من حجم الملف (5MB maximum)
            if banner.size > 5 * 1024 * 1024:
                raise ValidationError('حجم الصورة يجب أن لا يتجاوز 5MB')

            # التحقق من نوع الملف
            valid_types = ['image/jpeg', 'image/png', 'image/gif']
            if banner.content_type not in valid_types:
                raise ValidationError('يُسمح فقط بصيغ JPG, PNG, GIF')

        return banner

    def clean_title(self):
        title = self.cleaned_data.get('title')

        # التحقق من عدم تكرار العنوان لنفس التاريخ
        if title:
            start_date = self.cleaned_data.get('start_date')
            if start_date:
                existing = Event.objects.filter(
                    title__iexact=title,
                    start_date__date=start_date.date()
                )
                if self.instance.pk:
                    existing = existing.exclude(pk=self.instance.pk)

                if existing.exists():
                    raise ValidationError('توجد فعالية بنفس العنوان في نفس اليوم')

        return title

    def save(self, commit=True):
        event = super().save(commit=False)

        if self.user and not event.organizer_id:
            event.organizer = self.user

        if commit:
            event.save()
            self.save_m2m()

            # معالجة الوسوم
            tags = self.cleaned_data.get('tags', '')
            if tags:
                # يمكن إضافة منطق حفظ الوسوم هنا
                pass

        return event


class CompetitionForm(forms.ModelForm):
    """نموذج إنشاء وتعديل المسابقات"""

    team_size_min = forms.IntegerField(
        min_value=1,
        initial=2,
        label="الحد الأدنى لأعضاء الفريق"
    )

    team_size_max = forms.IntegerField(
        min_value=1,
        initial=5,
        label="الحد الأقصى لأعضاء الفريق"
    )

    allow_individual = forms.BooleanField(
        required=False,
        label="السماح بالمشاركة الفردية"
    )

    judges = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        label="لجنة التحكيم",
        help_text="أسماء الحكام مفصولة بسطر جديد"
    )

    evaluation_criteria = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 4}),
        required=False,
        label="معايير التقييم"
    )

    prizes_distribution = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        label="توزيع الجوائز",
        help_text="المركز الأول: xxx، المركز الثاني: xxx"
    )

    class Meta:
        model = Competition
        fields = [
            'event', 'registration_deadline', 'prize_pool',
            'challenges', 'rules'
        ]

        widgets = {
            'event': forms.Select(attrs={'class': 'form-select'}),
            'registration_deadline': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'prize_pool': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'step': '0.01'
            }),
            'challenges': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'اكتب التحديات التي سيواجهها المشاركون'
            }),
            'rules': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'اكتب قوانين وشروط المسابقة'
            })
        }

        labels = {
            'event': 'الفعالية',
            'registration_deadline': 'موعد انتهاء التسجيل',
            'prize_pool': 'قيمة الجوائز',
            'challenges': 'التحديات',
            'rules': 'القوانين والشروط'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # تصفية الفعاليات لعرض المسابقات والهاكاثونات فقط
        self.fields['event'].queryset = Event.objects.filter(
            event_type__in=['competition', 'hackathon'],
            start_date__gt=timezone.now()
        )

    def clean(self):
        cleaned_data = super().clean()
        event = cleaned_data.get('event')
        registration_deadline = cleaned_data.get('registration_deadline')

        if event and registration_deadline:
            if registration_deadline >= event.start_date:
                raise ValidationError('موعد انتهاء التسجيل يجب أن يكون قبل بداية الفعالية')

            if registration_deadline < timezone.now():
                raise ValidationError('موعد انتهاء التسجيل لا يمكن أن يكون في الماضي')

        team_size_min = cleaned_data.get('team_size_min')
        team_size_max = cleaned_data.get('team_size_max')

        if team_size_min and team_size_max:
            if team_size_min > team_size_max:
                raise ValidationError('الحد الأدنى لا يمكن أن يكون أكبر من الحد الأقصى')

        return cleaned_data


class TeamForm(forms.ModelForm):
    """نموذج إنشاء وتعديل الفرق"""

    team_description = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        label="وصف الفريق",
        help_text="نبذة عن الفريق وأهدافه"
    )

    team_logo = forms.ImageField(
        required=False,
        label="شعار الفريق"
    )

    looking_for_members = forms.BooleanField(
        required=False,
        initial=True,
        label="البحث عن أعضاء إضافيين"
    )

    required_skills = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 2}),
        required=False,
        label="المهارات المطلوبة",
        help_text="المهارات التي يبحث عنها الفريق"
    )

    class Meta:
        model = Team
        fields = ['name', 'competition', 'mentor', 'members']

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'اسم الفريق'
            }),
            'competition': forms.Select(attrs={'class': 'form-select'}),
            'mentor': forms.Select(attrs={'class': 'form-select'}),
            'members': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'size': 5
            })
        }

        labels = {
            'name': 'اسم الفريق',
            'competition': 'المسابقة',
            'mentor': 'الموجه',
            'members': 'أعضاء الفريق'
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # تصفية المسابقات المتاحة للتسجيل
        self.fields['competition'].queryset = Competition.objects.filter(
            registration_deadline__gt=timezone.now()
        )

        # إضافة المستخدم الحالي كعضو افتراضي
        if self.user and not self.instance.pk:
            self.fields['members'].initial = [self.user]

    def clean_name(self):
        name = self.cleaned_data.get('name')
        competition = self.cleaned_data.get('competition')

        if name and competition:
            # التحقق من عدم تكرار اسم الفريق في نفس المسابقة
            existing = Team.objects.filter(
                name__iexact=name,
                competition=competition
            )
            if self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)

            if existing.exists():
                raise ValidationError('يوجد فريق بنفس الاسم في هذه المسابقة')

        return name

    def clean_members(self):
        members = self.cleaned_data.get('members')

        if members:
            # التحقق من عدد الأعضاء
            if len(members) > 10:
                raise ValidationError('الحد الأقصى لأعضاء الفريق هو 10')

            if len(members) < 2:
                raise ValidationError('الفريق يجب أن يحتوي على عضوين على الأقل')

        return members


class EventRegistrationForm(forms.Form):
    """نموذج التسجيل في الفعاليات"""

    full_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'الاسم الكامل'
        }),
        label='الاسم الكامل'
    )

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'البريد الإلكتروني'
        }),
        label='البريد الإلكتروني'
    )

    phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'رقم الهاتف'
        }),
        label='رقم الهاتف'
    )

    organization = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'الجهة/الشركة'
        }),
        label='الجهة/الشركة'
    )

    job_title = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'المسمى الوظيفي'
        }),
        label='المسمى الوظيفي'
    )

    dietary_requirements = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'متطلبات غذائية خاصة (اختياري)'
        }),
        required=False,
        label='متطلبات غذائية'
    )

    expectations = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'ما الذي تتوقع تعلمه من هذه الفعالية؟'
        }),
        required=False,
        label='التوقعات'
    )

    agree_terms = forms.BooleanField(
        required=True,
        label='أوافق على شروط وأحكام الفعالية'
    )

    receive_updates = forms.BooleanField(
        required=False,
        initial=True,
        label='أرغب في تلقي تحديثات عن الفعالية'
    )

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')

        # التحقق من صيغة رقم الهاتف
        import re
        if phone:
            # السماح بأرقام الهواتف السعودية
            pattern = r'^(05|5)([0-9]{8})$|^\+966(5)([0-9]{8})$'
            if not re.match(pattern, phone.replace(' ', '').replace('-', '')):
                raise ValidationError('يرجى إدخال رقم هاتف صحيح')

        return phone


class EventFeedbackForm(forms.Form):
    """نموذج تقييم الفعالية"""

    RATING_CHOICES = [(i, i) for i in range(1, 6)]

    overall_rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label='التقييم العام'
    )

    content_rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label='جودة المحتوى'
    )

    speaker_rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label='أداء المتحدث'
    )

    organization_rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label='التنظيم'
    )

    venue_rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label='المكان والتجهيزات',
        required=False
    )

    what_liked = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'ما الذي أعجبك في الفعالية؟'
        }),
        label='الإيجابيات'
    )

    what_improve = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'ما الذي يمكن تحسينه؟'
        }),
        required=False,
        label='مقترحات التحسين'
    )

    recommend = forms.BooleanField(
        required=False,
        label='أنصح الآخرين بحضور فعاليات مماثلة'
    )

    future_topics = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'مواضيع تود أن نغطيها في المستقبل'
        }),
        required=False,
        label='مواضيع مقترحة'
    )


class EventSearchForm(forms.Form):
    """نموذج البحث في الفعاليات"""

    query = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'البحث في الفعاليات...'
        }),
        label='البحث'
    )

    event_type = forms.MultipleChoiceField(
        choices=Event.EVENT_TYPES,
        required=False,
        widget=forms.CheckboxSelectMultiple(),
        label='نوع الفعالية'
    )

    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='من تاريخ'
    )

    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='إلى تاريخ'
    )

    location_type = forms.ChoiceField(
        choices=[
            ('', 'الكل'),
            ('physical', 'مكان فعلي'),
            ('online', 'أونلاين'),
            ('hybrid', 'هجين')
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='نوع المكان'
    )

    has_seats = forms.BooleanField(
        required=False,
        label='يوجد مقاعد متاحة فقط'
    )

    free_only = forms.BooleanField(
        required=False,
        label='الفعاليات المجانية فقط'
    )

    with_certificate = forms.BooleanField(
        required=False,
        label='توفر شهادة حضور'
    )

    sort_by = forms.ChoiceField(
        choices=[
            ('start_date', 'التاريخ'),
            ('title', 'العنوان'),
            ('participants_count', 'عدد المشاركين'),
            ('-created_at', 'الأحدث')
        ],
        required=False,
        initial='start_date',
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='ترتيب حسب'
    )