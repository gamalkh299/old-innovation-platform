from django.db import models
from django.conf import settings
from django.utils import timezone
from imagekit.models import ProcessedImageField
from imagekit.processors import ResizeToFill


class Event(models.Model):
    EVENT_TYPES = (
        ('workshop', 'ورشة عمل'),
        ('seminar', 'ندوة'),
        ('hackathon', 'هاكاثون'),
        ('competition', 'مسابقة'),
        ('training', 'تدريب'),
        ('meeting', 'اجتماع'),
    )

    title = models.CharField(max_length=200, verbose_name='العنوان')
    description = models.TextField(verbose_name='الوصف')
    event_type = models.CharField(
        max_length=20,
        choices=EVENT_TYPES,
        verbose_name='نوع الفعالية'
    )

    banner = ProcessedImageField(
        upload_to='events/',
        processors=[ResizeToFill(1200, 600)],
        format='JPEG',
        options={'quality': 90},
        blank=True,
        null=True,
        verbose_name='الصورة'
    )

    start_date = models.DateTimeField(verbose_name='تاريخ البداية')
    end_date = models.DateTimeField(verbose_name='تاريخ النهاية')
    location = models.CharField(max_length=200, verbose_name='المكان')

    speaker = models.CharField(max_length=100, blank=True, verbose_name='المحاضر')
    max_participants = models.IntegerField(default=50, verbose_name='الحد الأقصى للمشاركين')

    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='organized_events',
        verbose_name='المنظم'
    )

    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='joined_events',
        blank=True,
        verbose_name='المشاركون'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        ordering = ['start_date']
        verbose_name = 'فعالية'
        verbose_name_plural = 'الفعاليات'

    def __str__(self):
        return self.title

    @property
    def is_upcoming(self):
        """Check if event is upcoming"""
        return self.start_date > timezone.now()

    @property
    def is_ongoing(self):
        """Check if event is currently ongoing"""
        now = timezone.now()
        return self.start_date <= now <= self.end_date

    @property
    def is_past(self):
        """Check if event has ended"""
        return self.end_date < timezone.now()

    @property
    def participant_count(self):
        """Get the number of participants"""
        return self.participants.count()

    @property
    def available_seats(self):
        """Get number of available seats"""
        if self.max_participants:
            available = self.max_participants - self.participant_count
            return max(0, available)
        return None  # Unlimited

    @property
    def is_full(self):
        """Check if event is full"""
        if self.max_participants:
            return self.participant_count >= self.max_participants
        return False

    @property
    def completion_percentage(self):
        """Get percentage of seats filled"""
        if self.max_participants and self.max_participants > 0:
            return min(100, int((self.participant_count / self.max_participants) * 100))
        return 0

    @property
    def days_until(self):
        """Get days until event starts"""
        if self.is_upcoming:
            delta = self.start_date - timezone.now()
            return delta.days
        return None

    @property
    def duration_hours(self):
        """Get event duration in hours"""
        delta = self.end_date - self.start_date
        return delta.total_seconds() / 3600

    def can_register(self):
        """Check if registration is possible"""
        return self.is_upcoming and not self.is_full

    def is_participant(self, user):
        """Check if user is registered"""
        if user.is_authenticated:
            return self.participants.filter(id=user.id).exists()
        return False

    def can_edit(self, user):
        """Check if user can edit this event"""
        if user.is_authenticated:
            return user == self.organizer or user.is_staff
        return False


class Competition(models.Model):
    event = models.OneToOneField(
        Event,
        on_delete=models.CASCADE,
        related_name='competition',
        verbose_name='الفعالية'
    )

    registration_deadline = models.DateTimeField(verbose_name='موعد انتهاء التسجيل')
    prize_pool = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='قيمة الجوائز'
    )

    challenges = models.TextField(verbose_name='التحديات')
    rules = models.TextField(verbose_name='القوانين')

    class Meta:
        verbose_name = 'مسابقة'
        verbose_name_plural = 'المسابقات'

    def __str__(self):
        return f"مسابقة: {self.event.title}"

    @property
    def is_registration_open(self):
        """Check if registration is still open"""
        return self.registration_deadline > timezone.now()

    @property
    def teams_count(self):
        """Get number of teams"""
        return self.teams.count()

    @property
    def total_participants(self):
        """Get total participants across all teams"""
        total = 0
        for team in self.teams.all():
            total += team.members.count()
        return total


class Team(models.Model):
    competition = models.ForeignKey(
        Competition,
        on_delete=models.CASCADE,
        related_name='teams',
        verbose_name='المسابقة'
    )
    name = models.CharField(max_length=100, verbose_name='اسم الفريق')

    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='competition_teams',
        verbose_name='الأعضاء'
    )

    mentor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mentored_teams',
        verbose_name='الموجه'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التشكيل')

    class Meta:
        verbose_name = 'فريق'
        verbose_name_plural = 'الفرق'
        unique_together = ['competition', 'name']

    def __str__(self):
        return self.name

    @property
    def members_count(self):
        """Get number of team members"""
        return self.members.count()

    @property
    def is_full(self):
        """Check if team is full (max 5 members)"""
        return self.members_count >= 5

    def can_join(self, user):
        """Check if user can join this team"""
        if not user.is_authenticated:
            return False

        # Check if already in another team in same competition
        existing_team = Team.objects.filter(
            competition=self.competition,
            members=user
        ).exists()

        return not existing_team and not self.is_full

    def is_member(self, user):
        """Check if user is a team member"""
        if user.is_authenticated:
            return self.members.filter(id=user.id).exists()
        return False

    def can_edit(self, user):
        """Check if user can edit this team"""
        if user.is_authenticated:
            return self.is_member(user) or user == self.mentor or user.is_staff
        return False