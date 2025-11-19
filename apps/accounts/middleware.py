# apps/accounts/middleware.py

from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.models import AnonymousUser


class RoleBasedAccessMiddleware:
    """
    Middleware للتحقق من صلاحيات الوصول حسب مستوى المستخدم
    """

    def __init__(self, get_response):
        self.get_response = get_response

        # تحديد الصفحات المسموحة لكل مستوى
        self.role_permissions = {
            'admin': [
                'admin_dashboard',
                'manage_users',
                'change_user_role',
                'toggle_user_status',
                'executive_dashboard',
                'committee_dashboard',
                'employee_dashboard',
            ],
            'executive': [
                'executive_dashboard',
                'committee_dashboard',
                'employee_dashboard',
                'approve_ideas',
                'manage_committees',
                'view_reports',
            ],
            'committee': [
                'committee_dashboard',
                'employee_dashboard',
                'review_ideas',
                'vote_ideas',
                'view_committee_reports',
            ],
            'employee': [
                'employee_dashboard',
                'submit_idea',
                'view_my_ideas',
                'participate_discussions',
            ],
        }

        # الصفحات العامة المتاحة للجميع
        self.public_views = [
            'login',
            'register',
            'logout',
            'profile',
            'profile_edit',
            'settings',
            'users_list',
            'followers',
            'following',
            'follow',
            'unfollow',
            'home',
            'password_reset',
            'password_reset_done',
            'password_reset_confirm',
            'password_reset_complete',
        ]

    def __call__(self, request):
        try:
            # معالجة الطلب
            if hasattr(request, 'user') and request.user.is_authenticated:
                # التحقق من نشاط الحساب
                if hasattr(request.user, 'is_active') and not request.user.is_active:
                    # السماح فقط بتسجيل الخروج للحسابات غير النشطة
                    if request.resolver_match and request.resolver_match.url_name != 'logout':
                        messages.error(request, 'حسابك معطل. يرجى التواصل مع الإدارة.')
                        return redirect('accounts:logout')

                # تحديث حالة الاتصال
                if hasattr(request.user, 'is_online'):
                    request.user.is_online = True
                    request.user.save(update_fields=['is_online', 'last_seen'])
        except Exception as e:
            # في حالة حدوث أي خطأ، نستمر بدون توقف
            pass

        response = self.get_response(request)

        try:
            # تحديث حالة الاتصال عند الخروج
            if hasattr(request, 'user') and request.user.is_authenticated and request.resolver_match:
                if request.resolver_match.url_name == 'logout':
                    request.user.is_online = False
                    request.user.save(update_fields=['is_online'])
        except Exception as e:
            pass

        return response

    def has_permission(self, user, view_name):
        """
        التحقق من صلاحية المستخدم للوصول للصفحة
        """
        # الصفحات العامة متاحة للجميع
        if view_name in self.public_views:
            return True

        # المستخدم غير المسجل ليس له صلاحيات
        if not user.is_authenticated:
            return False

        # مدير النظام له صلاحيات كاملة
        if hasattr(user, 'is_admin') and user.is_admin():
            return True

        # التحقق من صلاحيات المستخدم حسب مستواه
        if hasattr(user, 'role'):
            user_role = user.role
            allowed_views = self.role_permissions.get(user_role, [])
            return view_name in allowed_views

        return False


class UpdateLastActivityMiddleware:
    """
    Middleware لتحديث آخر نشاط للمستخدم
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        try:
            # تحديث آخر نشاط للمستخدم المسجل
            if hasattr(request, 'user') and request.user.is_authenticated:
                # تحديث النقاط بناءً على النشاط (اختياري)
                if request.method == 'POST' and hasattr(request.user, 'points'):
                    # إضافة نقاط للنشاط
                    points_added = 0
                    if 'idea' in request.path:
                        points_added = 10
                    elif 'comment' in request.path:
                        points_added = 5
                    elif 'vote' in request.path:
                        points_added = 3

                    if points_added > 0:
                        request.user.points += points_added

                        # تحديث المستوى بناءً على النقاط
                        if request.user.points >= 1000:
                            request.user.level = 5
                        elif request.user.points >= 500:
                            request.user.level = 4
                        elif request.user.points >= 250:
                            request.user.level = 3
                        elif request.user.points >= 100:
                            request.user.level = 2
                        else:
                            request.user.level = 1

                        request.user.save(update_fields=['points', 'level'])
        except Exception as e:
            # في حالة حدوث أي خطأ، نستمر بدون توقف
            pass

        return response