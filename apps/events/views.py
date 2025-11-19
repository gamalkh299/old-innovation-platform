# apps/events/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse, Http404
from django.views.decorators.http import require_http_methods, require_POST
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.utils import timezone
from django.db.models import Q, Count, Avg, Sum, F, When, Case, IntegerField, BooleanField
from django.db import transaction
from datetime import datetime, timedelta
from django.urls import reverse
from django.core.exceptions import PermissionDenied
import json
import qrcode
from io import BytesIO
import base64
import random
import csv

from .models import Event, Competition, Team

# Try to import forms - may not exist yet
try:
    from .forms import (
        EventForm, CompetitionForm, TeamForm,
        EventRegistrationForm, EventFeedbackForm, EventSearchForm
    )
except ImportError:
    EventForm = None
    CompetitionForm = None
    TeamForm = None
    EventRegistrationForm = None
    EventFeedbackForm = None
    EventSearchForm = None


# ==================== الفعاليات الأساسية ====================

def events_list(request):
    """قائمة جميع الفعاليات مع البيانات الحقيقية"""
    now = timezone.now()

    # Get filter parameters
    event_type = request.GET.get('type', '')
    search_query = request.GET.get('q', '')
    tab = request.GET.get('tab', 'upcoming')

    # Base queryset
    events_qs = Event.objects.select_related('organizer').prefetch_related('participants')

    # Apply filters
    if event_type:
        events_qs = events_qs.filter(event_type=event_type)

    if search_query:
        events_qs = events_qs.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(location__icontains=search_query) |
            Q(speaker__icontains=search_query)
        )

    # Separate events by status
    upcoming_events = events_qs.filter(start_date__gt=now).order_by('start_date')
    ongoing_events = events_qs.filter(
        start_date__lte=now,
        end_date__gte=now
    ).order_by('start_date')
    past_events = events_qs.filter(end_date__lt=now).order_by('-end_date')

    # Pagination
    upcoming_paginator = Paginator(upcoming_events, 9)
    ongoing_paginator = Paginator(ongoing_events, 9)
    past_paginator = Paginator(past_events, 9)

    upcoming_page = request.GET.get('page', 1)
    ongoing_page = request.GET.get('ongoing_page', 1)
    past_page = request.GET.get('past_page', 1)

    try:
        upcoming_events_page = upcoming_paginator.page(upcoming_page)
    except (EmptyPage, PageNotAnInteger):
        upcoming_events_page = upcoming_paginator.page(1)

    try:
        ongoing_events_page = ongoing_paginator.page(ongoing_page)
    except (EmptyPage, PageNotAnInteger):
        ongoing_events_page = ongoing_paginator.page(1)

    try:
        past_events_page = past_paginator.page(past_page)
    except (EmptyPage, PageNotAnInteger):
        past_events_page = past_paginator.page(1)

    # Calculate statistics
    total_participants = 0
    for event in Event.objects.all():
        total_participants += event.participant_count

    active_competitions = Competition.objects.filter(
        registration_deadline__gt=now
    ).count()

    # Get user's events count if authenticated
    my_events_count = 0
    if request.user.is_authenticated:
        my_events_count = request.user.joined_events.count()

    # التحقق من صلاحيات المستخدم لإظهار زر إنشاء الفعالية
    can_create_event = False
    if request.user.is_authenticated:
        can_create_event = request.user.is_executive() or request.user.is_committee_member()

    context = {
        'page_title': 'الفعاليات والمسابقات',
        'upcoming_events': upcoming_events_page,
        'ongoing_events': ongoing_events_page,
        'past_events': past_events_page,
        'total_participants': total_participants,
        'active_competitions': active_competitions,
        'my_events_count': my_events_count,
        'tab': tab,
        'event_type': event_type,
        'search_query': search_query,
        'can_create_event': can_create_event,  # إضافة متغير الصلاحية
    }

    return render(request, 'events/event_list.html', context)


@login_required
def create_event(request):
    """إنشاء فعالية جديدة - متاح فقط للمدير التنفيذي وعضو لجنة الابتكار"""

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or request.user.is_committee_member()):
        messages.error(request,
                       'عذراً، ليس لديك صلاحية إنشاء فعالية جديدة. هذه الصلاحية متاحة فقط للمدير التنفيذي للابتكار وأعضاء لجنة الابتكار.')
        return redirect('events:list')

    if request.method == 'POST':
        try:
            # استخراج البيانات من النموذج
            title = request.POST.get('title')
            event_type = request.POST.get('event_type') or request.POST.get('hidden_event_type')
            description = request.POST.get('description')

            # معالجة التواريخ
            start_date_str = request.POST.get('start_date')
            end_date_str = request.POST.get('end_date')

            if start_date_str and end_date_str:
                try:
                    start_date = datetime.fromisoformat(start_date_str.replace('T', ' '))
                    end_date = datetime.fromisoformat(end_date_str.replace('T', ' '))
                except:
                    start_date = datetime.strptime(start_date_str, '%Y-%m-%d %H:%M')
                    end_date = datetime.strptime(end_date_str, '%Y-%m-%d %H:%M')

                if timezone.is_naive(start_date):
                    start_date = timezone.make_aware(start_date)
                if timezone.is_naive(end_date):
                    end_date = timezone.make_aware(end_date)
            else:
                messages.error(request, 'يجب تحديد تاريخ البداية والنهاية')
                return redirect('events:create')

            # باقي البيانات
            location = request.POST.get('location')
            speaker = request.POST.get('speaker', '')
            max_participants = request.POST.get('max_participants')

            # إنشاء الفعالية
            event = Event(
                title=title,
                event_type=event_type,
                description=description,
                start_date=start_date,
                end_date=end_date,
                location=location,
                speaker=speaker,
                max_participants=int(max_participants) if max_participants else 50,
                organizer=request.user
            )

            # معالجة الصورة
            if 'banner' in request.FILES:
                event.banner = request.FILES['banner']

            event.save()

            messages.success(request, 'تم إنشاء الفعالية بنجاح!')
            return redirect('events:detail', event_id=event.id)

        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
            return redirect('events:create')

    context = {
        'page_title': 'إنشاء فعالية جديدة',
        'user_role': request.user.get_role_display(),  # إضافة دور المستخدم للعرض
    }
    return render(request, 'events/event_create.html', context)


def event_detail(request, event_id):
    """عرض تفاصيل الفعالية"""
    event = get_object_or_404(Event, pk=event_id)

    is_registered = False
    if request.user.is_authenticated:
        is_registered = event.is_participant(request.user)

    related_events = Event.objects.filter(
        event_type=event.event_type
    ).exclude(id=event.id).order_by('?')[:3]

    # التحقق من صلاحيات المستخدم
    can_edit_event = False
    can_delete_event = False
    if request.user.is_authenticated:
        # يمكن للمدير التنفيذي وعضو اللجنة ومنظم الفعالية التعديل
        can_edit_event = (
                request.user.is_executive() or
                request.user.is_committee_member() or
                request.user == event.organizer
        )
        # يمكن للمدير التنفيذي ومنظم الفعالية الحذف فقط
        can_delete_event = (
                request.user.is_executive() or
                request.user == event.organizer
        )

    context = {
        'event': event,
        'is_registered': is_registered,
        'related_events': related_events,
        'page_title': event.title,
        'can_edit_event': can_edit_event,
        'can_delete_event': can_delete_event,
    }

    return render(request, 'events/event_detail.html', context)


@login_required
def edit_event(request, event_id):
    """تعديل الفعالية"""
    event = get_object_or_404(Event, pk=event_id)

    # التحقق من الصلاحيات - المدير التنفيذي وعضو اللجنة ومنظم الفعالية
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == event.organizer):
        messages.error(request, 'ليس لديك صلاحية لتعديل هذه الفعالية')
        return redirect('events:detail', event_id=event_id)

    if request.method == 'POST':
        event.title = request.POST.get('title', event.title)
        event.description = request.POST.get('description', event.description)
        event.location = request.POST.get('location', event.location)
        event.save()

        messages.success(request, 'تم تحديث الفعالية بنجاح!')
        return redirect('events:detail', event_id=event.id)

    context = {'event': event, 'page_title': f'تعديل: {event.title}'}
    return render(request, 'events/event_edit.html', context)


@login_required
@require_POST
def delete_event(request, event_id):
    """حذف الفعالية"""
    event = get_object_or_404(Event, pk=event_id)

    # التحقق من الصلاحيات - المدير التنفيذي ومنظم الفعالية فقط
    if not (request.user.is_executive() or request.user == event.organizer):
        messages.error(request, 'ليس لديك صلاحية لحذف هذه الفعالية')
        return redirect('events:detail', event_id=event_id)

    event.delete()
    messages.success(request, 'تم حذف الفعالية بنجاح!')
    return redirect('events:list')


@login_required
@require_POST
def join_event(request, event_id):
    """الانضمام للفعالية"""
    event = get_object_or_404(Event, pk=event_id)

    if event.is_full:
        return JsonResponse({'status': 'error', 'message': 'الفعالية ممتلئة'})

    if event.participants.filter(id=request.user.id).exists():
        return JsonResponse({'status': 'error', 'message': 'أنت مسجل بالفعل'})

    event.participants.add(request.user)
    return JsonResponse({'status': 'joined', 'message': 'تم التسجيل بنجاح!'})


@login_required
@require_POST
def leave_event(request, event_id):
    """مغادرة الفعالية"""
    event = get_object_or_404(Event, pk=event_id)
    event.participants.remove(request.user)
    return JsonResponse({'status': 'left', 'message': 'تم إلغاء التسجيل'})


def event_participants(request, event_id):
    """عرض المشاركين في الفعالية"""
    event = get_object_or_404(Event, pk=event_id)
    participants = event.participants.all()

    # التحقق من صلاحيات المستخدم لإدارة المشاركين
    is_organizer = False
    if request.user.is_authenticated:
        is_organizer = (
                request.user == event.organizer or
                request.user.is_executive() or
                request.user.is_committee_member()
        )

    remaining_slots = None
    if getattr(event, "max_participants", None):
        remaining_slots = max(event.max_participants - participants.count(), 0)

    user_in_event = participants.filter(id=request.user.id).exists() if request.user.is_authenticated else False

    context = {
        'event': event,
        'participants': participants,
        'page_title': f'المشاركون في {event.title}',
        'is_organizer': is_organizer,
        'remaining_slots': remaining_slots,
        'user_in_event': user_in_event,
    }
    return render(request, 'events/participants.html', context)


@require_POST
@login_required
def remove_participant(request, event_id, user_id):
    """إزالة مشارك من الفعالية"""
    event = get_object_or_404(Event, pk=event_id)

    # التحقق من الصلاحيات
    if not (request.user == event.organizer or
            request.user.is_executive() or
            request.user.is_committee_member()):
        messages.error(request, 'ليس لديك صلاحية لإزالة المشاركين')
        return redirect('events:participants', event_id=event.id)

    from django.contrib.auth import get_user_model
    User = get_user_model()
    user = get_object_or_404(User, pk=user_id)
    event.participants.remove(user)
    messages.success(request, f'تم إزالة {user.get_username()} من المشاركين.')
    return redirect('events:participants', event_id=event.id)


@login_required
def participants_csv(request, event_id):
    """تصدير قائمة المشاركين كـ CSV"""
    event = get_object_or_404(Event, pk=event_id)

    # صلاحية المنظّم فقط والمدير التنفيذي وعضو اللجنة
    if not (request.user == event.organizer or
            request.user.is_executive() or
            request.user.is_committee_member()):
        messages.error(request, 'ليس لديك صلاحية لتصدير قائمة المشاركين')
        return redirect('events:participants', event_id=event.id)

    participants = event.participants.all()

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="event_{event.id}_participants.csv"'
    writer = csv.writer(response)
    writer.writerow(['#', 'Full Name', 'Username', 'Email'])
    for idx, u in enumerate(participants, start=1):
        writer.writerow([idx, u.get_full_name() or u.username, u.username, u.email])

    return response


def events_calendar(request):
    """عرض تقويم الفعاليات"""
    events = Event.objects.all()
    context = {'events': events, 'page_title': 'تقويم الفعاليات'}
    return render(request, 'events/event_calendar.html', context)


def upcoming_events(request):
    """الفعاليات القادمة"""
    events = Event.objects.filter(start_date__gt=timezone.now())
    context = {'events': events, 'page_title': 'الفعاليات القادمة'}
    return render(request, 'events/upcoming.html', context)


def past_events(request):
    """الفعاليات السابقة"""
    events = Event.objects.filter(end_date__lt=timezone.now())
    context = {'events': events, 'page_title': 'الفعاليات السابقة'}
    return render(request, 'events/past.html', context)


@login_required
def my_events(request):
    """فعالياتي"""
    organized = Event.objects.filter(organizer=request.user)
    participating = request.user.joined_events.all()

    context = {
        'organized_events': organized,
        'participating_events': participating,
        'page_title': 'فعالياتي'
    }
    return render(request, 'events/my_events.html', context)


# ==================== المسابقات ====================

def competitions_list(request):
    """قائمة المسابقات"""
    competitions = Competition.objects.all()

    # التحقق من صلاحيات إنشاء المسابقة
    can_create_competition = False
    if request.user.is_authenticated:
        can_create_competition = request.user.is_executive() or request.user.is_committee_member()

    context = {
        'competitions': competitions,
        'page_title': 'المسابقات',
        'can_create_competition': can_create_competition,
    }
    return render(request, 'events/competitions.html', context)


def competition_detail(request, competition_id):
    """تفاصيل المسابقة"""
    competition = get_object_or_404(Competition, pk=competition_id)
    context = {'competition': competition, 'page_title': competition.event.title}
    return render(request, 'events/competition_detail.html', context)


@login_required
@require_POST
def register_competition(request, competition_id):
    """التسجيل في المسابقة"""
    competition = get_object_or_404(Competition, pk=competition_id)
    competition.event.participants.add(request.user)
    return JsonResponse({'status': 'registered', 'message': 'تم التسجيل!'})


def competition_teams(request, competition_id):
    """فرق المسابقة"""
    competition = get_object_or_404(Competition, pk=competition_id)
    teams = competition.teams.all()
    context = {'competition': competition, 'teams': teams}
    return render(request, 'events/competition_teams.html', context)


@login_required
def create_team(request, competition_id):
    """إنشاء فريق"""
    competition = get_object_or_404(Competition, pk=competition_id)

    if request.method == 'POST':
        name = request.POST.get('name')
        team = Team(name=name, competition=competition)
        team.save()
        team.members.add(request.user)
        return redirect('events:team_members', team_id=team.id)

    context = {'competition': competition}
    return render(request, 'events/create_team.html', context)


@login_required
@require_POST
def join_team(request, team_id):
    """الانضمام لفريق"""
    team = get_object_or_404(Team, pk=team_id)
    team.members.add(request.user)
    return JsonResponse({'status': 'joined', 'message': 'تم الانضمام!'})


@login_required
@require_POST
def leave_team(request, team_id):
    """مغادرة الفريق"""
    team = get_object_or_404(Team, pk=team_id)
    team.members.remove(request.user)
    return JsonResponse({'status': 'left', 'message': 'تم المغادرة'})


@login_required
def edit_team(request, team_id):
    """تعديل الفريق"""
    team = get_object_or_404(Team, pk=team_id)

    if request.method == 'POST':
        team.name = request.POST.get('name', team.name)
        team.save()
        return redirect('events:team_members', team_id=team.id)

    context = {'team': team}
    return render(request, 'events/edit_team.html', context)


@login_required
@require_POST
def delete_team(request, team_id):
    """حذف الفريق"""
    team = get_object_or_404(Team, pk=team_id)
    team.delete()
    return JsonResponse({'status': 'deleted', 'message': 'تم الحذف'})


def team_members(request, team_id):
    """أعضاء الفريق"""
    team = get_object_or_404(Team, pk=team_id)
    context = {'team': team, 'members': team.members.all()}
    return render(request, 'events/team_members.html', context)


@login_required
@require_POST
def add_team_member(request, team_id):
    """إضافة عضو للفريق"""
    team = get_object_or_404(Team, pk=team_id)
    user_id = request.POST.get('user_id')

    from django.contrib.auth import get_user_model
    User = get_user_model()
    user = get_object_or_404(User, pk=user_id)
    team.members.add(user)

    return JsonResponse({'status': 'added', 'message': 'تم الإضافة'})


@login_required
@require_POST
def remove_team_member(request, team_id, user_id):
    """إزالة عضو من الفريق"""
    team = get_object_or_404(Team, pk=team_id)

    from django.contrib.auth import get_user_model
    User = get_user_model()
    user = get_object_or_404(User, pk=user_id)
    team.members.remove(user)

    return JsonResponse({'status': 'removed', 'message': 'تم الإزالة'})


@login_required
def create_competition(request):
    """إنشاء مسابقة - متاح فقط للمدير التنفيذي وعضو لجنة الابتكار"""

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or request.user.is_committee_member()):
        messages.error(request,
                       'عذراً، ليس لديك صلاحية إنشاء مسابقة جديدة. هذه الصلاحية متاحة فقط للمدير التنفيذي للابتكار وأعضاء لجنة الابتكار.')
        return redirect('events:competitions')

    if request.method == 'POST':
        # Create competition logic
        return redirect('events:competitions')
    return render(request, 'events/create_competition.html')


@login_required
def edit_competition(request, competition_id):
    """تعديل المسابقة"""
    competition = get_object_or_404(Competition, pk=competition_id)

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or
            request.user.is_committee_member() or
            request.user == competition.event.organizer):
        messages.error(request, 'ليس لديك صلاحية لتعديل هذه المسابقة')
        return redirect('events:competition_detail', competition_id=competition_id)

    if request.method == 'POST':
        # Update competition
        return redirect('events:competition_detail', competition_id=competition.id)

    context = {'competition': competition}
    return render(request, 'events/edit_competition.html', context)


@login_required
@require_POST
def delete_competition(request, competition_id):
    """حذف المسابقة"""
    competition = get_object_or_404(Competition, pk=competition_id)

    # التحقق من الصلاحيات
    if not (request.user.is_executive() or request.user == competition.event.organizer):
        messages.error(request, 'ليس لديك صلاحية لحذف هذه المسابقة')
        return redirect('events:competition_detail', competition_id=competition_id)

    competition.delete()
    return redirect('events:competitions')


def competition_judges(request, competition_id):
    """لجنة تحكيم المسابقة"""
    competition = get_object_or_404(Competition, pk=competition_id)
    context = {'competition': competition}
    return render(request, 'events/competition_judges.html', context)


@login_required
@require_POST
def add_judge(request, competition_id):
    """إضافة حكم"""
    # التحقق من الصلاحيات
    if not (request.user.is_executive() or request.user.is_committee_member()):
        return JsonResponse({'status': 'error', 'message': 'ليس لديك صلاحية'})

    return JsonResponse({'status': 'added', 'message': 'تم الإضافة'})


@login_required
@require_POST
def remove_judge(request, competition_id, judge_id):
    """إزالة حكم"""
    # التحقق من الصلاحيات
    if not (request.user.is_executive() or request.user.is_committee_member()):
        return JsonResponse({'status': 'error', 'message': 'ليس لديك صلاحية'})

    return JsonResponse({'status': 'removed', 'message': 'تم الإزالة'})


@login_required
def submit_project(request, competition_id):
    """تقديم مشروع للمسابقة"""
    competition = get_object_or_404(Competition, pk=competition_id)

    if request.method == 'POST':
        return redirect('events:competition_detail', competition_id=competition.id)

    context = {'competition': competition}
    return render(request, 'events/submit_project.html', context)


def competition_submissions(request, competition_id):
    """المشاريع المقدمة للمسابقة"""
    competition = get_object_or_404(Competition, pk=competition_id)
    context = {'competition': competition}
    return render(request, 'events/competition_submissions.html', context)


def submission_detail(request, submission_id):
    """تفاصيل المشروع المقدم"""
    context = {'submission_id': submission_id}
    return render(request, 'events/submission_detail.html', context)


@login_required
def evaluate_submission(request, submission_id):
    """تقييم المشروع المقدم"""
    # التحقق من الصلاحيات - فقط للجنة التحكيم
    if not (request.user.is_executive() or request.user.is_committee_member()):
        messages.error(request, 'ليس لديك صلاحية لتقييم المشاريع')
        return redirect('events:submission_detail', submission_id=submission_id)

    if request.method == 'POST':
        return JsonResponse({'status': 'evaluated', 'message': 'تم التقييم'})

    context = {'submission_id': submission_id}
    return render(request, 'events/evaluate_submission.html', context)


# ==================== الورش والتدريبات ====================

def workshops_list(request):
    """قائمة الورش"""
    workshops = Event.objects.filter(event_type='workshop')

    # التحقق من صلاحيات إنشاء الورشة
    can_create_workshop = False
    if request.user.is_authenticated:
        can_create_workshop = request.user.is_executive() or request.user.is_committee_member()

    context = {
        'workshops': workshops,
        'page_title': 'ورش العمل',
        'can_create_workshop': can_create_workshop,
    }
    return render(request, 'events/workshops.html', context)


def workshop_detail(request, workshop_id):
    """تفاصيل الورشة"""
    workshop = get_object_or_404(Event, pk=workshop_id)
    context = {'workshop': workshop}
    return render(request, 'events/workshop_detail.html', context)


@login_required
@require_POST
def register_workshop(request, workshop_id):
    """التسجيل في الورشة"""
    workshop = get_object_or_404(Event, pk=workshop_id)
    workshop.participants.add(request.user)
    return JsonResponse({'status': 'registered', 'message': 'تم التسجيل!'})


def workshop_materials(request, workshop_id):
    """مواد الورشة"""
    workshop = get_object_or_404(Event, pk=workshop_id)
    context = {'workshop': workshop}
    return render(request, 'events/workshop_materials.html', context)


@login_required
def workshop_feedback(request, workshop_id):
    """تقييم الورشة"""
    workshop = get_object_or_404(Event, pk=workshop_id)

    if request.method == 'POST':
        return JsonResponse({'status': 'submitted', 'message': 'شكراً!'})

    context = {'workshop': workshop}
    return render(request, 'events/workshop_feedback.html', context)


# ==================== الندوات والمحاضرات ====================

def seminars_list(request):
    """قائمة الندوات"""
    seminars = Event.objects.filter(event_type='seminar')

    # التحقق من صلاحيات إنشاء الندوة
    can_create_seminar = False
    if request.user.is_authenticated:
        can_create_seminar = request.user.is_executive() or request.user.is_committee_member()

    context = {
        'seminars': seminars,
        'page_title': 'الندوات',
        'can_create_seminar': can_create_seminar,
    }
    return render(request, 'events/seminars.html', context)


def seminar_detail(request, seminar_id):
    """تفاصيل الندوة"""
    seminar = get_object_or_404(Event, pk=seminar_id)
    context = {'seminar': seminar}
    return render(request, 'events/seminar_detail.html', context)


@login_required
@require_POST
def register_seminar(request, seminar_id):
    """التسجيل في الندوة"""
    seminar = get_object_or_404(Event, pk=seminar_id)
    seminar.participants.add(request.user)
    return JsonResponse({'status': 'registered', 'message': 'تم التسجيل!'})


def seminar_questions(request, seminar_id):
    """أسئلة الندوة"""
    seminar = get_object_or_404(Event, pk=seminar_id)
    context = {'seminar': seminar}
    return render(request, 'events/seminar_questions.html', context)


@login_required
@require_POST
def ask_question(request, seminar_id):
    """طرح سؤال في الندوة"""
    return JsonResponse({'status': 'submitted', 'message': 'تم الإرسال!'})


# ==================== التذكيرات والإشعارات ====================

@login_required
@require_POST
def set_reminder(request, event_id):
    """تعيين تذكير للفعالية"""
    return JsonResponse({'status': 'set', 'message': 'تم التذكير!'})


@login_required
@require_POST
def cancel_reminder(request, event_id):
    """إلغاء التذكير"""
    return JsonResponse({'status': 'cancelled', 'message': 'تم الإلغاء'})


@login_required
def my_reminders(request):
    """تذكيراتي"""
    return render(request, 'events/my_reminders.html')


# ==================== التقييم والتغذية الراجعة ====================

@login_required
@require_POST
def rate_event(request, event_id):
    """تقييم الفعالية"""
    rating = request.POST.get('rating', 5)
    return JsonResponse({'status': 'rated', 'rating': rating})


@login_required
def event_feedback(request, event_id):
    """تغذية راجعة للفعالية"""
    event = get_object_or_404(Event, pk=event_id)

    if request.method == 'POST':
        return JsonResponse({'status': 'submitted', 'message': 'شكراً!'})

    context = {'event': event}
    return render(request, 'events/event_feedback.html', context)


def event_reviews(request, event_id):
    """تقييمات الفعالية"""
    event = get_object_or_404(Event, pk=event_id)
    context = {'event': event}
    return render(request, 'events/event_reviews.html', context)


# ==================== البحث والتصفية ====================

def search_events(request):
    """البحث في الفعاليات"""
    query = request.GET.get('q', '')
    events = Event.objects.filter(title__icontains=query)
    context = {'events': events, 'query': query}
    return render(request, 'events/search.html', context)


def filter_events(request):
    """تصفية الفعاليات"""
    return events_list(request)


def events_by_category(request, category):
    """الفعاليات حسب الفئة"""
    events = Event.objects.all()  # Add category filter if field exists
    context = {'events': events, 'category': category}
    return render(request, 'events/by_category.html', context)


def events_by_type(request, event_type):
    """الفعاليات حسب النوع"""
    events = Event.objects.filter(event_type=event_type)
    context = {'events': events, 'event_type': event_type}
    return render(request, 'events/by_type.html', context)


def events_by_organizer(request, organizer_id):
    """الفعاليات حسب المنظم"""
    from django.contrib.auth import get_user_model
    User = get_user_model()
    organizer = get_object_or_404(User, pk=organizer_id)
    events = Event.objects.filter(organizer=organizer)
    context = {'events': events, 'organizer': organizer}
    return render(request, 'events/by_organizer.html', context)


# ==================== التصدير والتقارير ====================

@login_required
def export_events(request):
    """تصدير الفعاليات"""
    # التحقق من الصلاحيات
    if not (request.user.is_executive() or request.user.is_committee_member()):
        messages.error(request, 'ليس لديك صلاحية لتصدير البيانات')
        return redirect('events:list')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="events.csv"'
    writer = csv.writer(response)
    writer.writerow(['Title', 'Type', 'Date', 'Location'])

    for event in Event.objects.all():
        writer.writerow([event.title, event.event_type, event.start_date, event.location])

    return response


@login_required
def export_to_calendar(request):
    """تصدير للتقويم"""
    return HttpResponse('Calendar Export', content_type='text/calendar')


@login_required
def events_report(request):
    """تقرير الفعاليات"""
    # التحقق من الصلاحيات
    if not (request.user.is_executive() or request.user.is_committee_member()):
        messages.error(request, 'ليس لديك صلاحية لعرض التقارير')
        return redirect('events:list')

    return render(request, 'events/report.html')


def events_statistics(request):
    """إحصائيات الفعاليات"""
    stats = {
        'total_events': Event.objects.count(),
        'upcoming': Event.objects.filter(start_date__gt=timezone.now()).count(),
    }
    return JsonResponse(stats)


# ==================== البث المباشر والفعاليات الافتراضية ====================

def event_live_stream(request, event_id):
    """البث المباشر للفعالية"""
    event = get_object_or_404(Event, pk=event_id)
    context = {'event': event}
    return render(request, 'events/live_stream.html', context)


def virtual_room(request, event_id):
    """الغرفة الافتراضية"""
    event = get_object_or_404(Event, pk=event_id)
    context = {'event': event}
    return render(request, 'events/virtual_room.html', context)


def event_recording(request, event_id):
    """تسجيل الفعالية"""
    event = get_object_or_404(Event, pk=event_id)
    context = {'event': event}
    return render(request, 'events/recording.html', context)


# ==================== الشهادات والجوائز ====================

@login_required
def generate_certificate(request, event_id):
    """توليد شهادة حضور"""
    certificate_data = {
        'user': request.user.username,
        'event': f'Event {event_id}',
        'date': timezone.now().strftime('%Y-%m-%d'),
        'certificate_code': f'CERT-{event_id}-{random.randint(1000, 9999)}'
    }
    return JsonResponse(certificate_data)


def event_certificates(request, event_id):
    """شهادات الفعالية"""
    event = get_object_or_404(Event, pk=event_id)
    context = {'event': event}
    return render(request, 'events/certificates.html', context)


@login_required
def my_certificates(request):
    """شهاداتي"""
    return render(request, 'events/my_certificates.html')


def verify_certificate(request, certificate_code):
    """التحقق من الشهادة"""
    return JsonResponse({'valid': True, 'certificate_code': certificate_code})


# ==================== واجهات API ====================

def api_upcoming_events(request):
    """API للفعاليات القادمة"""
    events = Event.objects.filter(start_date__gt=timezone.now())[:10]
    data = [{'id': e.id, 'title': e.title, 'date': e.start_date.isoformat()} for e in events]
    return JsonResponse({'events': data})


def api_event_detail(request, event_id):
    """API تفاصيل الفعالية"""
    event = get_object_or_404(Event, pk=event_id)
    data = {
        'id': event.id,
        'title': event.title,
        'description': event.description,
        'date': event.start_date.isoformat()
    }
    return JsonResponse(data)


@login_required
@require_POST
def api_register_event(request):
    """API التسجيل في فعالية"""
    return JsonResponse({'status': 'registered'})


def calendar_feed(request):
    """تغذية التقويم"""
    return HttpResponse('Calendar Feed', content_type='text/calendar')


# ==================== صفحات إضافية ====================

def about_events(request):
    """حول الفعاليات"""
    return render(request, 'events/about.html')


def event_guidelines(request):
    """إرشادات الفعاليات"""
    return render(request, 'events/guidelines.html')


def contact_organizers(request):
    """التواصل مع المنظمين"""
    return render(request, 'events/contact.html')


def sponsors_list(request):
    """قائمة الرعاة"""
    return render(request, 'events/sponsors.html')


# ==================== إدارة المتحدثين ====================

def speakers_list(request):
    """قائمة المتحدثين"""
    return render(request, 'events/speakers.html')


def speaker_detail(request, speaker_id):
    """تفاصيل المتحدث"""
    context = {'speaker_id': speaker_id}
    return render(request, 'events/speaker_detail.html', context)


@login_required
@require_POST
def add_speaker(request, event_id):
    """إضافة متحدث"""
    return JsonResponse({'status': 'added'})


def event_speakers(request, event_id):
    """متحدثو الفعالية"""
    event = get_object_or_404(Event, pk=event_id)
    context = {'event': event}
    return render(request, 'events/event_speakers.html', context)


# ==================== إدارة الموارد والقاعات ====================

def venues_list(request):
    """قائمة القاعات"""
    return render(request, 'events/venues.html')


def venue_detail(request, venue_id):
    """تفاصيل القاعة"""
    context = {'venue_id': venue_id}
    return render(request, 'events/venue_detail.html', context)


def venue_availability(request, venue_id):
    """توفر القاعة"""
    return JsonResponse({'available': True})


@login_required
@require_POST
def book_venue(request, event_id):
    """حجز قاعة"""
    return JsonResponse({'status': 'booked'})


# ==================== التسجيل والحضور ====================

@login_required
@require_POST
def mark_attendance(request, event_id):
    """تسجيل الحضور"""
    return JsonResponse({'status': 'marked'})


def attendance_list(request, event_id):
    """قائمة الحضور"""
    event = get_object_or_404(Event, pk=event_id)
    context = {'event': event}
    return render(request, 'events/attendance_list.html', context)


@login_required
@require_POST
def check_in(request, event_id):
    """تسجيل الدخول للفعالية"""
    return JsonResponse({'status': 'checked_in'})


def generate_qr_code(request, event_id):
    """توليد رمز QR"""
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(f'Event-{event_id}')
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    img_str = base64.b64encode(buffer.getvalue()).decode()

    return JsonResponse({'qr_code': f'data:image/png;base64,{img_str}'})


@login_required
def scan_qr_code(request):
    """مسح رمز QR"""
    return render(request, 'events/scan_qr.html')


# ==================== الإحصائيات والتحليلات ====================

def event_analytics(request, event_id):
    """تحليلات الفعالية"""
    event = get_object_or_404(Event, pk=event_id)
    analytics = {
        'total_participants': event.participants.count(),
        'views': 1500,
        'registrations': 250
    }
    return JsonResponse(analytics)


def events_dashboard(request):
    """لوحة تحكم الفعاليات"""
    return render(request, 'events/dashboard.html')


def trending_events(request):
    """الفعاليات الرائجة"""
    return render(request, 'events/trending.html')


def popular_events(request):
    """الفعاليات الشائعة"""
    return render(request, 'events/popular.html')


# ==================== التكامل مع وسائل التواصل ====================

def share_event(request, event_id):
    """مشاركة الفعالية"""
    share_links = {
        'facebook': f'https://facebook.com/share?url=/events/{event_id}/',
        'twitter': f'https://twitter.com/share?url=/events/{event_id}/',
    }
    return JsonResponse(share_links)


@login_required
def invite_friends(request, event_id):
    """دعوة الأصدقاء"""
    if request.method == 'POST':
        return JsonResponse({'status': 'invited'})

    event = get_object_or_404(Event, pk=event_id)
    context = {'event': event}
    return render(request, 'events/invite_friends.html', context)


def social_wall(request, event_id):
    """حائط التواصل الاجتماعي"""
    event = get_object_or_404(Event, pk=event_id)
    context = {'event': event}
    return render(request, 'events/social_wall.html', context)


# ==================== فعاليات خاصة ====================

def innovation_week(request):
    """أسبوع الابتكار"""
    return render(request, 'events/innovation_week.html')


def annual_conference(request):
    """المؤتمر السنوي"""
    return render(request, 'events/annual_conference.html')


def startup_competition(request):
    """مسابقة الشركات الناشئة"""
    return render(request, 'events/startup_competition.html')


def hackathon_2024(request):
    """هاكاثون 2024"""
    return render(request, 'events/hackathon_2024.html')


# ==================== التقويم الهجري ====================

def hijri_calendar(request):
    """التقويم الهجري"""
    return render(request, 'events/hijri_calendar.html')


def ramadan_events(request):
    """فعاليات رمضان"""
    return render(request, 'events/ramadan_events.html')


def eid_celebrations(request):
    """احتفالات العيد"""
    return render(request, 'events/eid_celebrations.html')


# ==================== إدارة الفعاليات (للمشرفين) ====================

@login_required
def admin_dashboard(request):
    """لوحة تحكم المشرف"""
    if not (request.user.is_executive() or request.user.is_admin()):
        messages.error(request, 'ليس لديك صلاحية لعرض لوحة التحكم')
        return redirect('events:list')
    return render(request, 'events/admin_dashboard.html')


@login_required
@require_POST
def approve_event(request, event_id):
    """الموافقة على الفعالية"""
    if not (request.user.is_executive() or request.user.is_committee_member()):
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    return JsonResponse({'status': 'approved'})


@login_required
@require_POST
def reject_event(request, event_id):
    """رفض الفعالية"""
    if not (request.user.is_executive() or request.user.is_committee_member()):
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    return JsonResponse({'status': 'rejected'})


@login_required
def manage_featured_events(request):
    """إدارة الفعاليات المميزة"""
    if not request.user.is_executive():
        messages.error(request, 'ليس لديك صلاحية لإدارة الفعاليات المميزة')
        return redirect('events:list')
    return render(request, 'events/featured_events.html')


@login_required
def event_settings(request):
    """إعدادات الفعاليات"""
    if not request.user.is_executive():
        messages.error(request, 'ليس لديك صلاحية لتعديل الإعدادات')
        return redirect('events:list')
    return render(request, 'events/event_settings.html')