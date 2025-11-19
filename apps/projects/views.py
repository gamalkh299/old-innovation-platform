# apps/projects/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponseForbidden
from django.db.models import Q, Count, Avg
from django.core.paginator import Paginator
from django.utils import timezone
from .models import Project, Task
from .forms import ProjectForm, TaskForm
from django.contrib.auth import get_user_model
from apps.ideas.models import Idea

User = get_user_model()


def projects_list(request):
    """قائمة المشاريع"""
    # جلب جميع المشاريع
    projects = Project.objects.all()

    # البحث
    search_query = request.GET.get('search', '')
    if search_query:
        projects = projects.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    # الفلترة حسب الحالة
    status_filter = request.GET.get('status', '')
    if status_filter and status_filter != 'all':
        projects = projects.filter(status=status_filter)

    # الترتيب
    sort_by = request.GET.get('sort', '-created_at')
    projects = projects.order_by(sort_by)

    # إضافة معلومات إضافية لكل مشروع
    projects = projects.annotate(
        tasks_count=Count('tasks'),
        completed_tasks=Count('tasks', filter=Q(tasks__status='completed')),
        team_size=Count('team_members', distinct=True)
    )

    # الإحصائيات
    stats = {
        'total_projects': Project.objects.count(),
        'in_progress': Project.objects.filter(status='in_progress').count(),
        'completed': Project.objects.filter(status='completed').count(),
        'planning': Project.objects.filter(status='planning').count(),
        'on_hold': Project.objects.filter(status='on_hold').count(),
        'total_team_members': Project.objects.values('team_members').distinct().count(),
    }

    # الترقيم (Pagination)
    paginator = Paginator(projects, 9)  # 9 مشاريع في الصفحة
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # التحقق من صلاحيات المستخدم لإظهار زر إنشاء المشروع
    can_create_project = False
    if request.user.is_authenticated:
        can_create_project = request.user.is_executive() or request.user.is_committee_member()

    context = {
        'page_obj': page_obj,
        'projects': page_obj.object_list,
        'stats': stats,
        'search_query': search_query,
        'status_filter': status_filter,
        'current_sort': sort_by,
        'can_create_project': can_create_project,  # إضافة متغير الصلاحية
    }

    return render(request, 'projects/project_list.html', context)


@login_required
def create_project(request):
    """إنشاء مشروع - متاح فقط للمدير التنفيذي وعضو لجنة الابتكار"""

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or request.user.is_committee_member()):
        messages.error(request,
                       'عذراً، ليس لديك صلاحية إنشاء مشروع جديد. هذه الصلاحية متاحة فقط للمدير التنفيذي للابتكار وأعضاء لجنة الابتكار.')
        return redirect('projects:list')

    # استيراد نموذج Idea
    from apps.ideas.models import Idea

    if request.method == 'POST':
        # إنشاء المشروع يدوياً
        project = Project(
            name=request.POST.get('name'),
            description=request.POST.get('description'),
            status=request.POST.get('status', 'planning'),
            start_date=request.POST.get('start_date'),
            end_date=request.POST.get('end_date'),
            budget=request.POST.get('budget') or None,
            project_manager=request.user,
            progress=0
        )

        # ربط الفكرة إن وجدت
        idea_id = request.POST.get('idea')
        if idea_id:
            try:
                idea = Idea.objects.get(id=idea_id, status='approved')
                project.idea = idea
            except Idea.DoesNotExist:
                pass

        try:
            project.save()

            # إضافة أعضاء الفريق
            team_members = request.POST.getlist('team_members')
            if team_members:
                project.team_members.set(team_members)

            messages.success(request, 'تم إنشاء المشروع بنجاح')
            return redirect('projects:detail', project_id=project.id)
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')

    # جلب الأفكار المعتمدة من قاعدة البيانات
    approved_ideas = Idea.objects.filter(status='approved').select_related('submitter', 'category')

    # جلب المستخدمين النشطين
    from django.contrib.auth import get_user_model
    User = get_user_model()
    users = User.objects.filter(is_active=True).exclude(id=request.user.id)

    context = {
        'ideas': approved_ideas,
        'users': users,
        'user_role': request.user.get_role_display(),  # إضافة دور المستخدم للعرض
    }
    return render(request, 'projects/project_create.html', context)


def project_detail(request, project_id):
    """تفاصيل المشروع"""
    project = get_object_or_404(Project, id=project_id)

    # جلب المهام المرتبطة
    tasks = project.tasks.all().order_by('-priority', 'due_date')

    # إحصائيات المشروع
    stats = {
        'total_tasks': tasks.count(),
        'completed_tasks': tasks.filter(status='completed').count(),
        'pending_tasks': tasks.filter(status='pending').count(),
        'in_progress_tasks': tasks.filter(status='in_progress').count(),
        'budget_spent': float(project.budget) * (project.progress / 100) if project.budget else 0,
        'days_remaining': (project.end_date - timezone.now().date()).days if project.end_date else 0,
    }

    # النشاط الأخير (يمكن إضافة نموذج Activity لتتبع النشاطات)
    recent_activities = []  # سيتم ملؤها من نموذج Activity إن وجد

    # جلب جميع المستخدمين للـ modal (إضافة أعضاء)
    from django.contrib.auth import get_user_model
    User = get_user_model()
    all_users = User.objects.filter(is_active=True).exclude(
        id__in=project.team_members.values_list('id', flat=True)
    ).exclude(id=project.project_manager.id if project.project_manager else None)

    # التحقق من صلاحيات المستخدم
    can_edit_project = False
    can_delete_project = False
    if request.user.is_authenticated:
        # يمكن للمدير التنفيذي وعضو اللجنة ومدير المشروع التعديل
        can_edit_project = (
                request.user.is_executive() or
                request.user.is_committee_member() or
                request.user == project.project_manager
        )
        # يمكن للمدير التنفيذي ومدير المشروع الحذف فقط
        can_delete_project = (
                request.user.is_executive() or
                request.user == project.project_manager
        )

    context = {
        'project': project,
        'tasks': tasks[:5],  # أول 5 مهام
        'stats': stats,
        'recent_activities': recent_activities,
        'team_members': project.team_members.all(),
        'users': all_users,  # للـ modal
        'can_edit_project': can_edit_project,
        'can_delete_project': can_delete_project,
    }

    return render(request, 'projects/project_detail.html', context)


@login_required
def edit_project(request, project_id):
    """تعديل المشروع"""
    project = get_object_or_404(Project, id=project_id)

    # التحقق من الصلاحيات - المدير التنفيذي وعضو اللجنة ومدير المشروع
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == project.project_manager):
        messages.error(request, 'ليس لديك صلاحية لتعديل هذا المشروع')
        return redirect('projects:detail', project_id=project_id)

    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, 'تم تحديث المشروع بنجاح')
            return redirect('projects:detail', project_id=project_id)
    else:
        form = ProjectForm(instance=project)

    context = {
        'form': form,
        'project': project,
    }
    return render(request, 'projects/project_edit.html', context)


@login_required
def delete_project(request, project_id):
    """حذف المشروع"""
    project = get_object_or_404(Project, id=project_id)

    # التحقق من الصلاحيات - المدير التنفيذي ومدير المشروع فقط
    if not (request.user.is_executive() or request.user == project.project_manager):
        messages.error(request, 'ليس لديك صلاحية لحذف هذا المشروع')
        return redirect('projects:detail', project_id=project_id)

    if request.method == 'POST':
        project.delete()
        messages.success(request, 'تم حذف المشروع بنجاح')
        return redirect('projects:list')

    return render(request, 'projects/project_confirm_delete.html', {'project': project})


@login_required
def project_dashboard(request, project_id):
    """لوحة تحكم المشروع"""
    project = get_object_or_404(Project, id=project_id)

    # التحقق من الصلاحيات - متاح للمدير التنفيذي وعضو اللجنة ومدير المشروع وأعضاء الفريق
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == project.project_manager or
            request.user in project.team_members.all()):
        messages.error(request, 'ليس لديك صلاحية لعرض لوحة تحكم هذا المشروع')
        return redirect('projects:detail', project_id=project_id)

    # إحصائيات مفصلة
    tasks = project.tasks.all()

    # بيانات الرسوم البيانية
    chart_data = {
        'progress_labels': ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو'],
        'progress_actual': [0, 15, 35, 45, 55, project.progress],
        'progress_planned': [0, 20, 40, 60, 80, 100],
        'task_distribution': {
            'completed': tasks.filter(status='completed').count(),
            'in_progress': tasks.filter(status='in_progress').count(),
            'pending': tasks.filter(status='pending').count(),
        },
        'budget_data': {
            'total': float(project.budget) if project.budget else 0,
            'spent': float(project.budget * project.progress / 100) if project.budget else 0,
            'remaining': float(project.budget * (100 - project.progress) / 100) if project.budget else 0,
        }
    }

    # أداء الفريق
    team_performance = []
    for member in project.team_members.all():
        member_tasks = tasks.filter(assigned_to=member)
        performance = {
            'member': member,
            'completed_tasks': member_tasks.filter(status='completed').count(),
            'total_tasks': member_tasks.count(),
            'performance_percentage': (member_tasks.filter(
                status='completed').count() / member_tasks.count() * 100) if member_tasks.count() > 0 else 0
        }
        team_performance.append(performance)

    context = {
        'project': project,
        'chart_data': chart_data,
        'team_performance': team_performance,
        'tasks': tasks,
    }

    return render(request, 'projects/project_dashboard.html', context)


@login_required
def add_member(request, project_id):
    """إضافة عضو للمشروع"""
    project = get_object_or_404(Project, id=project_id)

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == project.project_manager):
        return JsonResponse({'success': False, 'message': 'ليس لديك صلاحية لإضافة أعضاء'})

    if request.method == 'POST':
        from django.contrib.auth import get_user_model
        User = get_user_model()

        user_id = request.POST.get('user_id')
        user = get_object_or_404(User, id=user_id)
        project.team_members.add(user)

        return JsonResponse({
            'success': True,
            'message': 'تم إضافة العضو بنجاح',
            'member': {
                'id': user.id,
                'name': user.get_full_name() or user.username,
                'avatar': user.avatar.url if hasattr(user, 'avatar') and user.avatar else None
            }
        })

    return JsonResponse({'success': False, 'message': 'طريقة غير صحيحة'})


@login_required
def remove_member(request, project_id):
    """إزالة عضو من المشروع"""
    project = get_object_or_404(Project, id=project_id)

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == project.project_manager):
        return JsonResponse({'success': False, 'message': 'ليس لديك صلاحية لإزالة أعضاء'})

    if request.method == 'POST':
        from django.contrib.auth import get_user_model
        User = get_user_model()

        user_id = request.POST.get('user_id')
        user = get_object_or_404(User, id=user_id)
        project.team_members.remove(user)

        return JsonResponse({
            'success': True,
            'message': 'تم إزالة العضو بنجاح'
        })

    return JsonResponse({'success': False, 'message': 'طريقة غير صحيحة'})


@login_required
def update_progress(request, project_id):
    """تحديث تقدم المشروع"""
    project = get_object_or_404(Project, id=project_id)

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == project.project_manager):
        return JsonResponse({'success': False, 'message': 'ليس لديك صلاحية لتحديث التقدم'})

    if request.method == 'POST':
        progress = request.POST.get('progress', 0)
        try:
            progress = int(progress)
            if 0 <= progress <= 100:
                project.progress = progress
                if progress == 100:
                    project.status = 'completed'
                    project.actual_end_date = timezone.now().date()
                project.save()

                return JsonResponse({
                    'success': True,
                    'message': 'تم تحديث التقدم بنجاح',
                    'progress': progress
                })
        except ValueError:
            pass

    return JsonResponse({'success': False, 'message': 'قيمة غير صحيحة'})


def tasks_list(request, project_id):
    """قائمة مهام المشروع"""
    project = get_object_or_404(Project, id=project_id)
    tasks = project.tasks.all().order_by('-priority', 'due_date')

    # الفلترة
    status_filter = request.GET.get('status')
    if status_filter:
        tasks = tasks.filter(status=status_filter)

    priority_filter = request.GET.get('priority')
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)

    # حساب الإحصائيات
    all_tasks = project.tasks.all()
    stats = {
        'total': all_tasks.count(),
        'pending': all_tasks.filter(status='pending').count(),
        'in_progress': all_tasks.filter(status='in_progress').count(),
        'completed': all_tasks.filter(status='completed').count(),
        'cancelled': all_tasks.filter(status='cancelled').count(),
    }

    context = {
        'project': project,
        'tasks': tasks,
        'stats': stats,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
    }

    return render(request, 'projects/task_list.html', context)


@login_required
def create_task(request, project_id):
    """إنشاء مهمة جديدة"""
    project = get_object_or_404(Project, id=project_id)

    # التحقق من الصلاحيات - يمكن لمدير المشروع وأعضاء الفريق إضافة مهام
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == project.project_manager or
            request.user in project.team_members.all()):
        messages.error(request, 'ليس لديك صلاحية لإضافة مهام لهذا المشروع')
        return redirect('projects:tasks_list', project_id=project_id)

    if request.method == 'POST':
        # إنشاء المهمة يدوياً بدون استخدام النموذج في البداية
        task = Task(
            project=project,
            title=request.POST.get('title'),
            description=request.POST.get('description'),
            priority=request.POST.get('priority', 'medium'),
            status=request.POST.get('status', 'pending'),
            due_date=request.POST.get('due_date')
        )

        # حفظ الملف المرفق إن وجد
        if 'attachments' in request.FILES:
            task.attachments = request.FILES['attachments']

        try:
            task.save()

            # إضافة المستخدمين المعينين
            assigned_users = request.POST.getlist('assigned_to')
            if assigned_users:
                task.assigned_to.set(assigned_users)

            messages.success(request, 'تم إنشاء المهمة بنجاح')

            # التحقق من الإجراء المطلوب
            if request.POST.get('action') == 'save_and_new':
                return redirect('projects:task_create', project_id=project_id)
            else:
                return redirect('projects:tasks_list', project_id=project_id)

        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')

    context = {
        'project': project,
    }
    return render(request, 'projects/task_create.html', context)


def task_detail(request, task_id):
    """تفاصيل المهمة"""
    task = get_object_or_404(Task, id=task_id)

    context = {
        'task': task,
        'project': task.project,
        'now': timezone.now(),  # للتحقق من المهام المتأخرة
    }
    return render(request, 'projects/task_detail.html', context)


@login_required
def edit_task(request, task_id):
    """تعديل المهمة"""
    task = get_object_or_404(Task, id=task_id)
    project = task.project

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == project.project_manager or
            request.user in project.team_members.all()):
        messages.error(request, 'ليس لديك صلاحية لتعديل هذه المهمة')
        return redirect('projects:task_detail', task_id=task_id)

    if request.method == 'POST':
        # تحديث البيانات
        task.title = request.POST.get('title')
        task.description = request.POST.get('description')
        task.priority = request.POST.get('priority', 'medium')
        task.status = request.POST.get('status', 'pending')
        task.due_date = request.POST.get('due_date')

        # معالجة المرفقات
        keep_attachment = request.POST.get('keep_attachment', 'true')
        if keep_attachment == 'false' and task.attachments:
            # حذف الملف القديم
            task.attachments.delete()
            task.attachments = None

        if 'attachments' in request.FILES:
            # حذف الملف القديم إن وجد
            if task.attachments:
                task.attachments.delete()
            # رفع الملف الجديد
            task.attachments = request.FILES['attachments']

        # تحديث تاريخ الإكمال إذا تم تغيير الحالة لمكتملة
        if task.status == 'completed' and not task.completed_at:
            task.completed_at = timezone.now()
        elif task.status != 'completed':
            task.completed_at = None

        try:
            task.save()

            # تحديث المستخدمين المعينين
            assigned_users = request.POST.getlist('assigned_to')
            task.assigned_to.set(assigned_users)

            messages.success(request, 'تم تحديث المهمة بنجاح')

            # التحقق من الإجراء المطلوب
            if request.POST.get('action') == 'save_and_continue':
                return redirect('projects:task_edit', task_id=task_id)
            else:
                return redirect('projects:task_detail', task_id=task_id)

        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')

    context = {
        'task': task,
        'project': task.project,
        'now': timezone.now(),
    }
    return render(request, 'projects/task_edit.html', context)


@login_required
def delete_task(request, task_id):
    """حذف المهمة"""
    task = get_object_or_404(Task, id=task_id)
    project = task.project

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == project.project_manager):
        return JsonResponse({'success': False, 'message': 'ليس لديك صلاحية لحذف هذه المهمة'})

    if request.method == 'POST':
        task.delete()
        return JsonResponse({'success': True, 'message': 'تم حذف المهمة بنجاح'})

    return JsonResponse({'success': False, 'message': 'طريقة غير صحيحة'})


@login_required
def complete_task(request, task_id):
    """إكمال المهمة"""
    task = get_object_or_404(Task, id=task_id)

    if request.method == 'POST':
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()

        # تحديث تقدم المشروع
        project = task.project
        total_tasks = project.tasks.count()
        completed_tasks = project.tasks.filter(status='completed').count()
        if total_tasks > 0:
            project.progress = int((completed_tasks / total_tasks) * 100)
            project.save()

        return JsonResponse({
            'success': True,
            'message': 'تم إكمال المهمة بنجاح',
            'completed_at': task.completed_at.strftime('%Y-%m-%d %H:%M') if task.completed_at else None
        })

    return JsonResponse({'success': False, 'message': 'طريقة غير صحيحة'})


@login_required
def assign_task(request, task_id):
    """تعيين المهمة لمستخدم"""
    task = get_object_or_404(Task, id=task_id)
    project = task.project

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == project.project_manager):
        return JsonResponse({'success': False, 'message': 'ليس لديك صلاحية لتعيين المهام'})

    if request.method == 'POST':
        from django.contrib.auth import get_user_model
        User = get_user_model()

        user_ids = request.POST.getlist('user_ids[]')
        users = User.objects.filter(id__in=user_ids)
        task.assigned_to.set(users)

        return JsonResponse({
            'success': True,
            'message': 'تم تعيين المهمة بنجاح',
            'assigned_to': [{'id': u.id, 'name': u.get_full_name() or u.username} for u in users]
        })

    return JsonResponse({'success': False, 'message': 'طريقة غير صحيحة'})


@login_required
def my_projects(request):
    """المشاريع الخاصة بالمستخدم"""
    # المشاريع التي يديرها المستخدم
    managed_projects = Project.objects.filter(project_manager=request.user)

    # المشاريع التي يشارك فيها المستخدم
    member_projects = Project.objects.filter(team_members=request.user)

    # دمج القوائم وإزالة التكرار
    all_projects = (managed_projects | member_projects).distinct()

    context = {
        'projects': all_projects,
        'managed_projects': managed_projects,
        'member_projects': member_projects,
    }

    return render(request, 'projects/my_projects.html', context)


def active_projects(request):
    """المشاريع النشطة"""
    projects = Project.objects.filter(
        status__in=['planning', 'in_progress']
    ).order_by('-created_at')

    context = {
        'projects': projects,
        'page_title': 'المشاريع النشطة',
    }

    return render(request, 'projects/project_list.html', context)


def completed_projects(request):
    """المشاريع المكتملة"""
    projects = Project.objects.filter(
        status='completed'
    ).order_by('-actual_end_date', '-end_date')

    context = {
        'projects': projects,
        'page_title': 'المشاريع المكتملة',
    }

    return render(request, 'projects/project_list.html', context)


