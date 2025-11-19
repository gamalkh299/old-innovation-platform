from .models import Message


def unread_messages(request):
    """Context processor لحساب عدد الرسائل غير المقروءة"""
    if request.user.is_authenticated:
        unread_count = Message.objects.filter(
            conversation__participants=request.user
        ).exclude(
            sender=request.user
        ).filter(
            is_read=False
        ).count()

        return {
            'unread_messages_count': unread_count
        }
    return {
        'unread_messages_count': 0
    }