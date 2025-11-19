# apps/social/templatetags/safe_avatar.py

from django import template

register = template.Library()


@register.filter
def safe_avatar_url(user):
    """
    الحصول على رابط الصورة الشخصية بأمان أو استخدام صورة افتراضية من الإنترنت
    """
    try:
        if hasattr(user, 'profile') and user.profile.avatar and user.profile.avatar.name:
            return user.profile.avatar.url
    except (AttributeError, ValueError):
        pass

    # استخدام صورة افتراضية من الإنترنت
    # يمكنك استخدام أي من هذه الخدمات:

    # 1. UI Avatars - يولد صورة بالأحرف الأولى
    username = user.username if user.username else 'user'
    name = user.get_full_name() or username
    return f"https://ui-avatars.com/api/?name={name}&background=007bff&color=fff&size=200"

    # 2. Gravatar
    # import hashlib
    # email = user.email.lower().encode('utf-8')
    # hash = hashlib.md5(email).hexdigest()
    # return f"https://www.gravatar.com/avatar/{hash}?d=mp&s=200"

    # 3. RoboHash - صور روبوتات عشوائية
    # return f"https://robohash.org/{username}.png?size=200x200"

    # 4. DiceBear - صور رمزية متنوعة
    # return f"https://api.dicebear.com/7.x/initials/svg?seed={username}"