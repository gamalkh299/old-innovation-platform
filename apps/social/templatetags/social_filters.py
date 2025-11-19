# apps/social/templatetags/social_filters.py

from django import template
from django.templatetags.static import static

register = template.Library()

@register.filter
def get_avatar(user):
    """
    الحصول على رابط الصورة الشخصية بأمان
    """
    try:
        if hasattr(user, 'profile') and user.profile.avatar and user.profile.avatar.name:
            return user.profile.avatar.url
    except (AttributeError, ValueError):
        pass
    return static('images/default-avatar.png')

@register.filter
def get_initials(user):
    """
    الحصول على الأحرف الأولى من الاسم
    """
    if user.get_full_name():
        names = user.get_full_name().split()
        if len(names) >= 2:
            return f"{names[0][0]}{names[-1][0]}".upper()
        return names[0][0].upper()
    return user.username[0].upper() if user.username else "U"

@register.filter
def get_display_name(user):
    """
    الحصول على اسم العرض
    """
    return user.get_full_name() or user.username