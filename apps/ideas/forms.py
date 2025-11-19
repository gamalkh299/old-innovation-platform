# apps/ideas/forms.py

from django import forms
from django.core.exceptions import ValidationError
from .models import Idea, IdeaComment, IdeaCategory, IdeaTag
import re


class IdeaForm(forms.ModelForm):
    """نموذج إنشاء وتعديل الأفكار"""

    tags_input = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'أدخل الوسوم مفصولة بفاصلة',
            'data-role': 'tagsinput'
        }),
        label='الوسوم'
    )

    class Meta:
        model = Idea
        fields = [
            'title', 'description', 'problem_statement',
            'proposed_solution', 'expected_impact', 'category',
            'idea_type', 'attachments'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'أدخل عنوان الفكرة'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'صف فكرتك بشكل مختصر وواضح'
            }),
            'problem_statement': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'ما المشكلة التي تحلها فكرتك؟'
            }),
            'proposed_solution': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'كيف ستحل هذه المشكلة؟'
            }),
            'expected_impact': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'ما الأثر المتوقع من تطبيق هذه الفكرة؟'
            }),
            'category': forms.Select(attrs={
                'class': 'form-select'
            }),
            'idea_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'attachments': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.jpg,.jpeg,.png'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # إذا كان التعديل، احضر الوسوم الموجودة
        if self.instance.pk:
            tags = self.instance.tags.all()
            self.fields['tags_input'].initial = ', '.join([tag.name for tag in tags])

    def clean_title(self):
        title = self.cleaned_data.get('title')
        if len(title) < 10:
            raise ValidationError('عنوان الفكرة يجب أن يكون 10 أحرف على الأقل')
        return title

    def clean_attachments(self):
        file = self.cleaned_data.get('attachments')
        if file:
            # Check file size (max 10MB)
            if file.size > 10 * 1024 * 1024:
                raise ValidationError('حجم الملف يجب أن لا يتجاوز 10 ميجابايت')
        return file

    def save(self, commit=True):
        instance = super().save(commit=False)

        if commit:
            instance.save()

            # معالجة الوسوم
            tags_input = self.cleaned_data.get('tags_input', '')
            if tags_input:
                # حذف الوسوم الحالية
                instance.tags.clear()

                # إضافة الوسوم الجديدة
                tag_names = [tag.strip() for tag in tags_input.split(',')]
                for tag_name in tag_names:
                    if tag_name:
                        # تنظيف اسم الوسم
                        slug = re.sub(r'[^\w\s-]', '', tag_name.lower())
                        slug = re.sub(r'[-\s]+', '-', slug)

                        tag, created = IdeaTag.objects.get_or_create(
                            name=tag_name,
                            defaults={'slug': slug}
                        )
                        instance.tags.add(tag)

            self.save_m2m()

        return instance


class IdeaCommentForm(forms.ModelForm):
    """نموذج التعليقات على الأفكار"""

    class Meta:
        model = IdeaComment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'اكتب تعليقك هنا...'
            })
        }

    def clean_content(self):
        content = self.cleaned_data.get('content')
        if len(content) < 10:
            raise ValidationError('التعليق يجب أن يكون 10 أحرف على الأقل')
        return content


class IdeaCategoryForm(forms.ModelForm):
    """نموذج إنشاء فئات الأفكار (للمشرفين)"""

    class Meta:
        model = IdeaCategory
        fields = ['name', 'description', 'icon', 'color']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'اسم الفئة'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'وصف الفئة'
            }),
            'icon': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'مثال: fas fa-lightbulb'
            }),
            'color': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'color'
            })
        }


class IdeaFilterForm(forms.Form):
    """نموذج فلترة الأفكار"""

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'ابحث في الأفكار...'
        })
    )

    category = forms.ModelChoiceField(
        required=False,
        queryset=IdeaCategory.objects.all(),
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        empty_label='جميع الفئات'
    )

    idea_type = forms.ChoiceField(
        required=False,
        choices=[('', 'جميع الأنواع')] + list(Idea.IDEA_TYPES),
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    status = forms.ChoiceField(
        required=False,
        choices=[('', 'جميع الحالات')] + list(Idea.IDEA_STATUS),
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    sort_by = forms.ChoiceField(
        required=False,
        choices=[
            ('-created_at', 'الأحدث'),
            ('created_at', 'الأقدم'),
            ('-vote_score', 'الأعلى تصويتاً'),
            ('-ai_score', 'الأعلى تقييماً'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        initial='-created_at'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ensure sort_by always has a value
        if not self.data.get('sort_by'):
            self.fields['sort_by'].initial = '-created_at'


class IdeaEvaluationForm(forms.Form):
    """نموذج تقييم الأفكار (للمشرفين)"""

    EVALUATION_CRITERIA = [
        ('innovation', 'الابتكار'),
        ('feasibility', 'قابلية التطبيق'),
        ('impact', 'الأثر المتوقع'),
        ('resources', 'الموارد المطلوبة'),
        ('alignment', 'التوافق مع الأهداف'),
    ]

    status = forms.ChoiceField(
        choices=[
            ('approved', 'معتمدة'),
            ('rejected', 'مرفوضة'),
            ('under_review', 'قيد المراجعة'),
        ],
        widget=forms.RadioSelect(attrs={
            'class': 'form-check-input'
        })
    )

    feedback = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'اكتب ملاحظاتك وتعليقاتك على الفكرة...'
        }),
        label='الملاحظات'
    )

    # معايير التقييم (1-5)
    innovation_score = forms.IntegerField(
        min_value=1,
        max_value=5,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'type': 'range',
            'min': '1',
            'max': '5',
            'step': '1'
        }),
        label='الابتكار'
    )

    feasibility_score = forms.IntegerField(
        min_value=1,
        max_value=5,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'type': 'range',
            'min': '1',
            'max': '5',
            'step': '1'
        }),
        label='قابلية التطبيق'
    )

    impact_score = forms.IntegerField(
        min_value=1,
        max_value=5,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'type': 'range',
            'min': '1',
            'max': '5',
            'step': '1'
        }),
        label='الأثر المتوقع'
    )

    def calculate_total_score(self):
        """حساب المجموع الكلي للتقييم"""
        innovation = self.cleaned_data.get('innovation_score', 0)
        feasibility = self.cleaned_data.get('feasibility_score', 0)
        impact = self.cleaned_data.get('impact_score', 0)

        # المتوسط المرجح
        total = (innovation * 0.4 + feasibility * 0.3 + impact * 0.3) * 20
        return round(total, 1)


class IPRegistrationForm(forms.Form):
    """نموذج تسجيل الملكية الفكرية"""

    registration_type = forms.ChoiceField(
        choices=[
            ('patent', 'براءة اختراع'),
            ('copyright', 'حقوق الطبع'),
            ('trademark', 'علامة تجارية'),
            ('design', 'تصميم صناعي'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        label='نوع التسجيل'
    )

    registration_number = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'رقم التسجيل'
        }),
        label='رقم التسجيل'
    )

    registration_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='تاريخ التسجيل'
    )

    documents = forms.FileField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf,.jpg,.jpeg,.png'
        }),
        label='المستندات',
        required=False
    )

    notes = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'ملاحظات إضافية'
        }),
        label='ملاحظات',
        required=False
    )