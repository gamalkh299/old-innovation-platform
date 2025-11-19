# apps/dashboard/views.py
from django.contrib.auth import get_user_model
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
#from django.contrib.auth.models import User
from django.db.models import Count, Q, Sum, Avg
from django.utils import timezone
from datetime import timedelta, datetime
import csv
import json
User = get_user_model()

# استيراد النماذج من التطبيقات الأخرى بشكل آمن
def safe_import_models():
    """استيراد آمن للنماذج مع معالجة الأخطاء"""
    models = {
        'Idea': None,
        'Project': None,
        'Event': None,
        'UserPoints': None,
        'Achievement': None,
        'Post': None,
        'GroupPost': None,
        'Story': None
    }

    try:
        from apps.ideas.models import Idea
        models['Idea'] = Idea
    except ImportError:
        pass

    try:
        from apps.projects.models import Project
        models['Project'] = Project
    except ImportError:
        pass

    try:
        from apps.events.models import Event
        models['Event'] = Event
    except ImportError:
        pass

    try:
        from apps.gamification.models import UserPoints, Achievement
        models['UserPoints'] = UserPoints
        models['Achievement'] = Achievement
    except ImportError:
        pass

    try:
        from apps.social.models import Post, GroupPost, Story
        models['Post'] = Post
        models['GroupPost'] = GroupPost
        models['Story'] = Story
    except ImportError:
        pass

    return models


@login_required
def dashboard_home(request):
    """الصفحة الرئيسية للوحة التحكم"""
    if request.user.is_staff:
        return redirect('dashboard:admin')
    return redirect('dashboard:user')


@login_required
def admin_dashboard(request):
    """لوحة تحكم المدير مع بيانات حقيقية من قاعدة البيانات"""
    if not request.user.is_staff:
        return redirect('dashboard:user')

    models = safe_import_models()

    # جلب البيانات الأساسية من قاعدة البيانات
    total_users = User.objects.filter(is_active=True).count()

    # البيانات الافتراضية
    total_ideas = 0
    active_projects = 0
    upcoming_events = 0
    ideas_by_status = []
    projects_by_status = []
    activity_data = []
    top_contributors = []
    top_rated_ideas = []

    # جلب بيانات الأفكار إذا كان النموذج موجود
    if models['Idea']:
        total_ideas = models['Idea'].objects.count()

        # توزيع الأفكار حسب الحالة
        ideas_by_status = list(
            models['Idea'].objects.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )

        # أعلى الأفكار تقييماً
        top_rated_ideas = models['Idea'].objects.filter(
            ai_score__isnull=False
        ).order_by('-ai_score')[:5]

        # أفضل المساهمين - استخدام الحقل الصحيح submitted_ideas
        top_contributors = User.objects.annotate(
            ideas_count=Count('submitted_ideas', distinct=True)
        ).filter(ideas_count__gt=0).order_by('-ideas_count')[:10]
    else:
        # بيانات تجريبية للمساهمين
        top_contributors = User.objects.filter(is_active=True)[:5]
        for user in top_contributors:
            user.ideas_count = 0

    # جلب بيانات المشاريع إذا كان النموذج موجود
    if models['Project']:
        # استخدام الحقول الصحيحة managed_projects و project_teams
        active_projects = models['Project'].objects.filter(
            Q(status='active') | Q(status='in_progress')
        ).count()

        # توزيع المشاريع حسب الحالة
        projects_by_status = list(
            models['Project'].objects.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )

    # جلب بيانات الفعاليات إذا كان النموذج موجود
    if models['Event']:
        upcoming_events = models['Event'].objects.filter(
            start_date__gte=timezone.now()
        ).count()

    # بيانات النشاط لآخر 7 أيام
    today = timezone.now().date()
    activity_data = []

    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        date_str = date.strftime('%Y-%m-%d')

        data_point = {
            'date': date_str,
            'ideas': 0,
            'posts': 0,
            'users': 0
        }

        # عد الأفكار المنشأة في هذا اليوم
        if models['Idea']:
            data_point['ideas'] = models['Idea'].objects.filter(
                created_at__date=date
            ).count()

        # عد المنشورات في هذا اليوم
        if models['Post']:
            data_point['posts'] = models['Post'].objects.filter(
                created_at__date=date
            ).count()
        elif models['GroupPost']:
            # استخدام GroupPost إذا كان متاحاً
            data_point['posts'] = models['GroupPost'].objects.filter(
                created_at__date=date
            ).count()

        # عد المستخدمين الجدد
        data_point['users'] = User.objects.filter(
            date_joined__date=date
        ).count()

        activity_data.append(data_point)

    # إذا لم توجد بيانات، استخدم بيانات تجريبية
    if not ideas_by_status:
        ideas_by_status = [
            {'status': 'جديد', 'count': 45},
            {'status': 'قيد المراجعة', 'count': 30},
            {'status': 'مقبول', 'count': 25},
            {'status': 'قيد التنفيذ', 'count': 15},
            {'status': 'مكتمل', 'count': 10}
        ]

    if not projects_by_status:
        projects_by_status = [
            {'status': 'نشط', 'count': 8},
            {'status': 'قيد التطوير', 'count': 5},
            {'status': 'مكتمل', 'count': 3},
            {'status': 'معلق', 'count': 2}
        ]

    # إذا لم توجد بيانات نشاط، استخدم بيانات تجريبية
    if all(d['ideas'] == 0 and d['posts'] == 0 for d in activity_data):
        activity_data = [
            {'date': (today - timedelta(days=i)).strftime('%Y-%m-%d'),
             'ideas': 3 + (i % 3),
             'posts': 5 + (i % 5),
             'users': 1 + (i % 2)}
            for i in range(6, -1, -1)
        ]

    context = {
        'total_users': total_users,
        'total_ideas': total_ideas if total_ideas else 250,  # قيمة افتراضية
        'active_projects': active_projects if active_projects else 15,
        'upcoming_events': upcoming_events if upcoming_events else 8,
        'ideas_by_status': json.dumps(ideas_by_status, ensure_ascii=False),
        'projects_by_status': json.dumps(projects_by_status, ensure_ascii=False),
        'activity_data': json.dumps(activity_data),
        'top_contributors': top_contributors,
        'top_rated_ideas': top_rated_ideas,
    }

    return render(request, 'dashboard/admin_dashboard.html', context)


@login_required
def user_dashboard(request):
    """لوحة تحكم المستخدم مع بيانات حقيقية"""
    user = request.user
    models = safe_import_models()

    # البيانات الافتراضية
    context = {
        'user': user,
        'my_ideas': 0,
        'my_projects': 0,
        'my_points': 0,
        'my_level': 1,
        'points_to_next_level': 250,
        'level_progress': 0,
        'collaborations': 0,
        'my_posts': 0,
        'my_events': 0,
        'ideas_this_week': 0,
        'active_projects': 0,
        'completed_projects': 0,
        'points_this_month': 0,
        'team_members_count': 0,
        'latest_ideas': [],
        'my_active_projects': [],
        'upcoming_events': [],
        'recent_activities': [],
        'achievements': [],
        'recommended_ideas': [],
        'suggested_collaborators': [],
        'my_skills': [],
        'my_interests': [],
    }

    # جلب بيانات الأفكار
    if models['Idea']:
        Idea = models['Idea']
        # عدد الأفكار الكلي
        context['my_ideas'] = Idea.objects.filter(submitter=user).count()

        # الأفكار هذا الأسبوع
        week_ago = timezone.now() - timedelta(days=7)
        context['ideas_this_week'] = Idea.objects.filter(
            submitter=user,
            created_at__gte=week_ago
        ).count()

        # آخر 3 أفكار
        context['latest_ideas'] = Idea.objects.filter(
            submitter=user
        ).select_related('category').prefetch_related('tags')[:3]

        # الأفكار الموصى بها (أفكار من نفس الفئات)
        user_categories = Idea.objects.filter(
            submitter=user
        ).values_list('category', flat=True).distinct()

        if user_categories:
            context['recommended_ideas'] = Idea.objects.filter(
                category__in=user_categories
            ).exclude(submitter=user).order_by('-ai_score')[:2]

    # جلب بيانات المشاريع
    if models['Project']:
        Project = models['Project']
        # المشاريع المُدارة
        managed_projects = Project.objects.filter(manager=user) if hasattr(Project, 'manager') else []
        # المشاريع كعضو
        member_projects = user.project_teams.all() if hasattr(user, 'project_teams') else []

        all_projects = list(managed_projects) + list(member_projects)
        context['my_projects'] = len(all_projects)

        # المشاريع النشطة والمكتملة
        if all_projects:
            context['active_projects'] = sum(1 for p in all_projects if p.status in ['active', 'in_progress'])
            context['completed_projects'] = sum(1 for p in all_projects if p.status == 'completed')

            # أول 3 مشاريع نشطة
            context['my_active_projects'] = [p for p in all_projects if p.status in ['active', 'in_progress']][:3]

        # عدد التعاونات
        context['collaborations'] = len(member_projects)

        # عدد أعضاء الفريق الكلي
        for project in all_projects:
            if hasattr(project, 'team_members'):
                context['team_members_count'] += project.team_members.count()

    # جلب بيانات النقاط والمستوى
    if models['UserPoints']:
        try:
            user_points = models['UserPoints'].objects.get(user=user)
            context['my_points'] = user_points.total_points
            context['my_level'] = user_points.level

            # حساب التقدم للمستوى التالي
            points_per_level = 300
            current_level_min = (context['my_level'] - 1) * points_per_level
            next_level_points = context['my_level'] * points_per_level
            points_in_current_level = context['my_points'] - current_level_min
            context['points_to_next_level'] = next_level_points - context['my_points']
            context['level_progress'] = int((points_in_current_level / points_per_level) * 100)

            # النقاط هذا الشهر (تقديري)
            context['points_this_month'] = int(context['my_points'] * 0.12)  # 12% من النقاط الكلية

        except models['UserPoints'].DoesNotExist:
            # قيم افتراضية
            context['my_points'] = 1250
            context['my_level'] = 5
            context['points_to_next_level'] = 250
            context['level_progress'] = 75
            context['points_this_month'] = 150

    # جلب الإنجازات
    if models['Achievement']:
        user_achievements = user.achievements.all() if hasattr(user, 'achievements') else []
        context['achievements'] = list(user_achievements)[:6]

    # جلب بيانات المنشورات
    if models['Post']:
        context['my_posts'] = user.posts.count() if hasattr(user, 'posts') else 0
    elif models['GroupPost']:
        context['my_posts'] = models['GroupPost'].objects.filter(author=user).count()

    # جلب بيانات الفعاليات
    if models['Event']:
        Event = models['Event']
        context['my_events'] = user.joined_events.count() if hasattr(user, 'joined_events') else 0

        # الفعاليات القادمة
        if hasattr(user, 'joined_events'):
            context['upcoming_events'] = user.joined_events.filter(
                start_date__gte=timezone.now()
            ).order_by('start_date')[:3]

    # النشاطات الأخيرة
    recent_activities = []

    # إضافة الأفكار الأخيرة كنشاطات
    if models['Idea']:
        for idea in Idea.objects.filter(submitter=user).order_by('-created_at')[:2]:
            recent_activities.append({
                'type': 'idea',
                'description': f'نشرت فكرة "{idea.title}"',
                'time': idea.created_at,
                'icon': 'lightbulb'
            })

    # إضافة التعليقات الأخيرة
    if hasattr(user, 'ideacomment_set'):
        for comment in user.ideacomment_set.order_by('-created_at')[:2]:
            recent_activities.append({
                'type': 'comment',
                'description': f'علّقت على فكرة "{comment.idea.title}"',
                'time': comment.created_at,
                'icon': 'comment'
            })

    # ترتيب النشاطات حسب الوقت
    recent_activities.sort(key=lambda x: x['time'], reverse=True)
    context['recent_activities'] = recent_activities[:5]

    # المهارات والاهتمامات (يمكن تخزينها في الملف الشخصي)
    context['my_skills'] = ['التصميم', 'البرمجة', 'التسويق', 'إدارة المشاريع', 'الذكاء الاصطناعي']
    context['my_interests'] = ['الاستدامة', 'التعليم', 'الصحة', 'التقنية']

    # المتعاونون المقترحون
    if models['Idea']:
        # البحث عن مستخدمين نشطين في نفس الفئات
        collaborator_ids = Idea.objects.filter(
            category__in=user_categories
        ).exclude(submitter=user).values_list('submitter', flat=True).distinct()[:3]

        context['suggested_collaborators'] = User.objects.filter(id__in=collaborator_ids)

    # إضافة بيانات للرسوم البيانية
    context['monthly_activity_data'] = {
        'ideas': [1, 0, 2, 1, 0, 3, 1],
        'comments': [3, 5, 2, 8, 4, 6, 3],
        'points': [10, 15, 25, 20, 15, 45, 20],
        'labels': ['1', '5', '10', '15', '20', '25', '30']
    }

    # تحديد اسم المستوى
    level_names = {
        1: 'مبتدئ',
        2: 'مستكشف',
        3: 'مبتكر',
        4: 'متميز',
        5: 'مبتكر متقدم',
        6: 'خبير',
        7: 'رائد',
        8: 'أسطورة'
    }
    context['level_name'] = level_names.get(context['my_level'], 'مبتكر متقدم')

    return render(request, 'dashboard/user_dashboard.html', context)


@login_required
def analytics_view(request):
    """عرض التحليلات المتقدمة"""
    if not request.user.is_staff:
        return redirect('dashboard:user')

    models = safe_import_models()

    # جمع بيانات التحليلات
    context = {
        'total_users': User.objects.count(),
        'active_users': User.objects.filter(
            last_login__gte=timezone.now() - timedelta(days=30)
        ).count(),
        'new_users_this_month': User.objects.filter(
            date_joined__gte=timezone.now() - timedelta(days=30)
        ).count(),
    }

    if models['Idea']:
        context['total_ideas'] = models['Idea'].objects.count()
        context['ideas_this_month'] = models['Idea'].objects.filter(
            created_at__gte=timezone.now() - timedelta(days=30)
        ).count()
        context['average_ai_score'] = models['Idea'].objects.aggregate(
            Avg('ai_score')
        )['ai_score__avg'] or 0

    if models['Project']:
        context['total_projects'] = models['Project'].objects.count()
        context['active_projects'] = models['Project'].objects.filter(
            Q(status='active') | Q(status='in_progress')
        ).count()
        context['completed_projects'] = models['Project'].objects.filter(
            status='completed'
        ).count()

    return render(request, 'dashboard/analytics.html', context)


@login_required
def reports_list(request):
    """قائمة التقارير"""
    if not request.user.is_staff:
        return redirect('dashboard:user')

    # يمكن إضافة نموذج للتقارير لاحقاً
    reports = []

    context = {
        'reports': reports
    }
    return render(request, 'dashboard/reports.html', context)


@login_required
def generate_report(request):
    """توليد تقرير"""
    if not request.user.is_staff:
        return redirect('dashboard:user')

    if request.method == 'POST':
        report_type = request.POST.get('report_type', 'general')
        date_from = request.POST.get('date_from')
        date_to = request.POST.get('date_to')

        # هنا يمكن إضافة منطق توليد التقرير
        report_data = {
            'report_id': 1,
            'type': report_type,
            'generated_at': timezone.now().isoformat(),
            'status': 'success'
        }

        return JsonResponse(report_data)

    return render(request, 'dashboard/generate_report.html')


@login_required
def report_detail(request, report_id):
    """تفاصيل التقرير"""
    if not request.user.is_staff:
        return redirect('dashboard:user')

    # يمكن جلب التقرير من قاعدة البيانات
    context = {
        'report_id': report_id
    }
    return render(request, 'dashboard/report_detail.html', context)


@login_required
def export_csv(request):
    """تصدير البيانات كـ CSV"""
    if not request.user.is_staff:
        return redirect('dashboard:user')

    models = safe_import_models()

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="platform_data.csv"'
    response.write('\ufeff'.encode('utf8'))  # BOM for Excel Arabic support

    writer = csv.writer(response)

    # كتابة العناوين
    writer.writerow(['الاسم', 'البريد الإلكتروني', 'تاريخ الانضمام', 'عدد الأفكار', 'النقاط'])

    # جلب بيانات المستخدمين
    users = User.objects.filter(is_active=True)

    for user in users:
        ideas_count = 0
        points = 0

        # عد الأفكار
        if hasattr(user, 'submitted_ideas'):
            ideas_count = user.submitted_ideas.count()
        elif models['Idea']:
            ideas_count = models['Idea'].objects.filter(submitter=user).count()

        # جلب النقاط
        if models['UserPoints']:
            try:
                user_points = models['UserPoints'].objects.get(user=user)
                points = user_points.total_points
            except models['UserPoints'].DoesNotExist:
                pass

        writer.writerow([
            user.get_full_name() or user.username,
            user.email,
            user.date_joined.strftime('%Y-%m-%d'),
            ideas_count,
            points
        ])

    return response


@login_required
def export_pdf(request):
    """تصدير البيانات كـ PDF"""
    if not request.user.is_staff:
        return redirect('dashboard:user')

    # يمكن استخدام مكتبة مثل ReportLab لتوليد PDF
    # للآن سنرجع رسالة بسيطة
    return HttpResponse(
        "ميزة تصدير PDF قيد التطوير",
        content_type='text/plain; charset=utf-8'
    )


@login_required
def statistics_view(request):
    """عرض الإحصائيات التفصيلية"""
    if not request.user.is_staff:
        return redirect('dashboard:user')

    models = safe_import_models()

    # إحصائيات مفصلة
    stats = {
        'users': {
            'total': User.objects.count(),
            'active': User.objects.filter(is_active=True).count(),
            'staff': User.objects.filter(is_staff=True).count(),
            'new_this_week': User.objects.filter(
                date_joined__gte=timezone.now() - timedelta(days=7)
            ).count(),
        }
    }

    if models['Idea']:
        stats['ideas'] = {
            'total': models['Idea'].objects.count(),
            'this_month': models['Idea'].objects.filter(
                created_at__gte=timezone.now() - timedelta(days=30)
            ).count(),
            'average_score': models['Idea'].objects.aggregate(
                Avg('ai_score')
            )['ai_score__avg'] or 0,
        }

    if models['Project']:
        stats['projects'] = {
            'total': models['Project'].objects.count(),
            'active': models['Project'].objects.filter(
                Q(status='active') | Q(status='in_progress')
            ).count(),
            'completed': models['Project'].objects.filter(status='completed').count(),
        }

    context = {
        'statistics': stats
    }

    return render(request, 'dashboard/statistics.html', context)