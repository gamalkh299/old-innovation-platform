# apps/social/forms.py

from django import forms
from .models import Post, Comment, Story, PostTag


class PostForm(forms.ModelForm):
    """نموذج إنشاء وتعديل المنشورات"""
    tags_input = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'أدخل الوسوم مفصولة بفاصلة'
        }),
        label='الوسوم'
    )

    class Meta:
        model = Post
        fields = ['content', 'image']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'ماذا يدور في ذهنك؟'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            })
        }
        labels = {
            'content': 'المحتوى',
            'image': 'الصورة'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            # عند التعديل، عرض الوسوم الحالية
            self.fields['tags_input'].initial = ', '.join(
                tag.name for tag in self.instance.tags.all()
            )

    def save(self, commit=True):
        instance = super().save(commit=False)
        if commit:
            instance.save()

            # معالجة الوسوم
            tags_input = self.cleaned_data.get('tags_input', '')
            if tags_input:
                # حذف الوسوم القديمة
                instance.tags.clear()

                # إضافة الوسوم الجديدة
                tag_names = [tag.strip() for tag in tags_input.split(',') if tag.strip()]
                for tag_name in tag_names:
                    tag, created = PostTag.objects.get_or_create(
                        name=tag_name,
                        defaults={'slug': tag_name.lower().replace(' ', '-')}
                    )
                    instance.tags.add(tag)

        return instance


class CommentForm(forms.ModelForm):
    """نموذج إضافة التعليقات"""

    class Meta:
        model = Comment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'اكتب تعليقك...'
            })
        }
        labels = {
            'content': ''
        }


class StoryForm(forms.ModelForm):
    """نموذج إنشاء القصص"""

    class Meta:
        model = Story
        fields = ['image', 'caption']
        widgets = {
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
                'required': True
            }),
            'caption': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'أضف تعليقاً (اختياري)',
                'maxlength': 200
            })
        }
        labels = {
            'image': 'الصورة',
            'caption': 'التعليق'
        }