# apps/projects/forms.py
from django import forms
from django.contrib.auth import get_user_model
from .models import Project, Task
from apps.ideas.models import Idea

User = get_user_model()


class ProjectForm(forms.ModelForm):
    """نموذج إنشاء وتعديل المشروع"""

    class Meta:
        model = Project
        fields = [
            'name', 'description', 'idea', 'status',
            'start_date', 'end_date', 'budget',
            'project_manager', 'team_members', 'progress'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'أدخل اسم المشروع'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'اكتب وصفًا تفصيليًا للمشروع'
            }),
            'idea': forms.Select(attrs={
                'class': 'form-select'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select'
            }),
            'start_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'budget': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00',
                'min': '0',
                'step': '100'
            }),
            'project_manager': forms.Select(attrs={
                'class': 'form-select'
            }),
            'team_members': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'size': '8'
            }),
            'progress': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'max': '100',
                'value': '0'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # تخصيص الحقول
        self.fields['idea'].queryset = Idea.objects.filter(status='approved')
        self.fields['idea'].empty_label = "-- اختر فكرة (اختياري) --"
        self.fields['idea'].required = False

        self.fields['project_manager'].queryset = User.objects.filter(is_active=True)
        self.fields['project_manager'].empty_label = "-- اختر مدير المشروع --"

        self.fields['team_members'].queryset = User.objects.filter(is_active=True)
        self.fields['team_members'].required = False

        self.fields['budget'].required = False

        # إضافة تسميات عربية
        self.fields['name'].label = 'اسم المشروع'
        self.fields['description'].label = 'وصف المشروع'
        self.fields['idea'].label = 'الفكرة المرتبطة'
        self.fields['status'].label = 'حالة المشروع'
        self.fields['start_date'].label = 'تاريخ البداية'
        self.fields['end_date'].label = 'تاريخ النهاية المتوقع'
        self.fields['budget'].label = 'الميزانية (ريال سعودي)'
        self.fields['project_manager'].label = 'مدير المشروع'
        self.fields['team_members'].label = 'أعضاء الفريق'
        self.fields['progress'].label = 'نسبة الإنجاز (%)'

        # إضافة نص مساعد
        self.fields['name'].help_text = 'اختر اسمًا واضحًا ومختصرًا للمشروع'
        self.fields['description'].help_text = 'صف المشروع بشكل واضح ومفصل'
        self.fields['budget'].help_text = 'أدخل الميزانية المتوقعة للمشروع'
        self.fields['team_members'].help_text = 'اضغط Ctrl للاختيار المتعدد'

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if start_date and end_date:
            if end_date < start_date:
                raise forms.ValidationError(
                    'تاريخ النهاية يجب أن يكون بعد تاريخ البداية'
                )

        return cleaned_data


class TaskForm(forms.ModelForm):
    """نموذج إنشاء وتعديل المهمة"""

    class Meta:
        model = Task
        fields = [
            'title', 'description', 'priority', 'status',
            'assigned_to', 'due_date', 'attachments'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'أدخل عنوان المهمة'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'اكتب وصفًا للمهمة'
            }),
            'priority': forms.Select(attrs={
                'class': 'form-select'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select'
            }),
            'assigned_to': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'size': '5'
            }),
            'due_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'attachments': forms.FileInput(attrs={
                'class': 'form-control'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # تخصيص الحقول
        self.fields['assigned_to'].queryset = User.objects.filter(is_active=True)
        self.fields['assigned_to'].required = False
        self.fields['attachments'].required = False

        # إضافة تسميات عربية
        self.fields['title'].label = 'عنوان المهمة'
        self.fields['description'].label = 'وصف المهمة'
        self.fields['priority'].label = 'الأولوية'
        self.fields['status'].label = 'الحالة'
        self.fields['assigned_to'].label = 'المسند إليهم'
        self.fields['due_date'].label = 'تاريخ الاستحقاق'
        self.fields['attachments'].label = 'المرفقات'

        # إضافة نص مساعد
        self.fields['assigned_to'].help_text = 'اضغط Ctrl للاختيار المتعدد'
        self.fields['attachments'].help_text = 'يمكنك رفع ملف واحد (PDF, DOC, XLS, إلخ)'

    def clean_due_date(self):
        due_date = self.cleaned_data.get('due_date')

        if due_date:
            from django.utils import timezone
            if due_date < timezone.now():
                raise forms.ValidationError(
                    'تاريخ الاستحقاق يجب أن يكون في المستقبل'
                )

        return due_date


class ProjectFilterForm(forms.Form):
    """نموذج فلترة المشاريع"""

    STATUS_CHOICES = [
        ('', 'جميع الحالات'),
        ('planning', 'التخطيط'),
        ('in_progress', 'قيد التنفيذ'),
        ('on_hold', 'معلق'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغى'),
    ]

    SORT_CHOICES = [
        ('-created_at', 'الأحدث أولاً'),
        ('created_at', 'الأقدم أولاً'),
        ('name', 'الاسم (أ-ي)'),
        ('-name', 'الاسم (ي-أ)'),
        ('-progress', 'الأكثر تقدماً'),
        ('progress', 'الأقل تقدماً'),
        ('-budget', 'الميزانية (الأعلى)'),
        ('budget', 'الميزانية (الأقل)'),
    ]

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'البحث في المشاريع...'
        })
    )

    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    project_manager = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True),
        required=False,
        empty_label='جميع المديرين',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    sort_by = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        initial='-created_at',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )