from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from .models import Leaderboard, Achievement, Badge, UserBadge

User = get_user_model()


@shared_task
def update_daily_leaderboard():
    """Update daily leaderboard"""
    today = timezone.now().date()

    # Get top users for today
    top_users = User.objects.filter(
        achievements__created_at__date=today
    ).annotate(
        daily_points=Sum('achievements__points')
    ).order_by('-daily_points')[:100]

    rankings = {
        str(i + 1): {
            'user_id': user.id,
            'username': user.username,
            'points': user.daily_points
        }
        for i, user in enumerate(top_users)
    }

    Leaderboard.objects.create(
        period='daily',
        start_date=today,
        end_date=today,
        rankings=rankings
    )

    return f"Daily leaderboard updated with {len(rankings)} users"


@shared_task
def update_weekly_leaderboard():
    """Update weekly leaderboard"""
    today = timezone.now().date()
    week_start = today - timedelta(days=today.weekday())

    top_users = User.objects.filter(
        achievements__created_at__date__gte=week_start,
        achievements__created_at__date__lte=today
    ).annotate(
        weekly_points=Sum('achievements__points')
    ).order_by('-weekly_points')[:100]

    rankings = {
        str(i + 1): {
            'user_id': user.id,
            'username': user.username,
            'points': user.weekly_points
        }
        for i, user in enumerate(top_users)
    }

    Leaderboard.objects.create(
        period='weekly',
        start_date=week_start,
        end_date=today,
        rankings=rankings
    )

    return f"Weekly leaderboard updated with {len(rankings)} users"


@shared_task
def check_and_award_badges(user_id):
    """Check if user qualifies for new badges"""
    user = User.objects.get(id=user_id)

    # Get all badges user doesn't have
    user_badges = user.badges.values_list('badge_id', flat=True)
    available_badges = Badge.objects.exclude(id__in=user_badges)

    awarded_badges = []

    for badge in available_badges:
        if user.points >= badge.points_required:
            UserBadge.objects.create(user=user, badge=badge)
            awarded_badges.append(badge.name)

            # Create achievement for earning badge
            Achievement.objects.create(
                user=user,
                action_type='badge_earned',
                points=50,
                description=f'حصل على شارة {badge.name}'
            )

    return f"Awarded {len(awarded_badges)} badges to user {user.username}"