# apps/social/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q, Count
from datetime import timedelta
from .models import Post, Comment, Story, PostTag
from .forms import PostForm, CommentForm, StoryForm
import json


@login_required
def feed_view(request):
    """الصفحة الرئيسية - الخط الزمني"""
    # جلب المنشورات من المستخدمين المتابَعين والمستخدم الحالي
    # نستخدم المستخدم الحالي فقط الآن (يمكن إضافة نظام المتابعة لاحقاً)
    posts = Post.objects.filter(
        author=request.user
    ).select_related('author').prefetch_related(
        'tags', 'likes', 'comments__author'
    ).order_by('-created_at')

    # يمكنك إضافة منشورات من مستخدمين آخرين
    all_posts = Post.objects.all().select_related('author').prefetch_related(
        'tags', 'likes', 'comments__author'
    ).order_by('-created_at')

    # التصفح
    paginator = Paginator(all_posts, 10)
    page = request.GET.get('page')
    posts = paginator.get_page(page)

    # القصص غير المنتهية
    stories = Story.objects.filter(
        expires_at__gt=timezone.now()
    ).exclude(viewers=request.user).select_related('user').order_by('-created_at')[:10]

    # اقتراحات المتابعة - جميع المستخدمين ما عدا المستخدم الحالي
    from django.contrib.auth import get_user_model
    User = get_user_model()
    suggested_users = User.objects.exclude(
        id=request.user.id
    ).order_by('?')[:5]

    # الوسوم الرائجة - استخدام Count بدلاً من usage_count
    trending_tags = PostTag.objects.annotate(
        posts_count=Count('posts')
    ).order_by('-posts_count')[:10]

    context = {
        'posts': posts,
        'stories': stories,
        'suggested_users': suggested_users,
        'trending_tags': trending_tags,
    }

    # استخدم القالب المبسط إذا لم يكن هناك نموذج profile
    template_name = 'social/feed.html'  # يمكن تغييره إلى feed.html عند إضافة Profile
    return render(request, template_name, context)


@login_required
def create_post(request):
    """إنشاء منشور جديد"""
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            form.save_m2m()  # حفظ العلاقات ManyToMany

            messages.success(request, 'تم نشر المنشور بنجاح')
            return redirect('social:feed')
    else:
        form = PostForm()

    return render(request, 'social/post_create.html', {'form': form})


def post_detail(request, post_id):
    """عرض تفاصيل المنشور"""
    post = get_object_or_404(
        Post.objects.select_related('author').prefetch_related(
            'tags', 'likes', 'comments__author'
        ),
        id=post_id
    )

    # نموذج التعليق
    comment_form = CommentForm()

    context = {
        'post': post,
        'comment_form': comment_form,
        'is_liked': request.user in post.likes.all() if request.user.is_authenticated else False
    }

    return render(request, 'social/post_detail.html', context)


@login_required
def edit_post(request, post_id):
    """تعديل المنشور"""
    post = get_object_or_404(Post, id=post_id, author=request.user)

    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, 'تم تحديث المنشور بنجاح')
            return redirect('social:post_detail', post_id=post_id)
    else:
        form = PostForm(instance=post)

    return render(request, 'social/post_edit.html', {'form': form, 'post': post})


@login_required
def delete_post(request, post_id):
    """حذف المنشور"""
    post = get_object_or_404(Post, id=post_id, author=request.user)
    post.delete()
    messages.success(request, 'تم حذف المنشور')
    return redirect('social:feed')


@login_required
def like_post(request, post_id):
    """الإعجاب بالمنشور"""
    if request.method == 'POST':
        post = get_object_or_404(Post, id=post_id)

        if request.user in post.likes.all():
            post.likes.remove(request.user)
            liked = False
        else:
            post.likes.add(request.user)
            liked = True

        return JsonResponse({
            'liked': liked,
            'likes_count': post.likes_count
        })

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def share_post(request, post_id):
    """مشاركة المنشور"""
    if request.method == 'POST':
        post = get_object_or_404(Post, id=post_id)

        # إنشاء منشور جديد كمشاركة
        shared_post = Post.objects.create(
            author=request.user,
            content=f"شارك منشور @{post.author.username}\n\n{post.content[:200]}..."
        )

        return JsonResponse({'shared': True})

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def add_comment(request, post_id):
    """إضافة تعليق"""
    if request.method == 'POST':
        post = get_object_or_404(Post, id=post_id)

        # التعامل مع AJAX
        if request.headers.get('Content-Type') == 'application/json':
            data = json.loads(request.body)
            content = data.get('content', '').strip()

            if content:
                comment = Comment.objects.create(
                    post=post,
                    author=request.user,
                    content=content
                )
                return JsonResponse({
                    'success': True,
                    'comment_id': comment.id,
                    'author': comment.author.get_full_name() or comment.author.username,
                    'content': comment.content,
                    'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M')
                })

        # التعامل مع النموذج العادي
        else:
            form = CommentForm(request.POST)
            if form.is_valid():
                comment = form.save(commit=False)
                comment.post = post
                comment.author = request.user
                comment.save()
                messages.success(request, 'تم إضافة التعليق')
                return redirect('social:post_detail', post_id=post_id)

    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
def like_comment(request, comment_id):
    """الإعجاب بالتعليق"""
    if request.method == 'POST':
        comment = get_object_or_404(Comment, id=comment_id)

        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
            liked = False
        else:
            comment.likes.add(request.user)
            liked = True

        return JsonResponse({
            'liked': liked,
            'likes_count': comment.likes.count()
        })

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def delete_comment(request, comment_id):
    """حذف التعليق"""
    comment = get_object_or_404(Comment, id=comment_id)

    # التحقق من الصلاحية
    if comment.author == request.user or comment.post.author == request.user:
        post_id = comment.post.id
        comment.delete()

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'deleted': True})

        messages.success(request, 'تم حذف التعليق')
        return redirect('social:post_detail', post_id=post_id)

    return JsonResponse({'error': 'Unauthorized'}, status=403)


@login_required
def create_story(request):
    """إنشاء قصة"""
    if request.method == 'POST':
        form = StoryForm(request.POST, request.FILES)
        if form.is_valid():
            story = form.save(commit=False)
            story.user = request.user
            story.expires_at = timezone.now() + timedelta(hours=24)
            story.save()

            messages.success(request, 'تم نشر القصة بنجاح')
            return redirect('social:stories_list')
    else:
        form = StoryForm()

    return render(request, 'social/story_create.html', {'form': form})


def view_story(request, story_id):
    """عرض القصة"""
    story = get_object_or_404(Story, id=story_id)

    # التحقق من انتهاء الصلاحية
    if story.is_expired:
        messages.error(request, 'انتهت صلاحية هذه القصة')
        return redirect('social:stories_list')

    # إضافة المشاهد
    if request.user.is_authenticated and request.user != story.user:
        story.viewers.add(request.user)

    # القصص التالية والسابقة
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

    context = {
        'story': story,
        'next_story': next_story,
        'previous_story': previous_story
    }

    return render(request, 'social/story_view.html', context)


def stories_list(request):
    """قائمة القصص"""
    # القصص النشطة
    active_stories = Story.objects.filter(
        expires_at__gt=timezone.now()
    ).select_related('user').order_by('-created_at')

    # تجميع القصص حسب المستخدم
    users_with_stories = {}
    for story in active_stories:
        if story.user not in users_with_stories:
            users_with_stories[story.user] = []
        users_with_stories[story.user].append(story)

    context = {
        'users_with_stories': users_with_stories
    }

    return render(request, 'social/stories.html', context)


def explore(request):
    """استكشاف المحتوى"""
    # البحث عن الوسوم
    tag_query = request.GET.get('tag', '')
    search_query = request.GET.get('q', '')

    posts = Post.objects.select_related('author').prefetch_related(
        'tags', 'likes', 'comments'
    )

    if tag_query:
        posts = posts.filter(tags__slug=tag_query)

    if search_query:
        posts = posts.filter(
            Q(content__icontains=search_query) |
            Q(author__username__icontains=search_query) |
            Q(tags__name__icontains=search_query)
        ).distinct()

    # المنشورات الشائعة
    if not tag_query and not search_query:
        posts = posts.annotate(
            popularity=Count('likes') + Count('comments')
        ).order_by('-popularity', '-created_at')
    else:
        posts = posts.order_by('-created_at')

    # التصفح
    paginator = Paginator(posts, 20)
    page = request.GET.get('page')
    posts = paginator.get_page(page)

    # الوسوم الشائعة
    popular_tags = PostTag.objects.annotate(
        posts_count=Count('posts')
    ).order_by('-posts_count')[:20]

    context = {
        'posts': posts,
        'popular_tags': popular_tags,
        'current_tag': tag_query,
        'search_query': search_query
    }

    return render(request, 'social/explore.html', context)


def trending(request):
    """المحتوى الرائج"""
    # الفترة الزمنية (آخر 7 أيام)
    time_threshold = timezone.now() - timedelta(days=7)

    # المنشورات الرائجة
    trending_posts = Post.objects.filter(
        created_at__gte=time_threshold
    ).annotate(
        engagement=Count('likes') + Count('comments') * 2  # التعليقات لها وزن أكبر
    ).order_by('-engagement')[:20]

    # الوسوم الرائجة
    trending_tags = PostTag.objects.filter(
        posts__created_at__gte=time_threshold
    ).annotate(
        usage_count=Count('posts')
    ).order_by('-usage_count')[:15]

    # المستخدمون الأكثر نشاطاً
    from django.contrib.auth import get_user_model
    User = get_user_model()

    active_users = User.objects.filter(
        posts__created_at__gte=time_threshold
    ).annotate(
        activity_score=Count('posts') + Count('posts__likes') + Count('posts__comments')
    ).order_by('-activity_score')[:10]

    context = {
        'trending_posts': trending_posts,
        'trending_tags': trending_tags,
        'active_users': active_users,
        'time_period': '7 أيام'
    }

    return render(request, 'social/trending.html', context)