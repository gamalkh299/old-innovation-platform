# apps/gamification/views.py
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Q, F, Case, When, IntegerField
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model

User = get_user_model()


def calculate_user_score(user, period='all_time'):
    """حساب نقاط المستخدم بناءً على نشاطه"""
    score = 0

    # تحديد الفترة الزمنية
    if period == 'daily':
        date_filter = timezone.now() - timedelta(days=1)
    elif period == 'weekly':
        date_filter = timezone.now() - timedelta(days=7)
    elif period == 'monthly':
        date_filter = timezone.now() - timedelta(days=30)
    else:
        date_filter = None

    # حساب النقاط من الأفكار
    try:
        from apps.ideas.models import Idea
        ideas_query = user.submitted_ideas.all()
        if date_filter:
            ideas_query = ideas_query.filter(created_at__gte=date_filter)
        score += ideas_query.count() * 50  # 50 نقطة لكل فكرة
    except:
        pass

    # حساب النقاط من التعليقات
    try:
        from apps.ideas.models import IdeaComment
        comments_query = IdeaComment.objects.filter(author=user)
        if date_filter:
            comments_query = comments_query.filter(created_at__gte=date_filter)
        score += comments_query.count() * 10  # 10 نقاط لكل تعليق
    except:
        pass

    # حساب النقاط من المشاريع
    try:
        from apps.projects.models import Project
        # المشاريع المُدارة
        managed_projects = Project.objects.filter(manager=user)
        if date_filter:
            managed_projects = managed_projects.filter(created_at__gte=date_filter)
        score += managed_projects.count() * 100  # 100 نقطة لكل مشروع مُدار

        # المشاركة في المشاريع
        if hasattr(user, 'project_teams'):
            team_projects = user.project_teams.all()
            if date_filter:
                team_projects = team_projects.filter(created_at__gte=date_filter)
            score += team_projects.count() * 30  # 30 نقطة للمشاركة في مشروع
    except:
        pass

    # حساب النقاط من المنشورات الاجتماعية
    try:
        from apps.social.models import Post, GroupPost
        try:
            posts_query = Post.objects.filter(author=user)
            if date_filter:
                posts_query = posts_query.filter(created_at__gte=date_filter)
            score += posts_query.count() * 20  # 20 نقطة لكل منشور
        except:
            # إذا لم يكن Post موجود، جرب GroupPost
            posts_query = GroupPost.objects.filter(author=user)
            if date_filter:
                posts_query = posts_query.filter(created_at__gte=date_filter)
            score += posts_query.count() * 20
    except:
        pass

    # حساب النقاط من الفعاليات
    try:
        from apps.events.models import Event
        if hasattr(user, 'joined_events'):
            events_query = user.joined_events.all()
            if date_filter:
                events_query = events_query.filter(start_date__gte=date_filter)
            score += events_query.count() * 30  # 30 نقطة لكل فعالية
    except:
        pass

    # حساب النقاط من التصويتات المفيدة
    try:
        from apps.ideas.models import Idea
        upvoted_ideas = user.upvoted_ideas.all()
        if date_filter:
            upvoted_ideas = upvoted_ideas.filter(created_at__gte=date_filter)
        score += upvoted_ideas.count() * 5  # 5 نقاط لكل تصويت
    except:
        pass

    return score


def get_leaderboard_data(period='all_time'):
    """جلب بيانات المتصدرين"""
    users = User.objects.filter(is_active=True, is_superuser=False)

    leaderboard = []
    for user in users:
        # حساب النقاط
        total_score = calculate_user_score(user, period)

        # جمع الإحصائيات
        stats = {
            'user': user,
            'total_score': total_score,
            'ideas_count': 0,
            'comments_count': 0,
            'projects_count': 0,
            'posts_count': 0,
            'events_count': 0,
        }

        # عد الأفكار
        try:
            from apps.ideas.models import Idea
            stats['ideas_count'] = user.submitted_ideas.count()
        except:
            pass

        # عد التعليقات
        try:
            from apps.ideas.models import IdeaComment
            stats['comments_count'] = IdeaComment.objects.filter(author=user).count()
        except:
            pass

        # عد المشاريع
        try:
            from apps.projects.models import Project
            managed = Project.objects.filter(manager=user).count() if hasattr(Project, 'manager') else 0
            participated = user.project_teams.count() if hasattr(user, 'project_teams') else 0
            stats['projects_count'] = managed + participated
        except:
            pass

        # عد المنشورات
        try:
            from apps.social.models import Post, GroupPost
            try:
                stats['posts_count'] = Post.objects.filter(author=user).count()
            except:
                stats['posts_count'] = GroupPost.objects.filter(author=user).count()
        except:
            pass

        # عد الفعاليات
        try:
            if hasattr(user, 'joined_events'):
                stats['events_count'] = user.joined_events.count()
        except:
            pass

        # إضافة البيانات الإضافية
        stats['department'] = getattr(user, 'department', 'غير محدد')
        stats['level'] = max(1, min(10, total_score // 300))  # المستوى بناءً على النقاط
        stats['badges_count'] = user.badges.count() if hasattr(user, 'badges') else 0

        if total_score > 0:  # فقط المستخدمين الذين لديهم نقاط
            leaderboard.append(stats)

    # ترتيب حسب النقاط
    leaderboard.sort(key=lambda x: x['total_score'], reverse=True)

    # إضافة الترتيب
    for rank, user_stats in enumerate(leaderboard, 1):
        user_stats['rank'] = rank

    return leaderboard


def leaderboard(request):
    """لوحة المتصدرين الرئيسية"""
    return monthly_leaderboard(request)


def daily_leaderboard(request):
    """المتصدرون اليوميون"""
    leaderboard_data = get_leaderboard_data('daily')

    # بيانات المستخدم الحالي
    user_stats = None
    user_rank = None
    if request.user.is_authenticated:
        user_score = calculate_user_score(request.user, 'daily')
        user_rank = next((i for i, u in enumerate(leaderboard_data, 1)
                          if u['user'] == request.user), None)
        user_stats = {
            'score': user_score,
            'rank': user_rank if user_rank else '--'
        }

    context = {
        'period': 'daily',
        'period_display': 'اليومي',
        'leaderboard': leaderboard_data[:20],  # أول 20 متصدر
        'user_stats': user_stats,
        'user_rank': user_rank,
        'total_participants': len(leaderboard_data),
    }

    return render(request, 'gamification/leaderboard.html', context)


def weekly_leaderboard(request):
    """المتصدرون الأسبوعيون"""
    leaderboard_data = get_leaderboard_data('weekly')

    user_stats = None
    user_rank = None
    if request.user.is_authenticated:
        user_score = calculate_user_score(request.user, 'weekly')
        user_rank = next((i for i, u in enumerate(leaderboard_data, 1)
                          if u['user'] == request.user), None)
        user_stats = {
            'score': user_score,
            'rank': user_rank if user_rank else '--'
        }

    context = {
        'period': 'weekly',
        'period_display': 'الأسبوعي',
        'leaderboard': leaderboard_data[:20],
        'user_stats': user_stats,
        'user_rank': user_rank,
        'total_participants': len(leaderboard_data),
    }

    return render(request, 'gamification/leaderboard.html', context)


def monthly_leaderboard(request):
    """المتصدرون الشهريون"""
    leaderboard_data = get_leaderboard_data('monthly')

    user_stats = None
    user_rank = None
    if request.user.is_authenticated:
        user_score = calculate_user_score(request.user, 'monthly')
        user_rank = next((i for i, u in enumerate(leaderboard_data, 1)
                          if u['user'] == request.user), None)
        user_stats = {
            'score': user_score,
            'rank': user_rank if user_rank else '--'
        }

    context = {
        'period': 'monthly',
        'period_display': 'الشهري',
        'leaderboard': leaderboard_data[:20],
        'user_stats': user_stats,
        'user_rank': user_rank,
        'total_participants': len(leaderboard_data),
    }

    return render(request, 'gamification/leaderboard.html', context)


def all_time_leaderboard(request):
    """المتصدرون على الإطلاق"""
    leaderboard_data = get_leaderboard_data('all_time')

    user_stats = None
    user_rank = None
    if request.user.is_authenticated:
        user_score = calculate_user_score(request.user, 'all_time')
        user_rank = next((i for i, u in enumerate(leaderboard_data, 1)
                          if u['user'] == request.user), None)
        user_stats = {
            'score': user_score,
            'rank': user_rank if user_rank else '--'
        }

    context = {
        'period': 'all_time',
        'period_display': 'الكل',
        'leaderboard': leaderboard_data[:20],
        'user_stats': user_stats,
        'user_rank': user_rank,
        'total_participants': len(leaderboard_data),
    }

    return render(request, 'gamification/leaderboard.html', context)


def badges_list(request):
    """قائمة الشارات"""
    from .models import Badge
    badges = Badge.objects.all().order_by('points_required')

    user_badges = []
    if request.user.is_authenticated:
        user_badges = request.user.badges.values_list('badge_id', flat=True)

    context = {
        'badges': badges,
        'user_badges': user_badges,
    }
    return render(request, 'gamification/badges.html', context)


@login_required
def my_badges(request):
    """شاراتي"""
    from .models import UserBadge
    user_badges = UserBadge.objects.filter(user=request.user).select_related('badge')

    context = {
        'my_badges': True,
        'user_badges': user_badges,
    }
    return render(request, 'gamification/badges.html', context)


def achievements_list(request):
    """قائمة الإنجازات"""
    from .models import Achievement

    if request.user.is_authenticated:
        achievements = Achievement.objects.filter(user=request.user).order_by('-created_at')[:50]
    else:
        achievements = Achievement.objects.none()

    context = {
        'achievements': achievements,
    }
    return render(request, 'gamification/achievements.html', context)


@login_required
def my_achievements(request):
    """إنجازاتي"""
    from .models import Achievement

    achievements = Achievement.objects.filter(user=request.user).order_by('-created_at')

    # إحصائيات
    total_points = calculate_user_score(request.user)
    ideas_count = request.user.submitted_ideas.count() if hasattr(request.user, 'submitted_ideas') else 0
    projects_count = 0

    try:
        from apps.projects.models import Project
        if hasattr(Project, 'manager'):
            projects_count = Project.objects.filter(manager=request.user).count()
        if hasattr(request.user, 'project_teams'):
            projects_count += request.user.project_teams.count()
    except:
        pass

    # حساب الأيام المتتالية (تقديري)
    streak_days = min(7, achievements.count())

    context = {
        'my_achievements': True,
        'achievements': achievements,
        'total_points': total_points,
        'total_achievements': achievements.count(),
        'ideas_count': ideas_count,
        'projects_count': projects_count,
        'streak_days': streak_days,
    }
    return render(request, 'gamification/achievements.html', context)


@login_required
def points_history(request):
    """تاريخ النقاط"""
    from .models import Achievement

    # جلب سجل النقاط
    achievements = Achievement.objects.filter(user=request.user).order_by('-created_at')[:30]

    # حساب الإحصائيات
    total_points = calculate_user_score(request.user)
    points_this_month = calculate_user_score(request.user, 'monthly')
    points_spent = 50  # قيمة تقديرية

    context = {
        'achievements': achievements,
        'total_points': total_points,
        'points_this_month': points_this_month,
        'points_spent': points_spent,
        'balance': total_points - points_spent,
    }
    return render(request, 'gamification/points_history.html', context)


def levels_info(request):
    """معلومات المستويات"""

    user_level = 1
    user_points = 0
    level_progress = 0
    points_to_next_level = 100

    if request.user.is_authenticated:
        user_points = calculate_user_score(request.user)
        user_level = max(1, min(10, user_points // 300))
        current_level_min = (user_level - 1) * 300
        next_level_points = user_level * 300
        points_in_current_level = user_points - current_level_min
        points_to_next_level = next_level_points - user_points
        level_progress = int((points_in_current_level / 300) * 100)

    context = {
        'user_level': user_level,
        'user_points': user_points,
        'level_progress': level_progress,
        'points_to_next_level': points_to_next_level,
        'next_level_points': user_level * 300,
    }
    return render(request, 'gamification/levels.html', context)