# apps/ideas/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Count, Avg, F
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from django.utils import timezone
from datetime import timedelta

from .models import Idea, IdeaCategory, IdeaComment, IdeaTag, ManualEvaluation
from .forms import (
    IdeaForm, IdeaCommentForm, IdeaFilterForm,
    IdeaEvaluationForm, IPRegistrationForm
)
from .prompts import get_ai_evaluation, get_ai_suggestions


def ideas_list(request):
    """قائمة الأفكار مع الفلترة والترتيب"""
    form = IdeaFilterForm(request.GET)
    ideas = Idea.objects.select_related('submitter', 'category').prefetch_related('tags', 'upvotes', 'downvotes')

    # تطبيق الفلاتر
    if form.is_valid():
        # البحث
        search = form.cleaned_data.get('search')
        if search:
            ideas = ideas.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(tags__name__icontains=search)
            ).distinct()

        # الفئة
        category = form.cleaned_data.get('category')
        if category:
            ideas = ideas.filter(category=category)

        # النوع
        idea_type = form.cleaned_data.get('idea_type')
        if idea_type:
            ideas = ideas.filter(idea_type=idea_type)

        # الحالة
        status = form.cleaned_data.get('status')
        if status:
            ideas = ideas.filter(status=status)

        # الترتيب
        sort_by = form.cleaned_data.get('sort_by')
        if not sort_by:  # Handle empty string or None
            sort_by = '-created_at'

        if sort_by == '-vote_score':
            ideas = ideas.annotate(
                vote_score=Count('upvotes') - Count('downvotes')
            ).order_by('-vote_score')
        else:
            ideas = ideas.order_by(sort_by)

    # Pagination
    paginator = Paginator(ideas, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # إحصائيات
    stats = {
        'total_ideas': Idea.objects.count(),
        'approved_ideas': Idea.objects.filter(status='approved').count(),
        'ideas_this_month': Idea.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=30)
        ).count(),
        'top_categories': IdeaCategory.objects.annotate(
            idea_count=Count('ideas')
        ).order_by('-idea_count')[:5]
    }

    context = {
        'page_obj': page_obj,
        'form': form,
        'stats': stats,
        'categories': IdeaCategory.objects.all(),
    }

    return render(request, 'ideas/idea_list.html', context)


@login_required
def submit_idea(request):
    """تقديم فكرة جديدة"""
    if request.method == 'POST':
        form = IdeaForm(request.POST, request.FILES)
        if form.is_valid():
            idea = form.save(commit=False)
            idea.submitter = request.user
            idea.status = 'submitted'
            # Set default value for ai_score if it's null
            if idea.ai_score is None:
                idea.ai_score = 0  # or set to None if the field allows null
            idea.save()
            form.save_m2m()  # حفظ العلاقات M2M

            # محاولة الحصول على تقييم AI
            try:
                ai_result = get_ai_evaluation(idea)
                idea.ai_score = ai_result.get('score', 0)
                idea.ai_feedback = ai_result.get('feedback', '')
                idea.save()
            except Exception as e:
                print(f"AI evaluation failed: {e}")
                # في حالة فشل AI، تابع بدون تقييم

            messages.success(request, 'تم تقديم فكرتك بنجاح! سيتم مراجعتها قريباً.')
            return redirect('ideas:detail', idea_id=idea.id)
        else:
            messages.error(request, 'يرجى تصحيح الأخطاء أدناه.')
    else:
        form = IdeaForm()

    # اقتراحات ذكية بناءً على أفكار المستخدم السابقة
    user_ideas = request.user.submitted_ideas.all()[:5]
    suggested_tags = IdeaTag.objects.filter(
        ideas__submitter=request.user
    ).distinct()[:10]

    context = {
        'form': form,
        'suggested_tags': suggested_tags,
        'user_ideas': user_ideas,
    }

    return render(request, 'ideas/idea_submit.html', context)


def idea_detail(request, idea_id):
    """عرض تفاصيل الفكرة"""
    idea = get_object_or_404(
        Idea.objects.select_related('submitter', 'category')
        .prefetch_related('tags', 'comments', 'upvotes', 'downvotes', 'contributors'),
        id=idea_id
    )

    # التحقق من التصويت السابق
    user_vote = None
    if request.user.is_authenticated:
        if request.user in idea.upvotes.all():
            user_vote = 'up'
        elif request.user in idea.downvotes.all():
            user_vote = 'down'

    # التعليقات مع الصفحات
    comments = idea.comments.select_related('author').order_by('-created_at')
    paginator = Paginator(comments, 10)
    page_number = request.GET.get('page')
    comments_page = paginator.get_page(page_number)

    # أفكار مشابهة
    similar_ideas = Idea.objects.filter(
        Q(category=idea.category) | Q(tags__in=idea.tags.all())
    ).exclude(id=idea.id).distinct()[:5]

    # نموذج التعليق
    comment_form = IdeaCommentForm()



    idea_json = json.dumps({
        'id': idea.id,
        'title': idea.title,
        'description': idea.description,
        'problem_statement': idea.problem_statement,
        'proposed_solution': idea.proposed_solution,
        'expected_impact': idea.expected_impact,
    })
    context = {
        'idea': idea,
        'user_vote': user_vote,
        'comments_page': comments_page,
        'similar_ideas': similar_ideas,
        'comment_form': comment_form,
        'can_edit': request.user == idea.submitter or request.user.is_staff,
        'can_evaluate': request.user.is_staff or request.user.groups.filter(name='evaluators').exists(),
        'idea_json': idea_json,
    }


    return render(request, 'ideas/idea_detail.html', context)


@login_required
def edit_idea(request, idea_id):
    """تعديل الفكرة"""
    idea = get_object_or_404(Idea, id=idea_id)

    # التحقق من الصلاحيات
    if request.user != idea.submitter and not request.user.is_staff:
        messages.error(request, 'ليس لديك صلاحية تعديل هذه الفكرة.')
        return redirect('ideas:detail', idea_id=idea_id)

    # منع التعديل إذا كانت الفكرة معتمدة
    if idea.status in ['approved', 'in_progress', 'completed']:
        messages.warning(request, 'لا يمكن تعديل الفكرة في هذه المرحلة.')
        return redirect('ideas:detail', idea_id=idea_id)

    if request.method == 'POST':
        form = IdeaForm(request.POST, request.FILES, instance=idea)
        if form.is_valid():
            form.save()
            messages.success(request, 'تم تحديث الفكرة بنجاح.')
            return redirect('ideas:detail', idea_id=idea_id)
    else:
        form = IdeaForm(instance=idea)

    context = {
        'form': form,
        'idea': idea,
    }

    return render(request, 'ideas/idea_edit.html', context)


@login_required
@require_POST
def delete_idea(request, idea_id):
    """حذف الفكرة"""
    idea = get_object_or_404(Idea, id=idea_id)

    # التحقق من الصلاحيات
    if request.user != idea.submitter and not request.user.is_staff:
        return JsonResponse({'error': 'غير مصرح'}, status=403)

    # منع الحذف إذا كانت الفكرة معتمدة أو قيد التنفيذ
    if idea.status in ['approved', 'in_progress', 'completed']:
        return JsonResponse({'error': 'لا يمكن حذف الفكرة في هذه المرحلة'}, status=400)

    idea.delete()
    messages.success(request, 'تم حذف الفكرة بنجاح.')
    return redirect('ideas:list')


@login_required
@require_POST
def vote_idea(request, idea_id):
    """التصويت على الفكرة"""
    idea = get_object_or_404(Idea, id=idea_id)
    vote_type = request.POST.get('vote_type', 'up')

    # منع التصويت على الأفكار الخاصة
    if request.user == idea.submitter:
        return JsonResponse({'error': 'لا يمكنك التصويت على فكرتك'}, status=400)

    # إزالة التصويت السابق
    idea.upvotes.remove(request.user)
    idea.downvotes.remove(request.user)

    # إضافة التصويت الجديد
    if vote_type == 'up':
        idea.upvotes.add(request.user)
        action = 'upvoted'
    elif vote_type == 'down':
        idea.downvotes.add(request.user)
        action = 'downvoted'
    else:
        action = 'removed'

    # حساب النقاط
    vote_score = idea.upvotes.count() - idea.downvotes.count()

    return JsonResponse({
        'success': True,
        'action': action,
        'vote_score': vote_score,
        'upvotes': idea.upvotes.count(),
        'downvotes': idea.downvotes.count(),
    })


@login_required
@require_POST
def add_comment(request, idea_id):
    """إضافة تعليق على الفكرة"""
    idea = get_object_or_404(Idea, id=idea_id)

    # التحقق من وجود محتوى التعليق
    content = request.POST.get('content', '').strip()
    if not content:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'محتوى التعليق مطلوب'}, status=400)
        messages.error(request, 'يرجى كتابة تعليق')
        return redirect('ideas:detail', idea_id=idea_id)

    # إنشاء التعليق
    comment = IdeaComment.objects.create(
        idea=idea,
        author=request.user,
        content=content
    )

    # إرسال إشعار لصاحب الفكرة
    if idea.submitter != request.user:
        # TODO: إرسال إشعار
        pass

    # إذا كان الطلب AJAX، أرجع JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'comment': {
                'id': comment.id,
                'author': comment.author.username,
                'content': comment.content,
                'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M')
            }
        })

    # وإلا أعد التوجيه للصفحة
    messages.success(request, 'تم إضافة تعليقك بنجاح.')
    return redirect('ideas:detail', idea_id=idea_id)


@login_required
def evaluate_idea(request, idea_id):
    """تقييم الفكرة (للمقيّمين) - عرض نتائج AI والسماح بالتقييم اليدوي"""
    idea = get_object_or_404(Idea, id=idea_id)

    # التحقق من الصلاحيات
    if not (request.user.is_staff or request.user.groups.filter(name='evaluators').exists()):
        messages.error(request, 'ليس لديك صلاحية تقييم الأفكار.')
        return redirect('ideas:detail', idea_id=idea_id)

    # الحصول على آخر تقييم AI إن وجد
    latest_ai_evaluation = idea.ai_evaluations.first()
    ai_detailed_results = None

    if latest_ai_evaluation and latest_ai_evaluation.detailed_results:
        try:
            ai_detailed_results = json.loads(latest_ai_evaluation.detailed_results)
        except:
            ai_detailed_results = {}

    if request.method == 'POST':
        try:
            # إنشاء تقييم يدوي جديد
            manual_eval = ManualEvaluation()
            manual_eval.idea = idea
            manual_eval.evaluator = request.user

            # حفظ مرجع تقييم AI إن وجد
            if latest_ai_evaluation:
                manual_eval.ai_evaluation_reference = latest_ai_evaluation

            # نتائج الأثر المتوقع
            manual_eval.impact_vision_score = float(request.POST.get('impact_vision', 70))
            manual_eval.impact_goals_score = float(request.POST.get('impact_goals', 70))
            manual_eval.impact_challenges_score = float(request.POST.get('impact_challenges', 70))
            manual_eval.impact_feedback = request.POST.get('impact_feedback', '')

            # نتائج القابلية والنطاق
            manual_eval.feasibility_resources_score = float(request.POST.get('feasibility_resources', 70))
            manual_eval.feasibility_scalability_score = float(request.POST.get('feasibility_scalability', 70))
            manual_eval.feasibility_speed_score = float(request.POST.get('feasibility_speed', 70))
            manual_eval.feasibility_feedback = request.POST.get('feasibility_feedback', '')

            # نتائج الابتكار
            manual_eval.innovation_novelty_score = float(request.POST.get('innovation_novelty', 70))
            manual_eval.innovation_sustainability_score = float(request.POST.get('innovation_sustainability', 70))
            manual_eval.innovation_transformation_score = float(request.POST.get('innovation_transformation', 70))
            manual_eval.innovation_feedback = request.POST.get('innovation_feedback', '')

            # القرار والملاحظات العامة
            manual_eval.status = request.POST.get('status', 'under_review')
            manual_eval.overall_feedback = request.POST.get('overall_feedback', '')
            manual_eval.evaluation_type = 'final'

            # حفظ التقييم (سيتم حساب النتائج تلقائياً)
            manual_eval.save()

            # تحديث حالة الفكرة
            idea.status = manual_eval.status

            # تحديث نتيجة الفكرة بناءً على التقييم اليدوي
            idea.ai_score = manual_eval.total_score
            idea.ai_feedback = manual_eval.overall_feedback
            idea.save()

            # إرسال إشعار لصاحب الفكرة
            # TODO: إرسال إشعار عبر البريد الإلكتروني أو نظام الإشعارات

            messages.success(
                request,
                f'تم حفظ التقييم النهائي بنجاح. النتيجة: {manual_eval.total_score:.1f}%'
            )

            # إضافة رسالة إضافية بناءً على الحالة
            if manual_eval.status == 'approved':
                messages.success(request, 'تمت الموافقة على الفكرة وسيتم إشعار صاحبها.')
            elif manual_eval.status == 'rejected':
                messages.warning(request, 'تم رفض الفكرة وسيتم إشعار صاحبها بالأسباب.')

            return redirect('ideas:manual_evaluation_result', idea_id=idea_id, evaluation_id=manual_eval.id)

        except Exception as e:
            messages.error(request, f'حدث خطأ في حفظ التقييم: {str(e)}')
            return redirect('ideas:evaluate', idea_id=idea_id)

    # إعداد النموذج للعرض
    form_initial = {
        'status': idea.status,
        'feedback': idea.ai_feedback,
    }

    # إذا كان هناك تقييم يدوي سابق، استخدم قيمه كقيم افتراضية
    previous_manual_eval = idea.manual_evaluations.filter(evaluator=request.user).first()
    if previous_manual_eval:
        form_initial.update({
            'impact_feedback': previous_manual_eval.impact_feedback,
            'feasibility_feedback': previous_manual_eval.feasibility_feedback,
            'innovation_feedback': previous_manual_eval.innovation_feedback,
            'overall_feedback': previous_manual_eval.overall_feedback,
        })

    form = IdeaEvaluationForm(initial=form_initial)

    context = {
        'form': form,
        'idea': idea,
        'latest_ai_evaluation': latest_ai_evaluation,
        'ai_detailed_results': ai_detailed_results,
        'previous_manual_eval': previous_manual_eval,
    }

    return render(request, 'ideas/idea_evaluate.html', context)


@login_required
def manual_evaluation_result(request, idea_id, evaluation_id):
    """عرض نتائج التقييم اليدوي"""
    idea = get_object_or_404(Idea, id=idea_id)
    evaluation = get_object_or_404(ManualEvaluation, id=evaluation_id, idea=idea)

    # الحصول على المقارنة مع AI إن وجدت
    comparison = evaluation.get_comparison_with_ai()

    context = {
        'idea': idea,
        'evaluation': evaluation,
        'comparison': comparison,
        'ai_evaluation': evaluation.ai_evaluation_reference,
    }

    return render(request, 'ideas/manual_evaluation_result.html', context)


@login_required
def evaluation_history(request, idea_id):
    """عرض تاريخ جميع التقييمات (AI واليدوية) للفكرة"""
    idea = get_object_or_404(Idea, id=idea_id)

    # الحصول على جميع التقييمات
    ai_evaluations = idea.ai_evaluations.all()
    manual_evaluations = idea.manual_evaluations.all()

    # دمج وترتيب التقييمات حسب التاريخ
    all_evaluations = []

    for eval in ai_evaluations:
        all_evaluations.append({
            'type': 'ai',
            'evaluation': eval,
            'date': eval.created_at,
            'score': eval.total_score,
            'evaluator': eval.evaluator,
        })

    for eval in manual_evaluations:
        all_evaluations.append({
            'type': 'manual',
            'evaluation': eval,
            'date': eval.created_at,
            'score': eval.total_score,
            'evaluator': eval.evaluator,
        })

    # ترتيب حسب التاريخ
    all_evaluations.sort(key=lambda x: x['date'], reverse=True)

    context = {
        'idea': idea,
        'all_evaluations': all_evaluations,
        'ai_count': ai_evaluations.count(),
        'manual_count': manual_evaluations.count(),
    }

    return render(request, 'ideas/evaluation_history.html', context)

@login_required
@require_POST
def approve_idea(request, idea_id):
    """الموافقة على الفكرة"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'غير مصرح'}, status=403)

    idea = get_object_or_404(Idea, id=idea_id)
    idea.status = 'approved'
    idea.save()

    # إرسال إشعار لصاحب الفكرة
    # TODO: إرسال إشعار

    messages.success(request, 'تمت الموافقة على الفكرة.')
    return JsonResponse({'success': True, 'status': 'approved'})


@login_required
@require_POST
def reject_idea(request, idea_id):
    """رفض الفكرة"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'غير مصرح'}, status=403)

    idea = get_object_or_404(Idea, id=idea_id)
    idea.status = 'rejected'
    idea.save()

    # إرسال إشعار لصاحب الفكرة
    # TODO: إرسال إشعار

    messages.warning(request, 'تم رفض الفكرة.')
    return JsonResponse({'success': True, 'status': 'rejected'})


@login_required
def register_ip(request, idea_id):
    """تسجيل الملكية الفكرية"""
    idea = get_object_or_404(Idea, id=idea_id)

    # التحقق من الصلاحيات
    if not (request.user == idea.submitter or request.user.is_staff):
        messages.error(request, 'ليس لديك صلاحية لتسجيل الملكية الفكرية.')
        return redirect('ideas:detail', idea_id=idea_id)

    # التحقق من حالة الفكرة
    if idea.status != 'approved':
        messages.warning(request, 'يجب أن تكون الفكرة معتمدة لتسجيل الملكية الفكرية.')
        return redirect('ideas:detail', idea_id=idea_id)

    if request.method == 'POST':
        form = IPRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            idea.is_intellectual_property = True
            idea.ip_registration_date = form.cleaned_data['registration_date']
            idea.save()

            # TODO: حفظ تفاصيل التسجيل في نموذج منفصل

            messages.success(request, 'تم تسجيل الملكية الفكرية بنجاح.')
            return redirect('ideas:detail', idea_id=idea_id)
    else:
        form = IPRegistrationForm(initial={
            'registration_date': timezone.now().date()
        })

    context = {
        'form': form,
        'idea': idea,
    }

    return render(request, 'ideas/ip_register.html', context)


def categories_list(request):
    """قائمة فئات الأفكار"""
    categories = IdeaCategory.objects.annotate(
        idea_count=Count('ideas'),
        avg_score=Avg('ideas__ai_score')
    ).order_by('-idea_count')

    context = {
        'categories': categories,
    }

    return render(request, 'ideas/category_list.html', context)


def category_ideas(request, category_id):
    """أفكار فئة معينة"""
    category = get_object_or_404(IdeaCategory, id=category_id)
    ideas = category.ideas.select_related('submitter').prefetch_related('tags')

    # فلترة وترتيب
    sort_by = request.GET.get('sort', '-created_at')
    if sort_by == 'popular':
        ideas = ideas.annotate(
            vote_score=Count('upvotes') - Count('downvotes')
        ).order_by('-vote_score')
    else:
        ideas = ideas.order_by(sort_by)

    # Pagination
    paginator = Paginator(ideas, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'category': category,
        'page_obj': page_obj,
        'total_ideas': ideas.count(),
    }

    return render(request, 'ideas/category_ideas.html', context)


@login_required
def my_ideas(request):
    """أفكار المستخدم"""
    ideas = request.user.submitted_ideas.select_related('category').prefetch_related('tags')

    # إحصائيات
    stats = {
        'total': ideas.count(),
        'draft': ideas.filter(status='draft').count(),
        'submitted': ideas.filter(status='submitted').count(),
        'approved': ideas.filter(status='approved').count(),
        'rejected': ideas.filter(status='rejected').count(),
        'in_progress': ideas.filter(status='in_progress').count(),
        'completed': ideas.filter(status='completed').count(),
    }

    # فلترة حسب الحالة
    status_filter = request.GET.get('status')
    if status_filter:
        ideas = ideas.filter(status=status_filter)

    # Pagination
    paginator = Paginator(ideas, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'stats': stats,
        'current_status': status_filter,
    }

    return render(request, 'ideas/my_ideas.html', context)


def trending_ideas(request):
    """الأفكار الرائجة"""
    # أفكار هذا الأسبوع مع أعلى تصويت
    week_ago = timezone.now() - timedelta(days=7)

    trending = Idea.objects.filter(
        created_at__gte=week_ago
    ).annotate(
        vote_score=Count('upvotes') - Count('downvotes'),
        comment_count=Count('comments')
    ).order_by('-vote_score', '-comment_count')[:20]

    # أفضل الأفكار على الإطلاق
    top_ideas = Idea.objects.annotate(
        vote_score=Count('upvotes') - Count('downvotes')
    ).order_by('-vote_score')[:10]

    # الأكثر تعليقاً
    most_discussed = Idea.objects.annotate(
        comment_count=Count('comments')
    ).order_by('-comment_count')[:10]

    context = {
        'trending': trending,
        'top_ideas': top_ideas,
        'most_discussed': most_discussed,
    }

    return render(request, 'ideas/trending.html', context)


def search_ideas(request):
    """البحث المتقدم في الأفكار"""
    query = request.GET.get('q', '')
    results = []

    if query:
        results = Idea.objects.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(problem_statement__icontains=query) |
            Q(proposed_solution__icontains=query) |
            Q(tags__name__icontains=query) |
            Q(submitter__username__icontains=query) |
            Q(submitter__first_name__icontains=query) |
            Q(submitter__last_name__icontains=query)
        ).distinct()

        # ترتيب حسب الصلة
        results = results.annotate(
            relevance=Count('title__icontains') + Count('description__icontains')
        ).order_by('-relevance', '-created_at')

    # Pagination
    paginator = Paginator(results, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # اقتراحات البحث الشائعة
    popular_searches = IdeaTag.objects.annotate(
        usage_count=Count('ideas')
    ).order_by('-usage_count')[:10]

    context = {
        'query': query,
        'page_obj': page_obj,
        'result_count': results.count() if query else 0,
        'popular_searches': popular_searches,
    }

    return render(request, 'ideas/search.html', context)


@login_required
def ai_suggestions(request):
    """اقتراحات الذكاء الاصطناعي"""
    user_ideas = request.user.submitted_ideas.all()
    user_interests = set()

    # جمع اهتمامات المستخدم من أفكاره
    for idea in user_ideas:
        if idea.category:
            user_interests.add(idea.category.name)
        for tag in idea.tags.all():
            user_interests.add(tag.name)

    # الحصول على اقتراحات AI
    suggestions = []
    try:
        suggestions = get_ai_suggestions(list(user_interests))
    except:
        # في حالة فشل AI، استخدم اقتراحات بسيطة
        suggestions = [
            {
                'title': 'منصة تعليمية تفاعلية',
                'description': 'تطوير منصة تعليمية تستخدم الواقع المعزز',
                'category': 'تعليم',
                'confidence': 85
            },
            {
                'title': 'نظام إدارة النفايات الذكي',
                'description': 'استخدام IoT لتحسين جمع وإدارة النفايات',
                'category': 'بيئة',
                'confidence': 78
            },
        ]

    # أفكار مشابهة لأفكار المستخدم
    similar_ideas = Idea.objects.exclude(
        submitter=request.user
    ).filter(
        Q(category__in=[idea.category for idea in user_ideas if idea.category]) |
        Q(tags__in=[tag for idea in user_ideas for tag in idea.tags.all()])
    ).distinct()[:10]

    context = {
        'suggestions': suggestions,
        'similar_ideas': similar_ideas,
        'user_interests': user_interests,
    }

    return render(request, 'ideas/ai_suggestions.html', context)


import json
from django.shortcuts import get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import logging

from .models import Idea, IdeaAIEvaluation
from .ai_evaluation_service import AIEvaluationService

logger = logging.getLogger(__name__)



@login_required
@require_POST
def save_ai_evaluation(request, idea_id):
    """حفظ نتائج التقييم"""

    try:
        idea = get_object_or_404(Idea, id=idea_id)
        results = json.loads(request.body)

        # حفظ أو تحديث التقييم
        evaluation, created = IdeaAIEvaluation.objects.update_or_create(
            idea=idea,
            evaluator=request.user,
            defaults={
                'total_score': results['totalScore'],
                'impact_score': results['impact']['score'],
                'feasibility_score': results['feasibility']['score'],
                'innovation_score': results['innovation']['score'],
                'detailed_results': json.dumps(results)
            }
        )

        return JsonResponse({
            'success': True,
            'message': 'تم حفظ التقييم بنجاح'
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


@login_required
def export_evaluation_pdf(request, idea_id):
    """تصدير نتائج التقييم كـ PDF"""

    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from io import BytesIO
        import os

        # الحصول على البيانات
        idea = get_object_or_404(Idea, id=idea_id)
        results = json.loads(request.body) if request.body else {}

        # إعداد PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []

        # إعداد الأنماط
        styles = getSampleStyleSheet()

        # محاولة تحميل خط عربي
        try:
            font_path = os.path.join(settings.STATIC_ROOT, 'fonts', 'NotoSansArabic-Regular.ttf')
            if os.path.exists(font_path):
                pdfmetrics.registerFont(TTFont('Arabic', font_path))
                arabic_style = ParagraphStyle(
                    'Arabic',
                    parent=styles['Normal'],
                    fontName='Arabic',
                    fontSize=12,
                    alignment=1,  # Right alignment for Arabic
                    direction='RTL'
                )
            else:
                arabic_style = styles['Normal']
        except:
            arabic_style = styles['Normal']

        # العنوان
        title = Paragraph(f"<b>تقرير تقييم الفكرة</b>", styles['Title'])
        elements.append(title)
        elements.append(Spacer(1, 0.5 * inch))

        # معلومات الفكرة
        idea_info = [
            ['عنوان الفكرة:', idea.title],
            ['المقدم:', idea.submitter.get_full_name() or idea.submitter.username],
            ['التاريخ:', idea.created_at.strftime('%Y-%m-%d')],
            ['النتيجة الإجمالية:', f"{results.get('totalScore', 0)}%"]
        ]

        info_table = Table(idea_info, colWidths=[2 * inch, 4 * inch])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.beige),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))

        elements.append(info_table)
        elements.append(Spacer(1, 0.3 * inch))

        # نتائج المعايير الرئيسية
        criteria_data = [
            ['المعيار', 'الوزن', 'النتيجة'],
            ['الأثر المتوقع', f"{results.get('impact', {}).get('weight', 0)}%",
             f"{results.get('impact', {}).get('score', 0):.1f}%"],
            ['القابلية والنطاق', f"{results.get('feasibility', {}).get('weight', 0)}%",
             f"{results.get('feasibility', {}).get('score', 0):.1f}%"],
            ['الابتكار', f"{results.get('innovation', {}).get('weight', 0)}%",
             f"{results.get('innovation', {}).get('score', 0):.1f}%"],
        ]

        criteria_table = Table(criteria_data, colWidths=[2 * inch, 1.5 * inch, 1.5 * inch])
        criteria_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))

        elements.append(Paragraph("<b>نتائج التقييم</b>", styles['Heading2']))
        elements.append(Spacer(1, 0.2 * inch))
        elements.append(criteria_table)

        # التوصيات
        if results.get('recommendations'):
            elements.append(Spacer(1, 0.3 * inch))
            elements.append(Paragraph("<b>التوصيات</b>", styles['Heading2']))
            elements.append(Spacer(1, 0.1 * inch))
            elements.append(Paragraph(results['recommendations'], arabic_style))

        # الملخص التنفيذي
        if results.get('executiveSummary'):
            elements.append(Spacer(1, 0.3 * inch))
            elements.append(Paragraph("<b>الملخص التنفيذي</b>", styles['Heading2']))
            elements.append(Spacer(1, 0.1 * inch))
            elements.append(Paragraph(results['executiveSummary'], arabic_style))

        # بناء PDF
        doc.build(elements)

        # إرجاع PDF
        pdf = buffer.getvalue()
        buffer.close()

        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="evaluation_{idea_id}.pdf"'
        response.write(pdf)

        return response

    except Exception as e:
        logger.error(f"Error exporting PDF: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'خطأ في تصدير PDF: {str(e)}'
        }, status=500)


@login_required
def get_evaluation_history(request, idea_id):
    """الحصول على تاريخ التقييمات للفكرة"""

    idea = get_object_or_404(Idea, id=idea_id)
    evaluations = IdeaAIEvaluation.objects.filter(idea=idea).order_by('-created_at')

    history = []
    for eval in evaluations:
        history.append({
            'id': eval.id,
            'evaluator': eval.evaluator.get_full_name() or eval.evaluator.username,
            'date': eval.created_at.strftime('%Y-%m-%d %H:%M'),
            'totalScore': eval.total_score,
            'impactScore': eval.impact_score,
            'feasibilityScore': eval.feasibility_score,
            'innovationScore': eval.innovation_score,
            'model': eval.model_used,
            'language': eval.language
        })

    return JsonResponse({
        'success': True,
        'history': history
    })


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.db import transaction
import json
import time
from datetime import datetime

from .models import Idea, IdeaAIEvaluation
from .ai_evaluation_service import AIEvaluationService


@login_required
def ai_evaluation_form(request, idea_id):
    """عرض نموذج التقييم بالذكاء الاصطناعي"""
    idea = get_object_or_404(Idea, id=idea_id)

    # التحقق من الصلاحيات
    if not (request.user == idea.submitter or
            request.user.is_staff or
            request.user.groups.filter(name='evaluators').exists()):
        messages.error(request, 'ليس لديك صلاحية لتقييم هذه الفكرة')
        return redirect('ideas:detail', idea_id=idea_id)

    context = {
        'idea': idea,
    }

    return render(request, 'ideas/ai_evaluation_form.html', context)


@login_required
@require_http_methods(["POST"])
@transaction.atomic
def ai_evaluate_submit(request, idea_id):
    """معالجة وتنفيذ التقييم بالذكاء الاصطناعي"""
    idea = get_object_or_404(Idea, id=idea_id)

    model='gpt-4.1-mini'
    language= 'ar'

    # التحقق من الصلاحيات
    if not (request.user == idea.submitter or
            request.user.is_staff or
            request.user.groups.filter(name='evaluators').exists()):
        messages.error(request, 'ليس لديك صلاحية لتقييم هذه الفكرة')
        return redirect('ideas:detail', idea_id=idea_id)

    try:
        start_time = time.time()

        # جمع البيانات من النموذج
        form_data = request.POST

        # إعداد معايير التقييم
        criteria = {
            'impact': {
                'weight': float(form_data.get('impact_weight', 40)),
                'subcriteria': []
            },
            'feasibility': {
                'weight': float(form_data.get('feasibility_weight', 30)),
                'subcriteria': []
            },
            'innovation': {
                'weight': float(form_data.get('innovation_weight', 30)),
                'subcriteria': []
            }
        }

        # معالجة معايير الأثر المتوقع
        if form_data.get('vision_alignment'):
            criteria['impact']['subcriteria'].append({
                'name': 'vision_alignment',
                'description': 'مشروعية الفكرة والتوافق مع رؤية خطة الفجيرة 2026',
                'weight': float(form_data.get('vision_alignment_weight', 40)),
                'manual': bool(form_data.get('vision_alignment_manual')),
                'manualScore': float(form_data.get('vision_alignment_manual_score', 0)) if form_data.get(
                    'vision_alignment_manual') else None
            })

        if form_data.get('strategic_goals'):
            criteria['impact']['subcriteria'].append({
                'name': 'strategic_goals',
                'description': 'تحقيق الأهداف الإستراتيجية للجهة الحكومية',
                'weight': float(form_data.get('strategic_goals_weight', 40)),
                'manual': bool(form_data.get('strategic_goals_manual')),
                'manualScore': float(form_data.get('strategic_goals_manual_score', 0)) if form_data.get(
                    'strategic_goals_manual') else None
            })

        if form_data.get('challenges'):
            criteria['impact']['subcriteria'].append({
                'name': 'challenges',
                'description': 'معالجة التحديات التي تواجه المتعاملين بشكل جذري',
                'weight': float(form_data.get('challenges_weight', 20)),
                'manual': bool(form_data.get('challenges_manual')),
                'manualScore': float(form_data.get('challenges_manual_score', 0)) if form_data.get(
                    'challenges_manual') else None
            })

        # معالجة معايير القابلية والنطاق
        if form_data.get('resources'):
            criteria['feasibility']['subcriteria'].append({
                'name': 'resources',
                'description': 'توفر الموارد المالية والبشرية والتقنية اللازمة',
                'weight': float(form_data.get('resources_weight', 40)),
                'manual': bool(form_data.get('resources_manual')),
                'manualScore': float(form_data.get('resources_manual_score', 0)) if form_data.get(
                    'resources_manual') else None
            })

        if form_data.get('scalability'):
            criteria['feasibility']['subcriteria'].append({
                'name': 'scalability',
                'description': 'قابلية التطبيق على أنشطة أو مجالات عمل أخرى',
                'weight': float(form_data.get('scalability_weight', 20)),
                'manual': bool(form_data.get('scalability_manual')),
                'manualScore': float(form_data.get('scalability_manual_score', 0)) if form_data.get(
                    'scalability_manual') else None
            })

        if form_data.get('implementation_speed'):
            criteria['feasibility']['subcriteria'].append({
                'name': 'implementation_speed',
                'description': 'سرعة تطبيق الفكرة',
                'weight': float(form_data.get('implementation_speed_weight', 40)),
                'manual': bool(form_data.get('implementation_speed_manual')),
                'manualScore': float(form_data.get('implementation_speed_manual_score', 0)) if form_data.get(
                    'implementation_speed_manual') else None
            })

        # معالجة معايير الابتكار
        if form_data.get('novelty'):
            criteria['innovation']['subcriteria'].append({
                'name': 'novelty',
                'description': 'الفكرة جديدة كلياً واستثنائية',
                'weight': float(form_data.get('novelty_weight', 30)),
                'manual': bool(form_data.get('novelty_manual')),
                'manualScore': float(form_data.get('novelty_manual_score', 0)) if form_data.get(
                    'novelty_manual') else None
            })

        if form_data.get('sustainability'):
            criteria['innovation']['subcriteria'].append({
                'name': 'sustainability',
                'description': 'استمرارية تطبيق الفكرة',
                'weight': float(form_data.get('sustainability_weight', 30)),
                'manual': bool(form_data.get('sustainability_manual')),
                'manualScore': float(form_data.get('sustainability_manual_score', 0)) if form_data.get(
                    'sustainability_manual') else None
            })

        if form_data.get('transformation'):
            criteria['innovation']['subcriteria'].append({
                'name': 'transformation',
                'description': 'إحداث تغيير جذري في طبيعة عمل الجهة',
                'weight': float(form_data.get('transformation_weight', 40)),
                'manual': bool(form_data.get('transformation_manual')),
                'manualScore': float(form_data.get('transformation_manual_score', 0)) if form_data.get(
                    'transformation_manual') else None
            })

        # إعداد بيانات الفكرة
        idea_data = {
            'id': idea.id,
            'title': idea.title,
            'description': idea.description or '',
            'problem_statement': idea.problem_statement or '',
            'proposed_solution': idea.proposed_solution or '',
            'expected_impact': idea.expected_impact or '',
        }

        # تنفيذ التقييم
        service = AIEvaluationService()
        results = service.evaluate_idea(
            idea_data=idea_data,
            criteria=criteria,
            #model=form_data.get('openai_model', 'gpt-3.5-turbo'),
            #language=form_data.get('evaluation_language', 'ar')
            model=model,
            language=language

        )

        evaluation_time = time.time() - start_time

        # حفظ النتائج في قاعدة البيانات
        evaluation = IdeaAIEvaluation.objects.create(
            idea=idea,
            evaluator=request.user,
            total_score=results['totalScore'],
            impact_score=results['impact']['score'],
            feasibility_score=results['feasibility']['score'],
            innovation_score=results['innovation']['score'],
            criteria_config=json.dumps(criteria),
            detailed_results=json.dumps(results),
            recommendations=results.get('recommendations', ''),
            executive_summary=results.get('executiveSummary', ''),
            #model_used=form_data.get('openai_model', 'gpt-3.5-turbo'),
            #language=form_data.get('evaluation_language', 'ar'),

            model_used=model,
            language=language,

            evaluation_time=evaluation_time
        )

        # تحديث نتيجة الفكرة الرئيسية
        idea.ai_score = results['totalScore']
        idea.ai_feedback = results.get('executiveSummary', '')
        idea.save()

        messages.success(request, f'تم تقييم الفكرة بنجاح! النتيجة: {results["totalScore"]:.1f}%')

        # الانتقال إلى صفحة النتائج
        return redirect('ideas:ai_evaluation_result', idea_id=idea.id, evaluation_id=evaluation.id)

    except Exception as e:
        messages.error(request, f'حدث خطأ في التقييم: {str(e)}')
        return redirect('ideas:ai_evaluation_form', idea_id=idea_id)


@login_required
def ai_evaluation_result(request, idea_id, evaluation_id):
    """عرض نتائج التقييم بالذكاء الاصطناعي"""
    idea = get_object_or_404(Idea, id=idea_id)
    evaluation = get_object_or_404(IdeaAIEvaluation, id=evaluation_id, idea=idea)

    # تحليل النتائج التفصيلية
    results = json.loads(evaluation.detailed_results)

    context = {
        'idea': idea,
        'evaluation': evaluation,
        'results': results,
    }

    return render(request, 'ideas/ai_evaluation_result.html', context)


@login_required
def ai_evaluation_history(request, idea_id):
    """عرض تاريخ التقييمات للفكرة"""
    idea = get_object_or_404(Idea, id=idea_id)
    evaluations = IdeaAIEvaluation.objects.filter(idea=idea).order_by('-created_at')

    context = {
        'idea': idea,
        'evaluations': evaluations,
    }

    return render(request, 'ideas/ai_evaluation_history.html', context)