# apps/social/views_extended.py - الدوال الإضافية

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q, Count, Exists, OuterRef
from django.contrib.auth import get_user_model
from datetime import timedelta
import json

from .models import (
    Profile, Follow, FollowRequest, Notification,
    Message, Conversation, Post, Comment, Story
)

User = get_user_model()


# ============= نظام المتابعة =============

@login_required
def follow_user(request, user_id):
    """متابعة مستخدم"""
    if request.method == 'POST':
        user_to_follow = get_object_or_404(User, id=user_id)

        if user_to_follow == request.user:
            return JsonResponse({'error': 'لا يمكنك متابعة نفسك'}, status=400)

        # التحقق من الحساب الخاص
        if user_to_follow.profile.is_private:
            # إرسال طلب متابعة
            follow_request, created = FollowRequest.objects.get_or_create(
                from_user=request.user,
                to_user=user_to_follow
            )

            if created:
                # إنشاء إشعار
                Notification.objects.create(
                    recipient=user_to_follow,
                    sender=request.user,
                    notification_type='follow_request',
                    message=f'{request.user.username} أرسل طلب متابعة'
                )

                return JsonResponse({
                    'status': 'requested',
                    'message': 'تم إرسال طلب المتابعة'
                })
            else:
                return JsonResponse({
                    'status': 'already_requested',
                    'message': 'طلب المتابعة موجود بالفعل'
                })
        else:
            # المتابعة المباشرة للحسابات العامة
            follow, created = Follow.objects.get_or_create(
                follower=request.user,
                following=user_to_follow
            )

            if created:
                # تحديث الإحصائيات
                request.user.profile.following_count += 1
                request.user.profile.save()
                user_to_follow.profile.followers_count += 1
                user_to_follow.profile.save()

                # إنشاء إشعار
                Notification.objects.create(
                    recipient=user_to_follow,
                    sender=request.user,
                    notification_type='follow',
                    message=f'{request.user.username} بدأ بمتابعتك'
                )

                return JsonResponse({
                    'status': 'followed',
                    'followers_count': user_to_follow.profile.followers_count
                })
            else:
                return JsonResponse({
                    'status': 'already_following',
                    'message': 'أنت تتابع هذا المستخدم بالفعل'
                })

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def unfollow_user(request, user_id):
    """إلغاء متابعة مستخدم"""
    if request.method == 'POST':
        user_to_unfollow = get_object_or_404(User, id=user_id)

        follow = Follow.objects.filter(
            follower=request.user,
            following=user_to_unfollow
        ).first()

        if follow:
            follow.delete()

            # تحديث الإحصائيات
            request.user.profile.following_count -= 1
            request.user.profile.save()
            user_to_unfollow.profile.followers_count -= 1
            user_to_unfollow.profile.save()

            return JsonResponse({
                'status': 'unfollowed',
                'followers_count': user_to_unfollow.profile.followers_count
            })
        else:
            # التحقق من طلب المتابعة
            follow_request = FollowRequest.objects.filter(
                from_user=request.user,
                to_user=user_to_unfollow
            ).first()

            if follow_request:
                follow_request.delete()
                return JsonResponse({'status': 'request_cancelled'})

            return JsonResponse({'error': 'لست متابعاً لهذا المستخدم'}, status=400)

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def follow_requests(request):
    """عرض طلبات المتابعة"""
    requests = FollowRequest.objects.filter(
        to_user=request.user
    ).select_related('from_user', 'from_user__profile')

    return render(request, 'social/follow_requests.html', {
        'follow_requests': requests
    })


@login_required
def accept_follow_request(request, request_id):
    """قبول طلب المتابعة"""
    if request.method == 'POST':
        follow_request = get_object_or_404(
            FollowRequest,
            id=request_id,
            to_user=request.user
        )

        # إنشاء المتابعة
        Follow.objects.create(
            follower=follow_request.from_user,
            following=request.user
        )

        # تحديث الإحصائيات
        follow_request.from_user.profile.following_count += 1
        follow_request.from_user.profile.save()
        request.user.profile.followers_count += 1
        request.user.profile.save()

        # إنشاء إشعار
        Notification.objects.create(
            recipient=follow_request.from_user,
            sender=request.user,
            notification_type='follow_accepted',
            message=f'{request.user.username} قبل طلب متابعتك'
        )

        # حذف الطلب
        follow_request.delete()

        return JsonResponse({'status': 'accepted'})

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def reject_follow_request(request, request_id):
    """رفض طلب المتابعة"""
    if request.method == 'POST':
        follow_request = get_object_or_404(
            FollowRequest,
            id=request_id,
            to_user=request.user
        )
        follow_request.delete()

        return JsonResponse({'status': 'rejected'})

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def followers_list(request, username):
    """قائمة المتابعين"""
    user = get_object_or_404(User, username=username)

    followers = User.objects.filter(
        following_relations__following=user
    ).select_related('profile').annotate(
        is_following_back=Exists(
            Follow.objects.filter(
                follower=user,
                following=OuterRef('pk')
            )
        )
    )

    paginator = Paginator(followers, 20)
    page = request.GET.get('page')
    followers = paginator.get_page(page)

    return render(request, 'social/followers.html', {
        'profile_user': user,
        'followers': followers
    })


@login_required
def following_list(request, username):
    """قائمة المتابَعين"""
    user = get_object_or_404(User, username=username)

    following = User.objects.filter(
        follower_relations__follower=user
    ).select_related('profile').annotate(
        is_following_back=Exists(
            Follow.objects.filter(
                follower=OuterRef('pk'),
                following=user
            )
        )
    )

    paginator = Paginator(following, 20)
    page = request.GET.get('page')
    following = paginator.get_page(page)

    return render(request, 'social/following.html', {
        'profile_user': user,
        'following': following
    })


# ============= نظام الإشعارات =============

@login_required
def notifications_list(request):
    """قائمة الإشعارات"""
    notifications = request.user.notifications.select_related(
        'sender', 'sender__profile'
    )

    # تحديد الإشعارات كمشاهدة
    notifications.filter(is_seen=False).update(is_seen=True)

    # التصفح
    paginator = Paginator(notifications, 20)
    page = request.GET.get('page')
    notifications = paginator.get_page(page)

    return render(request, 'social/notifications.html', {
        'notifications': notifications
    })


@login_required
def mark_notification_read(request, notification_id):
    """تحديد الإشعار كمقروء"""
    if request.method == 'POST':
        notification = get_object_or_404(
            Notification,
            id=notification_id,
            recipient=request.user
        )
        notification.is_read = True
        notification.save()

        return JsonResponse({'status': 'read'})

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def mark_all_notifications_read(request):
    """تحديد جميع الإشعارات كمقروءة"""
    if request.method == 'POST':
        request.user.notifications.update(is_read=True)
        return JsonResponse({'status': 'all_read'})

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def get_unread_notifications_count(request):
    """الحصول على عدد الإشعارات غير المقروءة"""
    count = request.user.notifications.filter(is_read=False).count()
    return JsonResponse({'count': count})


# ============= نظام الرسائل الخاصة =============

@login_required
def messages_inbox(request):
    """صندوق الوارد للرسائل"""
    conversations = Conversation.objects.filter(
        participants=request.user
    ).annotate(
        unread_count=Count(
            'participants__received_messages',
            filter=Q(
                participants__received_messages__is_read=False,
                participants__received_messages__sender__in=F('participants')
            )
        )
    ).select_related('last_message', 'last_message__sender')

    return render(request, 'social/messages/inbox.html', {
        'conversations': conversations
    })


@login_required
def conversation_view(request, user_id):
    """عرض المحادثة مع مستخدم"""
    other_user = get_object_or_404(User, id=user_id)

    # الحصول على المحادثة أو إنشاؤها
    conversation = Conversation.objects.filter(
        participants=request.user
    ).filter(
        participants=other_user
    ).first()

    if not conversation:
        conversation = Conversation.objects.create()
        conversation.participants.add(request.user, other_user)

    # جلب الرسائل
    messages_list = Message.objects.filter(
        Q(sender=request.user, recipient=other_user) |
        Q(sender=other_user, recipient=request.user)
    ).order_by('created_at')

    # تحديد الرسائل كمقروءة
    messages_list.filter(
        recipient=request.user,
        is_read=False
    ).update(is_read=True, read_at=timezone.now())

    # التصفح
    paginator = Paginator(messages_list, 50)
    page = request.GET.get('page')
    messages_page = paginator.get_page(page)

    return render(request, 'social/messages/conversation.html', {
        'conversation': conversation,
        'other_user': other_user,
        'messages': messages_page
    })


@login_required
def send_message(request, user_id):
    """إرسال رسالة"""
    if request.method == 'POST':
        recipient = get_object_or_404(User, id=user_id)

        # التحقق من إمكانية إرسال الرسالة
        if recipient.profile.is_private:
            is_following = Follow.objects.filter(
                follower=request.user,
                following=recipient
            ).exists()

            if not is_following and recipient != request.user:
                return JsonResponse({
                    'error': 'لا يمكنك إرسال رسالة لهذا المستخدم'
                }, status=403)

        content = request.POST.get('content', '').strip()
        image = request.FILES.get('image')

        if not content and not image:
            return JsonResponse({'error': 'الرسالة فارغة'}, status=400)

        # إنشاء الرسالة
        message = Message.objects.create(
            sender=request.user,
            recipient=recipient,
            content=content,
            image=image
        )

        # تحديث المحادثة
        conversation = Conversation.objects.filter(
            participants=request.user
        ).filter(
            participants=recipient
        ).first()

        if not conversation:
            conversation = Conversation.objects.create()
            conversation.participants.add(request.user, recipient)

        conversation.last_message = message
        conversation.save()

        # إنشاء إشعار
        Notification.objects.create(
            recipient=recipient,
            sender=request.user,
            notification_type='message',
            message=f'رسالة جديدة من {request.user.username}'
        )

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'status': 'sent',
                'message_id': message.id,
                'content': message.content,
                'created_at': message.created_at.strftime('%H:%M')
            })

        return redirect('social:conversation', user_id=user_id)

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def delete_message(request, message_id):
    """حذف رسالة"""
    if request.method == 'POST':
        message = get_object_or_404(Message, id=message_id)

        if message.sender == request.user:
            message.is_deleted_by_sender = True
        elif message.recipient == request.user:
            message.is_deleted_by_recipient = True
        else:
            return JsonResponse({'error': 'غير مصرح'}, status=403)

        message.save()

        # حذف الرسالة نهائياً إذا حذفها الطرفان
        if message.is_deleted_by_sender and message.is_deleted_by_recipient:
            message.delete()

        return JsonResponse({'status': 'deleted'})

    return JsonResponse({'error': 'Method not allowed'}, status=405)


# ============= نظام القصص الكامل =============

@login_required
def create_story_advanced(request):
    """إنشاء قصة متقدمة"""
    if request.method == 'POST':
        story_type = request.POST.get('story_type', 'image')

        story = Story(
            user=request.user,
            story_type=story_type,
            caption=request.POST.get('caption', '')
        )

        if story_type == 'image' and request.FILES.get('image'):
            story.image = request.FILES['image']
        elif story_type == 'video' and request.FILES.get('video'):
            story.video = request.FILES['video']
        elif story_type == 'text':
            story.text_content = request.POST.get('text_content', '')
            story.background_color = request.POST.get('background_color', '#000000')

        story.save()

        messages.success(request, 'تم نشر القصة بنجاح')
        return redirect('social:stories_viewer')

    return render(request, 'social/stories/create.html')


@login_required
def stories_viewer(request):
    """عارض القصص المتقدم"""
    # القصص النشطة من المتابَعين
    following_users = Follow.objects.filter(
        follower=request.user
    ).values_list('following', flat=True)

    stories = Story.objects.filter(
        Q(user__in=following_users) | Q(user=request.user),
        expires_at__gt=timezone.now(),
        is_highlight=False
    ).select_related('user', 'user__profile').order_by('user', '-created_at')

    # تجميع القصص حسب المستخدم
    users_stories = {}
    for story in stories:
        if story.user not in users_stories:
            users_stories[story.user] = {
                'user': story.user,
                'stories': [],
                'has_unviewed': False
            }

        users_stories[story.user]['stories'].append(story)

        if request.user not in story.viewers.all():
            users_stories[story.user]['has_unviewed'] = True

    return render(request, 'social/stories/viewer.html', {
        'users_stories': users_stories.values()
    })


@login_required
def view_story_advanced(request, story_id):
    """عرض قصة مع تسجيل المشاهدة"""
    story = get_object_or_404(Story, id=story_id)

    if story.is_expired and not story.is_highlight:
        messages.error(request, 'انتهت صلاحية هذه القصة')
        return redirect('social:stories_viewer')

    # تسجيل المشاهدة
    if request.user != story.user:
        story.viewers.add(request.user)

        # إشعار للمالك
        if story.user.profile.push_notifications:
            Notification.objects.create(
                recipient=story.user,
                sender=request.user,
                notification_type='story_view',
                message=f'{request.user.username} شاهد قصتك'
            )

    # القصص التالية والسابقة لنفس المستخدم
    next_story = Story.objects.filter(
        user=story.user,
        created_at__gt=story.created_at,
        expires_at__gt=timezone.now()
    ).first()

    previous_story = Story.objects.filter(
        user=story.user,
        created_at__lt=story.created_at,
        expires_at__gt=timezone.now()
    ).last()

    return render(request, 'social/stories/view.html', {
        'story': story,
        'next_story': next_story,
        'previous_story': previous_story,
        'viewers': story.viewers.all() if story.user == request.user else None
    })


@login_required
def create_highlight(request):
    """إنشاء قصة مميزة"""
    if request.method == 'POST':
        stories_ids = request.POST.getlist('stories')
        title = request.POST.get('title', 'قصة مميزة')

        for story_id in stories_ids:
            story = Story.objects.filter(
                id=story_id,
                user=request.user
            ).first()

            if story:
                story.is_highlight = True
                story.highlight_title = title
                story.expires_at = timezone.now() + timedelta(days=365)  # سنة كاملة
                story.save()

        messages.success(request, 'تم إنشاء القصة المميزة')
        return redirect('social:profile', username=request.user.username)

    # القصص المتاحة للتحويل لقصص مميزة
    available_stories = Story.objects.filter(
        user=request.user,
        is_highlight=False
    ).order_by('-created_at')

    return render(request, 'social/stories/create_highlight.html', {
        'available_stories': available_stories
    })


# ============= الملف الشخصي المحدث =============

def user_profile(request, username):
    """عرض الملف الشخصي للمستخدم"""
    user = get_object_or_404(User, username=username)
    profile = user.profile

    # التحقق من الخصوصية
    is_following = False
    follow_request_sent = False

    if request.user.is_authenticated and request.user != user:
        is_following = Follow.objects.filter(
            follower=request.user,
            following=user
        ).exists()

        follow_request_sent = FollowRequest.objects.filter(
            from_user=request.user,
            to_user=user
        ).exists()

    # جلب المنشورات حسب الخصوصية
    if user == request.user or not profile.is_private or is_following:
        posts = Post.objects.filter(author=user).select_related(
            'author', 'author__profile'
        ).prefetch_related('tags', 'likes', 'comments')
    else:
        posts = Post.objects.none()

    # القصص المميزة
    highlights = Story.objects.filter(
        user=user,
        is_highlight=True
    ).values('highlight_title').annotate(
        count=Count('id'),
        latest_image=models.Max('image')
    ).order_by('-count')

    # الإحصائيات
    stats = {
        'posts_count': user.posts.count(),
        'followers_count': profile.followers_count,
        'following_count': profile.following_count
    }

    # التصفح
    paginator = Paginator(posts, 12)
    page = request.GET.get('page')
    posts = paginator.get_page(page)

    context = {
        'profile_user': user,
        'profile': profile,
        'posts': posts,
        'stats': stats,
        'is_following': is_following,
        'follow_request_sent': follow_request_sent,
        'highlights': highlights,
        'is_own_profile': user == request.user
    }

    return render(request, 'social/profile.html', context)


@login_required
def edit_profile(request):
    """تعديل الملف الشخصي"""
    profile = request.user.profile

    if request.method == 'POST':
        # تحديث معلومات المستخدم
        user = request.user
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.email = request.POST.get('email', '')
        user.save()

        # تحديث الملف الشخصي
        profile.bio = request.POST.get('bio', '')
        profile.location = request.POST.get('location', '')
        profile.website = request.POST.get('website', '')
        profile.twitter = request.POST.get('twitter', '')
        profile.instagram = request.POST.get('instagram', '')
        profile.linkedin = request.POST.get('linkedin', '')

        # الخصوصية
        profile.is_private = request.POST.get('is_private') == 'on'
        profile.email_notifications = request.POST.get('email_notifications') == 'on'
        profile.push_notifications = request.POST.get('push_notifications') == 'on'

        # الصورة الشخصية
        if request.FILES.get('avatar'):
            profile.avatar = request.FILES['avatar']

        # تاريخ الميلاد
        birth_date = request.POST.get('birth_date')
        if birth_date:
            profile.birth_date = birth_date

        profile.save()

        messages.success(request, 'تم تحديث الملف الشخصي بنجاح')
        return redirect('social:profile', username=user.username)

    return render(request, 'social/edit_profile.html', {
        'profile': profile
    })