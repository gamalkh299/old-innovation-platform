# apps/common/views.py (for error handlers)
from django.shortcuts import render

def custom_404(request, exception):
    """صفحة 404 مخصصة"""
    return render(request, '404.html', status=404)

def custom_500(request):
    """صفحة 500 مخصصة"""
    return render(request, '500.html', status=500)

def custom_403(request, exception):
    """صفحة 403 مخصصة"""
    return render(request, '403.html', status=403)

def custom_400(request, exception):
    """صفحة 400 مخصصة"""
    return render(request, '400.html', status=400)