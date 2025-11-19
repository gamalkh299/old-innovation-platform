# apps/messaging/forms.py

from django import forms
from django.contrib.auth import get_user_model
from .models import Message, Conversation

User = get_user_model()


class MessageForm(forms.ModelForm):
    """نموذج إرسال رسالة"""

    class Meta:
        model = Message
        fields = ['content', 'image']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'اكتب رسالتك هنا...',
                'id': 'message-input',
                'autocomplete': 'off'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            })
        }

    def clean_content(self):
        content = self.cleaned_data.get('content')
        if not content and not self.cleaned_data.get('image'):
            raise forms.ValidationError('يجب كتابة رسالة أو إرفاق صورة')
        return content


class NewConversationForm(forms.Form):
    """نموذج بدء محادثة جديدة"""

    recipient = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label='المستقبل',
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'recipient-select'
        })
    )

    message = forms.CharField(
        label='الرسالة',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'اكتب رسالتك الأولى...'
        })
    )

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            # استثناء المستخدم الحالي من قائمة المستقبلين
            self.fields['recipient'].queryset = User.objects.exclude(
                id=user.id
            ).filter(is_active=True)

    def clean_message(self):
        message = self.cleaned_data.get('message')
        if len(message) < 1:
            raise forms.ValidationError('الرسالة قصيرة جداً')
        return message


class ConversationSearchForm(forms.Form):
    """نموذج البحث في المحادثات"""

    query = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'ابحث في المحادثات...',
            'id': 'search-input'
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