# apps/social/templatetags/avatar_tags.py

from django import template
from django.templatetags.static import static

register = template.Library()


@register.simple_tag
def get_avatar_url(user):
    """
    الحصول على رابط الصورة الشخصية أو الصورة الافتراضية
    """
    try:
        if hasattr(user, 'profile') and user.profile.avatar:
            return user.profile.avatar.url
    except:
        pass

    # إرجاع الصورة الافتراضية
    return static('images/default-avatar.png')


@register.filter
def has_avatar(user):
    """
    التحقق من وجود صورة شخصية
    """
    try:
        return hasattr(user, 'profile') and user.profile.avatar and user.profile.avatar.name
    except:
        return False