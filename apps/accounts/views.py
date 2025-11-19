# apps/accounts/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.contrib.auth import get_user_model
from django.views.decorators.http import require_POST
from functools import wraps


User = get_user_model()


# Decorators للتحقق من المستويات
def admin_required(view_func):
    """التحقق من كون المستخدم مدير نظام"""

    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if not request.user.is_admin():
            messages.error(request, 'ليس لديك صلاحية الوصول لهذه الصفحة')
            return redirect('home')
        return view_func(request, *args, **kwargs)

    return wrapped_view


def executive_required(view_func):
    """التحقق من كون المستخدم مدير تنفيذي أو أعلى"""

    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if not request.user.is_executive():
            messages.error(request, 'هذه الصفحة مخصصة للمدراء التنفيذيين فقط')
            return redirect('home')
        return view_func(request, *args, **kwargs)

    return wrapped_view


def committee_required(view_func):
    """التحقق من كون المستخدم عضو لجنة أو أعلى"""

    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if not request.user.is_committee_member():
            messages.error(request, 'هذه الصفحة مخصصة لأعضاء اللجنة فقط')
            return redirect('home')
        return view_func(request, *args, **kwargs)

    return wrapped_view


def register_view(request):
    """التسجيل الجديد"""
    if request.method == 'POST':
        # Handle registration
        username = request.POST.get('username')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        employee_id = request.POST.get('employee_id')
        department = request.POST.get('department')
        phone = request.POST.get('phone')

        # Basic validation
        if password != password2:
            messages.error(request, 'كلمات المرور غير متطابقة')
            return render(request, 'accounts/register.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'اسم المستخدم موجود بالفعل')
            return render(request, 'accounts/register.html')

        if email and User.objects.filter(email=email).exists():
            messages.error(request, 'البريد الإلكتروني مستخدم بالفعل')
            return render(request, 'accounts/register.html')

        if employee_id and User.objects.filter(employee_id=employee_id).exists():
            messages.error(request, 'رقم الموظف مسجل بالفعل')
            return render(request, 'accounts/register.html')

        # Create user with default role as employee
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            first_name=first_name,
            last_name=last_name,
            employee_id=employee_id,
            department=department,
            phone=phone,
            role='employee'  # الدور الافتراضي: موظف
        )

        messages.success(request, 'تم إنشاء الحساب بنجاح! يمكنك تسجيل الدخول الآن')
        return redirect('accounts:login')

    return render(request, 'accounts/register.html')


def login_view(request):
    """تسجيل الدخول مع التوجيه حسب المستوى"""
    if request.user.is_authenticated:
        return redirect(request.user.get_dashboard_url())

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        remember_me = request.POST.get('remember', False)

        user = authenticate(request, username=username, password=password)

        if user:
            if not user.is_active:
                messages.error(request, 'حسابك غير مفعل. يرجى التواصل مع الإدارة')
                return render(request, 'accounts/login.html')

            login(request, user)

            # تذكرني - تمديد مدة الجلسة
            if not remember_me:
                request.session.set_expiry(0)  # تنتهي عند إغلاق المتصفح
            else:
                request.session.set_expiry(60 * 60 * 24 * 30)  # 30 يوم

            # رسالة ترحيب حسب المستوى
            role_welcome = {
                'admin': 'مرحباً بك في لوحة تحكم مدير النظام',
                'executive': 'مرحباً بك في لوحة المدير التنفيذي للابتكار',
                'committee': 'مرحباً بك في لوحة عضو لجنة الابتكار',
                'employee': 'مرحباً بك في منصة الابتكار'
            }

            messages.success(request,
                             f'{role_welcome.get(user.role, "مرحباً بك")} - {user.get_full_name() or user.username}!')

            # التوجيه حسب المستوى
            next_url = request.POST.get('next', '')
            if next_url:
                return redirect(next_url)
            else:
                return redirect(user.get_dashboard_url())
        else:
            messages.error(request, 'اسم المستخدم أو كلمة المرور غير صحيحة')

    return render(request, 'accounts/login.html')


@login_required
def logout_view(request):
    """تسجيل الخروج"""
    logout(request)
    messages.success(request, 'تم تسجيل الخروج بنجاح')
    return redirect('accounts:login')


@login_required
def profile_view(request, username):
    """عرض الملف الشخصي مع عرض المستوى"""
    user = get_object_or_404(User, username=username)

    # Check if current user is following this profile
    is_following = False
    if request.user.is_authenticated and request.user != user:
        is_following = request.user.is_following(user)

    context = {
        'profile_user': user,
        'is_following': is_following,
        'is_own_profile': request.user == user,
        'followers_count': user.get_followers_count(),
        'following_count': user.get_following_count(),
        'user_permissions': user.get_permissions_list(),
        'user_role': user.get_role_display(),
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def profile_edit(request):
    """تعديل الملف الشخصي"""
    if request.method == 'POST':
        user = request.user

        # Update basic info
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.bio = request.POST.get('bio', '')
        user.job_title = request.POST.get('job_title', '')
        user.department = request.POST.get('department', '')
        user.phone = request.POST.get('phone', '')

        # Handle avatar upload if provided
        if 'avatar' in request.FILES:
            user.avatar = request.FILES['avatar']

        # Handle cover image upload if provided
        if 'cover_image' in request.FILES:
            user.cover_image = request.FILES['cover_image']

        user.save()
        messages.success(request, 'تم تحديث الملف الشخصي')
        return redirect('accounts:profile', username=request.user.username)

    return render(request, 'accounts/profile_edit.html')


@login_required
def settings_view(request):
    """إعدادات الحساب المحسنة"""
    if request.method == 'POST':
        user = request.user
        section = request.POST.get('section', 'profile')

        if section == 'profile':
            # تحديث معلومات الملف الشخصي
            user.first_name = request.POST.get('first_name', '')
            user.last_name = request.POST.get('last_name', '')
            user.bio = request.POST.get('bio', '')
            user.job_title = request.POST.get('job_title', '')
            user.department = request.POST.get('department', '')
            user.phone = request.POST.get('phone', '')

            # معالجة رفع الصورة الشخصية
            if 'avatar' in request.FILES:
                # حذف الصورة القديمة إن وجدت
                if user.avatar:
                    user.avatar.delete(save=False)
                user.avatar = request.FILES['avatar']

            # معالجة رفع صورة الغلاف
            if 'cover_image' in request.FILES:
                # حذف الصورة القديمة إن وجدت
                if user.cover_image:
                    user.cover_image.delete(save=False)
                user.cover_image = request.FILES['cover_image']

            user.save()
            messages.success(request, 'تم تحديث الملف الشخصي بنجاح')

        elif section == 'notifications':
            # تحديث إعدادات الإشعارات
            user.email_notifications = request.POST.get('email_notifications') == 'on'
            user.push_notifications = request.POST.get('push_notifications') == 'on'
            # يمكن إضافة المزيد من إعدادات الإشعارات هنا
            user.save()
            messages.success(request, 'تم حفظ إعدادات الإشعارات')

        elif section == 'password':
            # تغيير كلمة المرور
            old_password = request.POST.get('old_password')
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')

            if new_password:
                if not user.check_password(old_password):
                    messages.error(request, 'كلمة المرور الحالية غير صحيحة')
                elif new_password != confirm_password:
                    messages.error(request, 'كلمات المرور الجديدة غير متطابقة')
                elif len(new_password) < 8:
                    messages.error(request, 'كلمة المرور يجب أن تكون 8 أحرف على الأقل')
                else:
                    user.set_password(new_password)
                    user.save()
                    messages.success(request, 'تم تغيير كلمة المرور بنجاح. يرجى تسجيل الدخول مرة أخرى')
                    return redirect('accounts:login')

        elif section == 'privacy_settings':
            # تحديث إعدادات الخصوصية
            # يمكن إضافة حقول إضافية في النموذج لحفظ هذه الإعدادات
            messages.success(request, 'تم حفظ إعدادات الخصوصية')

        return redirect('accounts:settings')

    return render(request, 'accounts/settings.html')

# لوحات التحكم حسب المستوى
@login_required
def dashboard_redirect(request):
    """توجيه المستخدم للوحة التحكم المناسبة"""
    return redirect(request.user.get_dashboard_url())


@admin_required
def admin_dashboard(request):
    """لوحة تحكم مدير النظام"""
    context = {
        'total_users': User.objects.count(),
        'executives': User.objects.filter(role='executive').count(),
        'committee_members': User.objects.filter(role='committee').count(),
        'employees': User.objects.filter(role='employee').count(),
        'recent_users': User.objects.order_by('-date_joined')[:10],
    }
    return render(request, 'accounts/dashboards/admin.html', context)


@executive_required
def executive_dashboard(request):
    """لوحة تحكم المدير التنفيذي"""
    context = {
        'committee_members': User.objects.filter(role='committee'),
        'pending_approvals': 0,  # سيتم ربطها بنموذج الأفكار لاحقاً
        'total_ideas': 0,  # سيتم ربطها بنموذج الأفكار لاحقاً
    }
    return render(request, 'accounts/dashboards/executive.html', context)


@committee_required
def committee_dashboard(request):
    """لوحة تحكم عضو اللجنة"""
    context = {
        'pending_reviews': 0,  # سيتم ربطها بنموذج الأفكار لاحقاً
        'reviewed_ideas': 0,  # سيتم ربطها بنموذج الأفكار لاحقاً
    }
    return render(request, 'accounts/dashboards/committee.html', context)


@login_required
def employee_dashboard(request):
    """لوحة تحكم الموظف"""
    context = {
        'my_ideas': 0,  # سيتم ربطها بنموذج الأفكار لاحقاً
        'ideas_status': {
            'pending': 0,
            'approved': 0,
            'rejected': 0,
        },
        'user_points': request.user.points,
        'user_level': request.user.level,
    }
    return render(request, 'accounts/dashboards/employee.html', context)


# إدارة المستخدمين (للمدراء فقط)
@admin_required
def manage_users(request):
    """إدارة المستخدمين - للمدير فقط"""
    users = User.objects.all().order_by('-date_joined')

    # فلترة حسب المستوى
    role_filter = request.GET.get('role')
    if role_filter:
        users = users.filter(role=role_filter)

    # البحث
    search_query = request.GET.get('search')
    if search_query:
        users = users.filter(
            models.Q(username__icontains=search_query) |
            models.Q(first_name__icontains=search_query) |
            models.Q(last_name__icontains=search_query) |
            models.Q(email__icontains=search_query) |
            models.Q(employee_id__icontains=search_query)
        )

    context = {
        'users': users,
        'roles': User.USER_ROLES,
        'current_role_filter': role_filter,
        'search_query': search_query,
    }
    return render(request, 'accounts/manage_users.html', context)


@admin_required
def change_user_role(request, user_id):
    """تغيير مستوى المستخدم - للمدير فقط"""
    if request.method == 'POST':
        user = get_object_or_404(User, id=user_id)
        new_role = request.POST.get('role')

        if new_role in dict(User.USER_ROLES):
            user.role = new_role
            user.save()
            messages.success(request, f'تم تغيير مستوى {user.get_full_name()} إلى {user.get_role_display()}')
        else:
            messages.error(request, 'المستوى المحدد غير صحيح')

        return redirect('accounts:manage_users')

    return redirect('accounts:manage_users')


@admin_required
def toggle_user_status(request, user_id):
    """تفعيل/تعطيل حساب المستخدم"""
    user = get_object_or_404(User, id=user_id)

    if user == request.user:
        messages.error(request, 'لا يمكنك تعطيل حسابك الخاص')
        return redirect('accounts:manage_users')

    user.is_active = not user.is_active
    user.save()

    status = 'مفعل' if user.is_active else 'معطل'
    messages.success(request, f'تم تغيير حالة حساب {user.get_full_name()} إلى {status}')

    return redirect('accounts:manage_users')


# المتابعة
@login_required
@require_POST
def follow_user(request, user_id):
    """متابعة مستخدم"""
    user_to_follow = get_object_or_404(User, id=user_id)

    if request.user == user_to_follow:
        return JsonResponse({'status': 'error', 'message': 'لا يمكنك متابعة نفسك'})

    request.user.follow(user_to_follow)
    return JsonResponse({
        'status': 'followed',
        'followers_count': user_to_follow.get_followers_count()
    })


@login_required
@require_POST
def unfollow_user(request, user_id):
    """إلغاء متابعة مستخدم"""
    user_to_unfollow = get_object_or_404(User, id=user_id)

    request.user.unfollow(user_to_unfollow)
    return JsonResponse({
        'status': 'unfollowed',
        'followers_count': user_to_unfollow.get_followers_count()
    })


@login_required
def followers_list(request):
    """قائمة المتابعين"""
    followers = request.user.followers.all()
    return render(request, 'accounts/followers.html', {'followers': followers})


@login_required
def following_list(request):
    """قائمة المتابَعين"""
    following = request.user.following.all()
    return render(request, 'accounts/following.html', {'following': following})


def users_list(request):
    """قائمة جميع المستخدمين مع عرض مستوياتهم"""
    users = User.objects.filter(is_active=True)

    # فلترة حسب المستوى
    role_filter = request.GET.get('role')
    if role_filter:
        users = users.filter(role=role_filter)

    # Add following status for authenticated users
    if request.user.is_authenticated:
        for user in users:
            user.is_followed = request.user.is_following(user)

    context = {
        'users': users,
        'roles': User.USER_ROLES,
        'current_role_filter': role_filter,
    }
    return render(request, 'accounts/user_list.html', context)