# apps/groups/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST, require_http_methods
from django.utils import timezone

from .models import Group, GroupPost, GroupPostComment, GroupPostShare
from .forms import GroupForm, GroupPostForm, GroupSearchForm, GroupSettingsForm, InviteMembersForm


def groups_list(request):
    """قائمة المجموعات"""
    # Build the base query based on user authentication
    if request.user.is_authenticated:
        # For authenticated users: show public groups and private groups they're members of
        groups = Group.objects.filter(
            Q(privacy='public') | Q(privacy='private', members=request.user)
        ).distinct()
    else:
        # For non-authenticated users: show only public groups
        groups = Group.objects.filter(privacy='public')

    # Add annotations and select related
    groups = groups.annotate(
        member_count_annotated=Count('members', distinct=True),
        post_count_annotated=Count('group_posts', distinct=True)
    ).select_related('creator').order_by('-created_at')

    # Pagination
    paginator = Paginator(groups, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Statistics
    stats = {
        'total_groups': Group.objects.count(),
        'public_groups': Group.objects.filter(privacy='public').count(),
        'trending_groups': Group.objects.filter(is_trending=True).count(),
    }

    context = {
        'page_obj': page_obj,
        'stats': stats,
    }

    return render(request, 'groups/group_list.html', context)


@login_required
def create_group(request):
    """إنشاء مجموعة جديدة"""
    if request.method == 'POST':
        form = GroupForm(request.POST, request.FILES)
        if form.is_valid():
            group = form.save(commit=False)
            group.creator = request.user
            group.save()

            # إضافة المنشئ كعضو ومدير
            group.members.add(request.user)
            group.admins.add(request.user)

            messages.success(request, 'تم إنشاء المجموعة بنجاح!')
            return redirect('groups:detail', group_id=group.id)
    else:
        form = GroupForm()

    context = {
        'form': form,
    }

    return render(request, 'groups/group_create.html', context)


def group_detail(request, group_id):
    """عرض تفاصيل المجموعة"""
    group = get_object_or_404(
        Group.objects.annotate(
            member_count_annotated=Count('members')
        ).select_related('creator'),
        id=group_id
    )

    # التحقق من الصلاحيات للمجموعات الخاصة
    if group.privacy == 'private' and request.user not in group.members.all():
        if not request.user.is_authenticated:
            messages.warning(request, 'يجب تسجيل الدخول للوصول لهذه المجموعة')
            return redirect('account_login')
        messages.error(request, 'هذه مجموعة خاصة ولست عضواً فيها')
        return redirect('groups:list')

    # جلب المنشورات
    posts = group.group_posts.select_related('author').prefetch_related('likes', 'comments')

    # إضافة معلومات الإعجاب لكل منشور
    if request.user.is_authenticated:
        for post in posts:
            post.user_liked = request.user in post.likes.all()

    # Pagination للمنشورات
    paginator = Paginator(posts, 10)
    page_number = request.GET.get('page')
    posts_page = paginator.get_page(page_number)

    # نموذج إضافة منشور
    post_form = GroupPostForm()

    # معلومات العضوية
    is_member = request.user in group.members.all() if request.user.is_authenticated else False
    is_admin = request.user in group.admins.all() if request.user.is_authenticated else False
    is_creator = request.user == group.creator if request.user.is_authenticated else False

    context = {
        'group': group,
        'posts': posts_page,
        'post_form': post_form,
        'is_member': is_member,
        'is_admin': is_admin,
        'is_creator': is_creator,
        'members_sample': group.members.all()[:8],
        'total_members': group.member_count,
    }

    return render(request, 'groups/group_detail.html', context)


@login_required
def edit_group(request, group_id):
    """تعديل المجموعة"""
    group = get_object_or_404(Group, id=group_id)

    # التحقق من الصلاحيات
    if request.user != group.creator and request.user not in group.admins.all():
        messages.error(request, 'ليس لديك صلاحية تعديل هذه المجموعة')
        return redirect('groups:detail', group_id=group_id)

    if request.method == 'POST':
        form = GroupForm(request.POST, request.FILES, instance=group)
        if form.is_valid():
            form.save()
            messages.success(request, 'تم تحديث المجموعة بنجاح')
            return redirect('groups:detail', group_id=group_id)
    else:
        form = GroupForm(instance=group)

    context = {
        'form': form,
        'group': group,
    }

    return render(request, 'groups/group_edit.html', context)


@login_required
@require_POST
def delete_group(request, group_id):
    """حذف المجموعة"""
    group = get_object_or_404(Group, id=group_id)

    # التحقق من الصلاحيات - فقط المنشئ يمكنه الحذف
    if request.user != group.creator:
        return JsonResponse({'error': 'ليس لديك صلاحية حذف هذه المجموعة'}, status=403)

    group.delete()
    messages.success(request, 'تم حذف المجموعة بنجاح')
    return JsonResponse({'success': True, 'redirect': '/groups/'})


@login_required
@require_POST
def join_group(request, group_id):
    """الانضمام للمجموعة"""
    group = get_object_or_404(Group, id=group_id)

    if request.user in group.members.all():
        return JsonResponse({'error': 'أنت عضو في المجموعة بالفعل'}, status=400)

    # إضافة العضو
    group.members.add(request.user)

    return JsonResponse({
        'success': True,
        'message': 'تم الانضمام للمجموعة بنجاح',
        'member_count': group.member_count
    })


@login_required
@require_POST
def leave_group(request, group_id):
    """مغادرة المجموعة"""
    group = get_object_or_404(Group, id=group_id)

    if request.user not in group.members.all():
        return JsonResponse({'error': 'لست عضواً في هذه المجموعة'}, status=400)

    # منع المنشئ من مغادرة المجموعة
    if request.user == group.creator:
        return JsonResponse({'error': 'لا يمكن للمنشئ مغادرة المجموعة'}, status=400)

    # إزالة العضو
    group.members.remove(request.user)

    # إزالته من المدراء إن كان مديراً
    if request.user in group.admins.all():
        group.admins.remove(request.user)

    return JsonResponse({
        'success': True,
        'message': 'تمت مغادرة المجموعة',
        'member_count': group.member_count
    })


def group_members(request, group_id):
    """أعضاء المجموعة"""
    group = get_object_or_404(Group, id=group_id)

    # التحقق من الصلاحيات للمجموعات الخاصة
    if group.privacy == 'private' and request.user not in group.members.all():
        if not request.user.is_authenticated:
            messages.error(request, 'يجب تسجيل الدخول لعرض أعضاء هذه المجموعة')
            return redirect('account_login')
        messages.error(request, 'لا يمكنك عرض أعضاء هذه المجموعة')
        return redirect('groups:detail', group_id=group_id)

    members = group.members.all()
    admins = group.admins.all()

    # Pagination
    paginator = Paginator(members, 20)
    page_number = request.GET.get('page')
    members_page = paginator.get_page(page_number)

    context = {
        'group': group,
        'members': members_page,
        'admins': admins,
        'is_admin': request.user in admins if request.user.is_authenticated else False,
    }

    return render(request, 'groups/group_members.html', context)


@login_required
def group_settings(request, group_id):
    """إعدادات المجموعة"""
    group = get_object_or_404(Group, id=group_id)

    # التحقق من الصلاحيات
    if request.user != group.creator and request.user not in group.admins.all():
        messages.error(request, 'ليس لديك صلاحية الوصول لإعدادات المجموعة')
        return redirect('groups:detail', group_id=group_id)

    if request.method == 'POST':
        form = GroupSettingsForm(request.POST, instance=group)
        if form.is_valid():
            form.save()
            messages.success(request, 'تم حفظ الإعدادات بنجاح')
            return redirect('groups:settings', group_id=group_id)
    else:
        form = GroupSettingsForm(instance=group)

    # نموذج دعوة أعضاء
    invite_form = InviteMembersForm(group=group)

    context = {
        'group': group,
        'form': form,
        'invite_form': invite_form,
        'is_creator': request.user == group.creator,
    }

    return render(request, 'groups/group_settings.html', context)


@login_required
@require_POST
def create_group_post(request, group_id):
    """إنشاء منشور في المجموعة"""
    group = get_object_or_404(Group, id=group_id)

    # التحقق من العضوية
    if request.user not in group.members.all():
        return JsonResponse({'error': 'يجب أن تكون عضواً في المجموعة للنشر'}, status=403)

    form = GroupPostForm(request.POST, request.FILES)
    if form.is_valid():
        post = form.save(commit=False)
        post.group = group
        post.author = request.user
        post.save()

        return JsonResponse({
            'success': True,
            'post': {
                'id': post.id,
                'content': post.content,
                'author': post.author.username,
                'created_at': post.created_at.strftime('%Y-%m-%d %H:%M'),
                'image': post.image.url if post.image else None,
                'likes_count': 0,
                'user_liked': False
            }
        })

    return JsonResponse({'error': 'البيانات غير صحيحة'}, status=400)


@login_required
@require_POST
def delete_group_post(request, post_id):
    """حذف منشور من المجموعة"""
    post = get_object_or_404(GroupPost, id=post_id)
    group = post.group

    # التحقق من الصلاحيات
    can_delete = (
            request.user == post.author or
            request.user == group.creator or
            request.user in group.admins.all()
    )

    if not can_delete:
        return JsonResponse({'error': 'ليس لديك صلاحية حذف هذا المنشور'}, status=403)

    post.delete()
    return JsonResponse({'success': True})


# ============= POST INTERACTION VIEWS =============

@login_required
@require_POST
def toggle_like_post(request, post_id):
    """تبديل الإعجاب بالمنشور"""
    post = get_object_or_404(GroupPost, id=post_id)

    # التحقق من العضوية في المجموعة
    if request.user not in post.group.members.all():
        return JsonResponse({'error': 'يجب أن تكون عضواً في المجموعة'}, status=403)

    if request.user in post.likes.all():
        post.likes.remove(request.user)
        liked = False
    else:
        post.likes.add(request.user)
        liked = True

    return JsonResponse({
        'success': True,
        'liked': liked,
        'likes_count': post.likes.count()
    })


@login_required
@require_POST
def add_comment(request, post_id):
    """إضافة تعليق على المنشور"""
    post = get_object_or_404(GroupPost, id=post_id)

    # التحقق من العضوية في المجموعة
    if request.user not in post.group.members.all():
        return JsonResponse({'error': 'يجب أن تكون عضواً في المجموعة'}, status=403)

    content = request.POST.get('content', '').strip()
    if not content:
        return JsonResponse({'error': 'محتوى التعليق مطلوب'}, status=400)

    # Create the actual comment
    comment = GroupPostComment.objects.create(
        post=post,
        author=request.user,
        content=content
    )

    return JsonResponse({
        'success': True,
        'comment': {
            'id': comment.id,
            'author': comment.author.get_full_name() or comment.author.username,
            'content': comment.content,
            'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M')
        }
    })


@login_required
@require_http_methods(["GET"])
def get_post_comments(request, post_id):
    """جلب تعليقات المنشور"""
    post = get_object_or_404(GroupPost, id=post_id)

    # التحقق من الصلاحيات
    if post.group.privacy == 'private' and request.user not in post.group.members.all():
        return JsonResponse({'error': 'لا يمكنك عرض التعليقات'}, status=403)

    comments = post.comments.select_related('author').filter(parent=None)  # Only get top-level comments

    comments_data = []
    for comment in comments:
        comment_data = {
            'id': comment.id,
            'author': comment.author.get_full_name() or comment.author.username,
            'content': comment.content,
            'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
            'can_delete': request.user == comment.author or request.user in post.group.admins.all()
        }

        # Add replies if any
        replies = comment.replies.all()
        if replies:
            comment_data['replies'] = [{
                'id': reply.id,
                'author': reply.author.get_full_name() or reply.author.username,
                'content': reply.content,
                'created_at': reply.created_at.strftime('%Y-%m-%d %H:%M'),
                'can_delete': request.user == reply.author or request.user in post.group.admins.all()
            } for reply in replies]

        comments_data.append(comment_data)

    return JsonResponse({
        'success': True,
        'comments': comments_data,
        'count': len(comments_data)
    })


@login_required
@require_POST
def delete_comment(request, comment_id):
    """حذف تعليق"""
    comment = get_object_or_404(GroupPostComment, id=comment_id)

    # التحقق من الصلاحيات
    can_delete = (
            request.user == comment.author or
            request.user == comment.post.group.creator or
            request.user in comment.post.group.admins.all()
    )

    if not can_delete:
        return JsonResponse({'error': 'ليس لديك صلاحية حذف هذا التعليق'}, status=403)

    comment.delete()

    return JsonResponse({'success': True})


@login_required
@require_http_methods(["GET"])
def share_post(request, post_id):
    """مشاركة المنشور"""
    post = get_object_or_404(GroupPost, id=post_id)

    # التحقق من أن المجموعة عامة أو أن المستخدم عضو
    if post.group.privacy == 'private' and request.user not in post.group.members.all():
        return JsonResponse({'error': 'لا يمكن مشاركة منشورات المجموعات الخاصة'}, status=403)

    # Track the share
    GroupPostShare.objects.get_or_create(
        post=post,
        shared_by=request.user,
        platform='link'
    )

    # Build share URL
    share_url = request.build_absolute_uri(f'/groups/{post.group.id}/#post-{post.id}')

    return JsonResponse({
        'success': True,
        'share_url': share_url,
        'message': 'تم نسخ رابط المشاركة'
    })


# ============= SEARCH AND FILTER VIEWS =============

def trending_groups(request):
    """المجموعات الرائجة"""
    groups = Group.objects.filter(
        is_trending=True,
        privacy='public'
    ).annotate(
        member_count_annotated=Count('members'),
        post_count_annotated=Count('group_posts')
    ).select_related('creator')[:12]

    context = {
        'groups': groups,
    }

    return render(request, 'groups/trending.html', context)


def recommended_groups(request):
    """المجموعات الموصى بها"""
    if request.user.is_authenticated:
        # اقتراحات بناءً على اهتمامات المستخدم
        recommended = Group.objects.filter(
            privacy='public'
        ).exclude(
            members=request.user
        ).annotate(
            member_count_annotated=Count('members')
        ).order_by('-member_count_annotated')[:12]
    else:
        # المجموعات الأكثر شعبية للزوار
        recommended = Group.objects.filter(
            privacy='public'
        ).annotate(
            member_count_annotated=Count('members')
        ).order_by('-member_count_annotated')[:12]

    context = {
        'groups': recommended,
    }

    return render(request, 'groups/recommended.html', context)


@login_required
def my_groups(request):
    """مجموعاتي"""
    # المجموعات التي أنا عضو فيها
    joined_groups = request.user.joined_groups.annotate(
        member_count_annotated=Count('members'),
        post_count_annotated=Count('group_posts')
    ).select_related('creator')

    # المجموعات التي أنشأتها
    created_groups = request.user.created_groups.annotate(
        member_count_annotated=Count('members'),
        post_count_annotated=Count('group_posts')
    )

    # المجموعات التي أديرها
    admin_groups = request.user.admin_groups.annotate(
        member_count_annotated=Count('members'),
        post_count_annotated=Count('group_posts')
    ).select_related('creator')

    context = {
        'joined_groups': joined_groups,
        'created_groups': created_groups,
        'admin_groups': admin_groups,
    }

    return render(request, 'groups/my_groups.html', context)


def search_groups(request):
    """البحث في المجموعات"""
    form = GroupSearchForm(request.GET)
    results = []

    if form.is_valid():
        query = form.cleaned_data.get('query')
        privacy = form.cleaned_data.get('privacy')
        sort_by = form.cleaned_data.get('sort_by')

        # البناء على الاستعلام
        groups = Group.objects.all()

        if query:
            groups = groups.filter(
                Q(name__icontains=query) |
                Q(description__icontains=query)
            )

        if privacy:
            groups = groups.filter(privacy=privacy)

        # إضافة التعليقات التوضيحية للترتيب
        if sort_by:
            if sort_by == '-member_count':
                groups = groups.annotate(member_count_annotated=Count('members'))
                sort_by = '-member_count_annotated'
            elif sort_by == '-post_count':
                groups = groups.annotate(post_count_annotated=Count('group_posts'))
                sort_by = '-post_count_annotated'

            groups = groups.order_by(sort_by)
        else:
            # Default ordering if sort_by is empty or None
            groups = groups.order_by('-created_at')

        # Add annotations for display
        groups = groups.annotate(
            member_count_annotated=Count('members', distinct=True),
            post_count_annotated=Count('group_posts', distinct=True)
        ).select_related('creator')

        results = groups[:20]
    else:
        # If form is not valid or no search performed, show recent groups
        results = Group.objects.filter(
            privacy='public'
        ).annotate(
            member_count_annotated=Count('members', distinct=True),
            post_count_annotated=Count('group_posts', distinct=True)
        ).select_related('creator').order_by('-created_at')[:20]

    context = {
        'form': form,
        'results': results,
    }

    return render(request, 'groups/search.html', context)