# apps/notifications/views.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

@login_required
def notifications_list(request):
    """قائمة الإشعارات"""
    return render(request, 'notifications/notification_list.html')

@login_required
def unread_notifications(request):
    """الإشعارات غير المقروءة"""
    return render(request, 'notifications/unread.html')

@login_required
def mark_as_read(request, notification_id):
    """تحديد كمقروء"""
    return JsonResponse({'marked': True})

@login_required
def mark_all_as_read(request):
    """تحديد الكل كمقروء"""
    return JsonResponse({'marked_all': True})

@login_required
def delete_notification(request, notification_id):
    """حذف الإشعار"""
    return JsonResponse({'deleted': True})

@login_required
def notification_settings(request):
    """إعدادات الإشعارات"""
    return render(request, 'notifications/settings.html')

@login_required
def notification_count(request):
    """عدد الإشعارات"""
    return JsonResponse({'count': 5})