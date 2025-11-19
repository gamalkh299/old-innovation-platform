# apps/messaging/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.http import JsonResponse
from django.db.models import Q, Count, Max
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from django.contrib import messages as django_messages

from .models import Conversation, Message
from .forms import MessageForm, NewConversationForm, ConversationSearchForm

User = get_user_model()


@login_required
def conversations_list(request):
    """قائمة المحادثات"""
    # جلب جميع المحادثات التي يشارك فيها المستخدم
    conversations = Conversation.objects.filter(
        participants=request.user
    ).annotate(
        last_message_time=Max('messages__created_at'),
        unread_count=Count(
            'messages',
            filter=Q(messages__is_read=False) & ~Q(messages__sender=request.user)
        )
    ).order_by('-last_message_time')

    # إضافة آخر رسالة ومعلومات المشارك الآخر لكل محادثة
    for conversation in conversations:
        conversation.last_message = conversation.get_last_message()
        # الحصول على المشارك الآخر
        conversation.other_participant = conversation.participants.exclude(
            id=request.user.id
        ).first()

    # Pagination
    paginator = Paginator(conversations, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # عدد الرسائل غير المقروءة الإجمالي
    total_unread = Message.objects.filter(
        conversation__participants=request.user
    ).exclude(sender=request.user).filter(is_read=False).count()

    context = {
        'page_obj': page_obj,
        'total_unread': total_unread,
    }

    return render(request, 'messaging/conversations.html', context)


@login_required
def conversation_detail(request, user_id):
    """تفاصيل المحادثة مع مستخدم معين"""
    other_user = get_object_or_404(User, id=user_id)

    # البحث عن محادثة موجودة أو إنشاء واحدة جديدة
    conversation = Conversation.objects.filter(
        participants=request.user
    ).filter(
        participants=other_user
    ).first()

    if not conversation:
        # إنشاء محادثة جديدة
        conversation = Conversation.objects.create()
        conversation.participants.add(request.user, other_user)

    # جلب الرسائل
    messages = conversation.messages.select_related('sender').order_by('created_at')

    # تحديد الرسائل كمقروءة
    messages.filter(
        ~Q(sender=request.user)
    ).update(is_read=True)

    # نموذج إرسال رسالة
    form = MessageForm()

    # Pagination للرسائل
    paginator = Paginator(messages, 50)
    page_number = request.GET.get('page')
    messages_page = paginator.get_page(page_number)

    context = {
        'conversation': conversation,
        'other_user': other_user,
        'messages': messages_page,
        'form': form,
    }

    return render(request, 'messaging/chat.html', context)


@login_required
def get_messages(request, conversation_id):
    """جلب الرسائل عبر AJAX"""
    conversation = get_object_or_404(
        Conversation.objects.filter(participants=request.user),
        id=conversation_id
    )

    # جلب آخر 50 رسالة
    messages = conversation.messages.select_related('sender').order_by('-created_at')[:50]

    # تحديد كمقروءة
    messages.filter(~Q(sender=request.user)).update(is_read=True)

    messages_data = []
    for message in reversed(messages):
        messages_data.append({
            'id': message.id,
            'sender': {
                'id': message.sender.id,
                'name': message.sender.get_full_name() or message.sender.username,
                'is_me': message.sender == request.user
            },
            'content': message.content,
            'image': message.image.url if message.image else None,
            'created_at': message.created_at.strftime('%Y-%m-%d %H:%M'),
            'is_read': message.is_read
        })

    return JsonResponse({
        'messages': messages_data,
        'conversation_id': conversation.id
    })


@login_required
@require_POST
def send_message(request):
    """إرسال رسالة"""
    conversation_id = request.POST.get('conversation_id')
    content = request.POST.get('content', '').strip()

    if not conversation_id:
        # إنشاء محادثة جديدة إذا لزم الأمر
        recipient_id = request.POST.get('recipient_id')
        if not recipient_id:
            return JsonResponse({'error': 'معرف المحادثة أو المستقبل مطلوب'}, status=400)

        recipient = get_object_or_404(User, id=recipient_id)

        # البحث عن محادثة موجودة
        conversation = Conversation.objects.filter(
            participants=request.user
        ).filter(
            participants=recipient
        ).first()

        if not conversation:
            conversation = Conversation.objects.create()
            conversation.participants.add(request.user, recipient)
    else:
        conversation = get_object_or_404(
            Conversation.objects.filter(participants=request.user),
            id=conversation_id
        )

    # إنشاء الرسالة
    if not content and not request.FILES.get('image'):
        return JsonResponse({'error': 'محتوى الرسالة مطلوب'}, status=400)

    message = Message.objects.create(
        conversation=conversation,
        sender=request.user,
        content=content
    )

    # إضافة صورة إن وجدت
    if request.FILES.get('image'):
        message.image = request.FILES['image']
        message.save()

    # تحديث وقت آخر تحديث للمحادثة
    conversation.save()

    return JsonResponse({
        'success': True,
        'message': {
            'id': message.id,
            'content': message.content,
            'image': message.image.url if message.image else None,
            'created_at': message.created_at.strftime('%Y-%m-%d %H:%M')
        }
    })


@login_required
@require_POST
def mark_as_read(request, message_id):
    """تحديد رسالة كمقروءة"""
    message = get_object_or_404(
        Message.objects.filter(conversation__participants=request.user),
        id=message_id
    )

    if message.sender != request.user:
        message.is_read = True
        message.read_by.add(request.user)
        message.save()

    return JsonResponse({'success': True})


@login_required
@require_POST
def delete_conversation(request, conversation_id):
    """حذف المحادثة"""
    conversation = get_object_or_404(
        Conversation.objects.filter(participants=request.user),
        id=conversation_id
    )

    # إزالة المستخدم من المحادثة بدلاً من حذفها نهائياً
    conversation.participants.remove(request.user)

    # إذا لم يبق مشاركون، احذف المحادثة
    if conversation.participants.count() == 0:
        conversation.delete()

    django_messages.success(request, 'تم حذف المحادثة بنجاح')
    return JsonResponse({'success': True})


@login_required
def search_conversations(request):
    """البحث في المحادثات"""
    form = ConversationSearchForm(request.GET)
    results = []

    if form.is_valid():
        query = form.cleaned_data.get('query')
        date_from = form.cleaned_data.get('date_from')
        date_to = form.cleaned_data.get('date_to')

        if query:
            # البحث في الرسائل
            messages = Message.objects.filter(
                conversation__participants=request.user
            ).filter(
                Q(content__icontains=query) |
                Q(sender__username__icontains=query) |
                Q(sender__first_name__icontains=query) |
                Q(sender__last_name__icontains=query)
            ).select_related('sender', 'conversation')

            if date_from:
                messages = messages.filter(created_at__gte=date_from)
            if date_to:
                messages = messages.filter(created_at__lte=date_to)

            results = messages[:50]

    context = {
        'form': form,
        'results': results,
    }

    return render(request, 'messaging/search.html', context)


@login_required
def new_conversation(request):
    """بدء محادثة جديدة"""
    if request.method == 'POST':
        form = NewConversationForm(request.POST, user=request.user)
        if form.is_valid():
            recipient = form.cleaned_data['recipient']
            message_content = form.cleaned_data['message']

            # البحث عن محادثة موجودة أو إنشاء جديدة
            conversation = Conversation.objects.filter(
                participants=request.user
            ).filter(
                participants=recipient
            ).first()

            if not conversation:
                conversation = Conversation.objects.create()
                conversation.participants.add(request.user, recipient)

            # إنشاء الرسالة الأولى
            Message.objects.create(
                conversation=conversation,
                sender=request.user,
                content=message_content
            )

            django_messages.success(request, 'تم إرسال الرسالة بنجاح')
            return redirect('messaging:conversation', user_id=recipient.id)
    else:
        form = NewConversationForm(user=request.user)

    context = {
        'form': form,
    }

    return render(request, 'messaging/new.html', context)


@login_required
def unread_count(request):
    """عدد الرسائل غير المقروءة"""
    count = Message.objects.filter(
        conversation__participants=request.user
    ).exclude(
        sender=request.user
    ).filter(
        is_read=False
    ).count()

    return JsonResponse({'count': count})