# apps/groups/forms.py - Fixed InviteMembersForm

from django import forms
from django.contrib.auth import get_user_model
from .models import Group, GroupPost

# Get the User model
User = get_user_model()


class GroupForm(forms.ModelForm):
    """نموذج إنشاء وتعديل المجموعة"""

    class Meta:
        model = Group
        fields = ['name', 'description', 'cover_image', 'privacy']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'اسم المجموعة',
                'maxlength': 100
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'وصف المجموعة والهدف منها...'
            }),
            'cover_image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'privacy': forms.Select(attrs={
                'class': 'form-select'
            })
        }
        labels = {
            'name': 'اسم المجموعة',
            'description': 'وصف المجموعة',
            'cover_image': 'صورة الغلاف',
            'privacy': 'الخصوصية'
        }
        help_texts = {
            'cover_image': 'يُفضل استخدام صورة بأبعاد 1200x400 بكسل',
            'privacy': 'المجموعات العامة يمكن لأي شخص الانضمام إليها، بينما الخاصة تحتاج لموافقة المدير'
        }

    def clean_name(self):
        name = self.cleaned_data.get('name')
        if len(name) < 3:
            raise forms.ValidationError('اسم المجموعة يجب أن يكون 3 أحرف على الأقل')

        # التحقق من عدم وجود مجموعة بنفس الاسم
        if self.instance.pk is None:  # إنشاء جديد
            if Group.objects.filter(name=name).exists():
                raise forms.ValidationError('يوجد مجموعة بنفس الاسم بالفعل')

        return name

    def clean_description(self):
        description = self.cleaned_data.get('description')
        if len(description) < 20:
            raise forms.ValidationError('وصف المجموعة يجب أن يكون 20 حرف على الأقل')
        return description


class GroupPostForm(forms.ModelForm):
    """نموذج إنشاء منشور في المجموعة"""

    class Meta:
        model = GroupPost
        fields = ['content', 'image']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'شارك أفكارك مع المجموعة...',
                'id': 'post-content'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
                'id': 'post-image'
            })
        }
        labels = {
            'content': 'المحتوى',
            'image': 'صورة (اختياري)'
        }

    def clean_content(self):
        content = self.cleaned_data.get('content')
        if not content and not self.cleaned_data.get('image'):
            raise forms.ValidationError('يجب كتابة محتوى أو إرفاق صورة')
        return content


class GroupSearchForm(forms.Form):
    """نموذج البحث في المجموعات"""

    query = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'ابحث عن مجموعة...',
            'id': 'search-query'
        }),
        label='البحث'
    )

    privacy = forms.ChoiceField(
        required=False,
        choices=[('', 'جميع المجموعات')] + list(Group.PRIVACY_CHOICES),
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        label='الخصوصية'
    )

    sort_by = forms.ChoiceField(
        required=False,
        choices=[
            ('-created_at', 'الأحدث'),
            ('name', 'الأبجدية'),
            ('-member_count', 'الأكثر أعضاء'),
            ('-post_count', 'الأكثر نشاطاً')
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        initial='-created_at',
        label='الترتيب'
    )


class GroupSettingsForm(forms.ModelForm):
    """نموذج إعدادات المجموعة"""

    class Meta:
        model = Group
        fields = ['privacy']
        widgets = {
            'privacy': forms.RadioSelect(attrs={
                'class': 'form-check-input'
            })
        }

    # إضافة حقول إضافية للإعدادات
    allow_member_posts = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='السماح للأعضاء بالنشر',
        initial=True
    )

    require_approval = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='طلبات الانضمام تحتاج موافقة',
        initial=False
    )

    notify_new_posts = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='إشعارات المنشورات الجديدة',
        initial=True
    )


class InviteMembersForm(forms.Form):
    """نموذج دعوة أعضاء"""

    members = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'form-check-input'
        }),
        label='اختر الأعضاء',
        required=False
    )

    message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'رسالة الدعوة (اختياري)'
        }),
        label='رسالة مخصصة'
    )

    def __init__(self, *args, **kwargs):
        group = kwargs.pop('group', None)
        super().__init__(*args, **kwargs)
        if group:
            # استثناء الأعضاء الحاليين
            current_members = group.members.all()
            self.fields['members'].queryset = User.objects.exclude(
                id__in=current_members.values_list('id', flat=True)
            ).filter(is_active=True)