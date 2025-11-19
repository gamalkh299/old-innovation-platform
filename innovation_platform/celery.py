import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'innovation_platform.settings')

app = Celery('innovation_platform')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Scheduled tasks
app.conf.beat_schedule = {
    'update-leaderboard-daily': {
        'task': 'apps.gamification.tasks.update_daily_leaderboard',
        'schedule': crontab(hour=0, minute=0),
    },
    'update-leaderboard-weekly': {
        'task': 'apps.gamification.tasks.update_weekly_leaderboard',
        'schedule': crontab(day_of_week=1, hour=0, minute=0),
    },
    'update-leaderboard-monthly': {
        'task': 'apps.gamification.tasks.update_monthly_leaderboard',
        'schedule': crontab(day_of_month=1, hour=0, minute=0),
    },
    'expire-stories': {
        'task': 'apps.social.tasks.expire_old_stories',
        'schedule': crontab(minute='*/30'),
    },
    'send-event-reminders': {
        'task': 'apps.events.tasks.send_event_reminders',
        'schedule': crontab(hour=9, minute=0),
    },
    'generate-innovation-report': {
        'task': 'apps.ai_assistant.tasks.generate_weekly_innovation_report',
        'schedule': crontab(day_of_week=0, hour=8, minute=0),
    },
}