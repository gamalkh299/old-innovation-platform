# apps/events/urls.py

from django.urls import path
from . import views

app_name = 'events'

urlpatterns = [
    # الصفحة الرئيسية للفعاليات
    path('', views.events_list, name='list'),

    # إدارة الفعاليات (CRUD)
    path('create/', views.create_event, name='create'),
    path('<int:event_id>/', views.event_detail, name='detail'),
    path('<int:event_id>/edit/', views.edit_event, name='edit'),
    path('<int:event_id>/delete/', views.delete_event, name='delete'),

    # التفاعل مع الفعاليات
    path('<int:event_id>/join/', views.join_event, name='join'),
    path('<int:event_id>/leave/', views.leave_event, name='leave'),
    path('<int:event_id>/participants/', views.event_participants, name='participants'),

    # عرض الفعاليات حسب التصنيف
    path('calendar/', views.events_calendar, name='calendar'),
    path('upcoming/', views.upcoming_events, name='upcoming'),
    path('past/', views.past_events, name='past'),
    path('my-events/', views.my_events, name='my_events'),

    # المسابقات والهاكاثونات
    path('competitions/', views.competitions_list, name='competitions'),
    path('competition/<int:competition_id>/', views.competition_detail, name='competition_detail'),
    path('competition/<int:competition_id>/register/', views.register_competition, name='competition_register'),
    path('competition/<int:competition_id>/teams/', views.competition_teams, name='competition_teams'),
    path('competition/<int:competition_id>/create-team/', views.create_team, name='create_team'),
    path('team/<int:team_id>/join/', views.join_team, name='join_team'),
    path('team/<int:team_id>/leave/', views.leave_team, name='leave_team'),
    path('team/<int:team_id>/edit/', views.edit_team, name='edit_team'),
    path('team/<int:team_id>/delete/', views.delete_team, name='delete_team'),
    path('team/<int:team_id>/members/', views.team_members, name='team_members'),
    path('team/<int:team_id>/add-member/', views.add_team_member, name='add_team_member'),
    path('team/<int:team_id>/remove-member/<int:user_id>/', views.remove_team_member, name='remove_team_member'),

    # إدارة المسابقات
    path('competition/create/', views.create_competition, name='create_competition'),
    path('competition/<int:competition_id>/edit/', views.edit_competition, name='edit_competition'),
    path('competition/<int:competition_id>/delete/', views.delete_competition, name='delete_competition'),
    path('competition/<int:competition_id>/judges/', views.competition_judges, name='competition_judges'),
    path('competition/<int:competition_id>/add-judge/', views.add_judge, name='add_judge'),
    path('competition/<int:competition_id>/remove-judge/<int:judge_id>/', views.remove_judge, name='remove_judge'),
    path('competition/<int:competition_id>/submit-project/', views.submit_project, name='submit_project'),
    path('competition/<int:competition_id>/submissions/', views.competition_submissions,
         name='competition_submissions'),
    path('submission/<int:submission_id>/', views.submission_detail, name='submission_detail'),
    path('submission/<int:submission_id>/evaluate/', views.evaluate_submission, name='evaluate_submission'),

    # الورش والتدريبات
    path('workshops/', views.workshops_list, name='workshops'),
    path('workshop/<int:workshop_id>/', views.workshop_detail, name='workshop_detail'),
    path('workshop/<int:workshop_id>/register/', views.register_workshop, name='register_workshop'),
    path('workshop/<int:workshop_id>/materials/', views.workshop_materials, name='workshop_materials'),
    path('workshop/<int:workshop_id>/feedback/', views.workshop_feedback, name='workshop_feedback'),

    # الندوات والمحاضرات
    path('seminars/', views.seminars_list, name='seminars'),
    path('seminar/<int:seminar_id>/', views.seminar_detail, name='seminar_detail'),
    path('seminar/<int:seminar_id>/register/', views.register_seminar, name='register_seminar'),
    path('seminar/<int:seminar_id>/questions/', views.seminar_questions, name='seminar_questions'),
    path('seminar/<int:seminar_id>/ask-question/', views.ask_question, name='ask_question'),

    # التذكيرات والإشعارات
    path('<int:event_id>/remind-me/', views.set_reminder, name='set_reminder'),
    path('<int:event_id>/cancel-reminder/', views.cancel_reminder, name='cancel_reminder'),
    path('reminders/', views.my_reminders, name='my_reminders'),

    # التقييم والتغذية الراجعة
    path('<int:event_id>/rate/', views.rate_event, name='rate_event'),
    path('<int:event_id>/feedback/', views.event_feedback, name='event_feedback'),
    path('<int:event_id>/reviews/', views.event_reviews, name='event_reviews'),

    # البحث والتصفية
    path('search/', views.search_events, name='search'),
    path('filter/', views.filter_events, name='filter'),
    path('category/<str:category>/', views.events_by_category, name='by_category'),
    path('type/<str:event_type>/', views.events_by_type, name='by_type'),
    path('organizer/<int:organizer_id>/', views.events_by_organizer, name='by_organizer'),

    # التصدير والتقارير
    path('export/', views.export_events, name='export'),
    path('export/calendar/', views.export_to_calendar, name='export_calendar'),
    path('report/', views.events_report, name='report'),
    path('statistics/', views.events_statistics, name='statistics'),

    # البث المباشر والفعاليات الافتراضية
    path('<int:event_id>/live/', views.event_live_stream, name='live_stream'),
    path('<int:event_id>/virtual-room/', views.virtual_room, name='virtual_room'),
    path('<int:event_id>/recording/', views.event_recording, name='recording'),

    # الشهادات والجوائز
    path('<int:event_id>/certificate/', views.generate_certificate, name='certificate'),
    path('<int:event_id>/certificates/', views.event_certificates, name='certificates'),
    path('my-certificates/', views.my_certificates, name='my_certificates'),
    path('certificate/<str:certificate_code>/verify/', views.verify_certificate, name='verify_certificate'),

    # واجهات API للتطبيقات الخارجية
    path('api/upcoming/', views.api_upcoming_events, name='api_upcoming'),
    path('api/event/<int:event_id>/', views.api_event_detail, name='api_event_detail'),
    path('api/register/', views.api_register_event, name='api_register'),
    path('api/calendar-feed/', views.calendar_feed, name='calendar_feed'),

    # صفحات إضافية
    path('about/', views.about_events, name='about'),
    path('guidelines/', views.event_guidelines, name='guidelines'),
    path('contact/', views.contact_organizers, name='contact'),
    path('sponsors/', views.sponsors_list, name='sponsors'),

    # إدارة المتحدثين والضيوف
    path('speakers/', views.speakers_list, name='speakers'),
    path('speaker/<int:speaker_id>/', views.speaker_detail, name='speaker_detail'),
    path('<int:event_id>/add-speaker/', views.add_speaker, name='add_speaker'),
    path('<int:event_id>/speakers/', views.event_speakers, name='event_speakers'),

    # إدارة الموارد والقاعات
    path('venues/', views.venues_list, name='venues'),
    path('venue/<int:venue_id>/', views.venue_detail, name='venue_detail'),
    path('venue/<int:venue_id>/availability/', views.venue_availability, name='venue_availability'),
    path('<int:event_id>/book-venue/', views.book_venue, name='book_venue'),

    # التسجيل والحضور
    path('<int:event_id>/attendance/', views.mark_attendance, name='mark_attendance'),
    path('<int:event_id>/attendance-list/', views.attendance_list, name='attendance_list'),
    path('<int:event_id>/check-in/', views.check_in, name='check_in'),
    path('<int:event_id>/qr-code/', views.generate_qr_code, name='qr_code'),
    path('scan-qr/', views.scan_qr_code, name='scan_qr'),

    # الإحصائيات والتحليلات
    path('<int:event_id>/analytics/', views.event_analytics, name='event_analytics'),
    path('dashboard/', views.events_dashboard, name='dashboard'),
    path('trending/', views.trending_events, name='trending'),
    path('popular/', views.popular_events, name='popular'),

    # التكامل مع وسائل التواصل الاجتماعي
    path('<int:event_id>/share/', views.share_event, name='share'),
    path('<int:event_id>/invite-friends/', views.invite_friends, name='invite_friends'),
    path('<int:event_id>/social-wall/', views.social_wall, name='social_wall'),

    path('<int:event_id>/join/', views.join_event, name='join'),
    path('<int:event_id>/leave/', views.leave_event, name='leave'),

    # المشاركون + إدارة
    path('<int:event_id>/participants/', views.event_participants, name='participants'),
    path('<int:event_id>/participants/csv/', views.participants_csv, name='participants_csv'),
    path('<int:event_id>/participants/<int:user_id>/remove/', views.remove_participant, name='remove_participant'),
]

# نضيف URLs إضافية للمسارات المخصصة
event_patterns = [
    # مسارات مخصصة للفعاليات الخاصة
    path('innovation-week/', views.innovation_week, name='innovation_week'),
    path('annual-conference/', views.annual_conference, name='annual_conference'),
    path('startup-competition/', views.startup_competition, name='startup_competition'),
    path('hackathon-2024/', views.hackathon_2024, name='hackathon_2024'),
]

urlpatterns += event_patterns

# URLs للتقويم الهجري (للدول العربية)
hijri_patterns = [
    path('hijri-calendar/', views.hijri_calendar, name='hijri_calendar'),
    path('ramadan-events/', views.ramadan_events, name='ramadan_events'),
    path('eid-celebrations/', views.eid_celebrations, name='eid_celebrations'),
]

urlpatterns += hijri_patterns

# URLs للإدارة (للمشرفين فقط)
admin_patterns = [
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/approve/<int:event_id>/', views.approve_event, name='approve_event'),
    path('admin/reject/<int:event_id>/', views.reject_event, name='reject_event'),
    path('admin/featured/', views.manage_featured_events, name='featured_events'),
    path('admin/settings/', views.event_settings, name='event_settings'),
]

urlpatterns += admin_patterns