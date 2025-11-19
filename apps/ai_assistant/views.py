# apps/ai_assistant/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q, Count, Avg
import json
import openai
from datetime import datetime, timedelta
import random


# تكوين OpenAI API (يمكن نقله لملف settings.py)
# openai.api_key = 'your-api-key-here'

@login_required
def ai_chat(request):
    """
    واجهة الدردشة الرئيسية مع الذكاء الاصطناعي
    """
    # جلب المحادثات السابقة للمستخدم
    chat_history = []

    # محاولة جلب المحادثات من قاعدة البيانات
    try:
        from .models import AIConversation
        conversations = AIConversation.objects.filter(
            user=request.user
        ).order_by('-updated_at')[:5]

        for conv in conversations:
            chat_history.append({
                'id': conv.id,
                'title': f"محادثة {conv.created_at.strftime('%Y-%m-%d')}",
                'date': conv.updated_at
            })
    except:
        pass

    context = {
        'page_title': 'مساعد الذكاء الاصطناعي',
        'chat_history': chat_history,
        'user': request.user,
        'initial_message': 'مرحباً! أنا مساعدك الذكي للابتكار. كيف يمكنني مساعدتك اليوم؟'
    }

    # إذا لم يكن هناك template، نعرض صفحة بسيطة
    try:
        return render(request, 'ai_assistant/chat.html', context)
    except:
        # صفحة HTML بسيطة إذا لم يكن هناك template
        html = f"""
        <!DOCTYPE html>
        <html lang="ar" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>مساعد الذكاء الاصطناعي</title>
            <style>
                body {{
                    font-family: -apple-system, 'Tajawal', Arial, sans-serif;
                    direction: rtl;
                    margin: 0;
                    padding: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                }}
                .container {{
                    max-width: 900px;
                    margin: 20px auto;
                    background: white;
                    border-radius: 20px;
                    box-shadow: 0 20px 60px rgba(0,0,0,0.1);
                    overflow: hidden;
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 20px;
                    text-align: center;
                }}
                .chat-container {{
                    height: 500px;
                    display: flex;
                    flex-direction: column;
                }}
                .messages {{
                    flex: 1;
                    padding: 20px;
                    overflow-y: auto;
                    background: #f5f5f5;
                }}
                .message {{
                    margin: 10px 0;
                    padding: 10px 15px;
                    border-radius: 10px;
                    max-width: 70%;
                }}
                .message.ai {{
                    background: white;
                    margin-left: auto;
                }}
                .message.user {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    margin-right: auto;
                }}
                .input-area {{
                    padding: 20px;
                    background: white;
                    border-top: 1px solid #e0e0e0;
                    display: flex;
                    gap: 10px;
                }}
                .input-area input {{
                    flex: 1;
                    padding: 10px;
                    border: 1px solid #ddd;
                    border-radius: 25px;
                    font-size: 16px;
                }}
                .input-area button {{
                    padding: 10px 25px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    border: none;
                    border-radius: 25px;
                    cursor: pointer;
                    font-size: 16px;
                }}
                .back-link {{
                    display: inline-block;
                    margin: 20px;
                    padding: 10px 20px;
                    background: white;
                    color: #667eea;
                    text-decoration: none;
                    border-radius: 20px;
                }}
            </style>
        </head>
        <body>
            <a href="/" class="back-link">← العودة للرئيسية</a>
            <div class="container">
                <div class="header">
                    <h1>🤖 مساعد الذكاء الاصطناعي</h1>
                    <p>اسأل عن أي شيء يتعلق بالابتكار والأفكار</p>
                </div>
                <div class="chat-container">
                    <div class="messages" id="messages">
                        <div class="message ai">
                            <strong>المساعد الذكي:</strong><br>
                            مرحباً {request.user.username if request.user.is_authenticated else 'بك'}! 
                            أنا مساعدك الذكي للابتكار. يمكنني مساعدتك في:
                            <ul>
                                <li>توليد أفكار ابتكارية جديدة</li>
                                <li>تحليل وتقييم الأفكار</li>
                                <li>كتابة المقترحات والخطط</li>
                                <li>تلخيص المستندات والتقارير</li>
                                <li>الإجابة على الأسئلة حول الابتكار</li>
                            </ul>
                            كيف يمكنني مساعدتك اليوم؟
                        </div>
                    </div>
                    <div class="input-area">
                        <input type="text" id="messageInput" placeholder="اكتب رسالتك هنا..." onkeypress="if(event.key==='Enter') sendMessage()">
                        <button onclick="sendMessage()">إرسال</button>
                    </div>
                </div>
            </div>

            <script>
                function sendMessage() {{
                    const input = document.getElementById('messageInput');
                    const message = input.value.trim();
                    if (!message) return;

                    // إضافة رسالة المستخدم
                    const messagesDiv = document.getElementById('messages');
                    messagesDiv.innerHTML += `
                        <div class="message user">
                            <strong>أنت:</strong><br>
                            ${{message}}
                        </div>
                    `;

                    // مسح الحقل
                    input.value = '';

                    // إرسال للخادم
                    fetch('/ai/chat/send/', {{
                        method: 'POST',
                        headers: {{
                            'Content-Type': 'application/x-www-form-urlencoded',
                            'X-CSRFToken': getCookie('csrftoken')
                        }},
                        body: 'message=' + encodeURIComponent(message)
                    }})
                    .then(response => response.json())
                    .then(data => {{
                        messagesDiv.innerHTML += `
                            <div class="message ai">
                                <strong>المساعد الذكي:</strong><br>
                                ${{data.response}}
                            </div>
                        `;
                        messagesDiv.scrollTop = messagesDiv.scrollHeight;
                    }})
                    .catch(error => {{
                        messagesDiv.innerHTML += `
                            <div class="message ai">
                                <strong>المساعد الذكي:</strong><br>
                                عذراً، حدث خطأ في الاتصال. يرجى المحاولة مرة أخرى.
                            </div>
                        `;
                    }});

                    messagesDiv.scrollTop = messagesDiv.scrollHeight;
                }}

                function getCookie(name) {{
                    let cookieValue = null;
                    if (document.cookie && document.cookie !== '') {{
                        const cookies = document.cookie.split(';');
                        for (let i = 0; i < cookies.length; i++) {{
                            const cookie = cookies[i].trim();
                            if (cookie.substring(0, name.length + 1) === (name + '=')) {{
                                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                                break;
                            }}
                        }}
                    }}
                    return cookieValue;
                }}
            </script>
        </body>
        </html>
        """
        return HttpResponse(html)


@login_required
@require_http_methods(["POST"])
def send_chat_message(request):
    """
    إرسال رسالة للذكاء الاصطناعي والحصول على الرد
    """
    message = request.POST.get('message', '')

    if not message:
        return JsonResponse({'error': 'الرسالة فارغة'}, status=400)

    try:
        # محاولة استخدام OpenAI API
        # response = openai.ChatCompletion.create(
        #     model="gpt-3.5-turbo",
        #     messages=[
        #         {"role": "system", "content": "أنت مساعد ذكي متخصص في الابتكار والأفكار الإبداعية. تتحدث بالعربية."},
        #         {"role": "user", "content": message}
        #     ],
        #     temperature=0.7,
        #     max_tokens=500
        # )
        # ai_response = response.choices[0].message.content

        # رد تجريبي إذا لم يكن API متاحاً
        responses = [
            "هذه فكرة رائعة! دعني أساعدك في تطويرها أكثر. ما هي الجوانب التي تريد التركيز عليها؟",
            "أفهم ما تقصده. هل فكرت في استخدام التقنيات الحديثة لتحسين هذه الفكرة؟",
            "ممتاز! يمكننا العمل على خطة تنفيذية لهذه الفكرة. ما هي الموارد المتاحة لديك؟",
            "هذا سؤال مهم. دعني أشارك معك بعض الأفكار التي قد تساعدك...",
            "أرى إمكانيات كبيرة في هذا المجال. هل تريد أن نستكشف الفرص المحتملة معاً؟"
        ]

        ai_response = random.choice(responses)

        # حفظ المحادثة في قاعدة البيانات (اختياري)
        try:
            from .models import AIConversation, AIMessage

            # إنشاء أو جلب المحادثة
            conversation, created = AIConversation.objects.get_or_create(
                user=request.user,
                defaults={'created_at': timezone.now()}
            )

            # حفظ رسالة المستخدم
            AIMessage.objects.create(
                conversation=conversation,
                role='user',
                content=message
            )

            # حفظ رد الذكاء الاصطناعي
            AIMessage.objects.create(
                conversation=conversation,
                role='assistant',
                content=ai_response
            )

            conversation.updated_at = timezone.now()
            conversation.save()
        except:
            pass  # تجاهل الأخطاء إذا لم تكن النماذج موجودة

        return JsonResponse({
            'response': ai_response,
            'timestamp': timezone.now().isoformat()
        })

    except Exception as e:
        return JsonResponse({
            'response': 'عذراً، حدث خطأ في معالجة طلبك. يرجى المحاولة مرة أخرى.',
            'error': str(e)
        }, status=500)


@login_required
def chat_history(request):
    """
    عرض تاريخ المحادثات السابقة
    """
    conversations = []

    try:
        from .models import AIConversation
        conversations = AIConversation.objects.filter(
            user=request.user
        ).order_by('-updated_at')

        paginator = Paginator(conversations, 10)
        page = request.GET.get('page')
        conversations = paginator.get_page(page)
    except:
        pass

    context = {
        'conversations': conversations,
        'page_title': 'تاريخ المحادثات'
    }

    try:
        return render(request, 'ai_assistant/chat_history.html', context)
    except:
        html = """
        <!DOCTYPE html>
        <html lang="ar" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <title>تاريخ المحادثات</title>
            <style>
                body { font-family: Arial; direction: rtl; padding: 20px; background: #f5f5f5; }
                .container { max-width: 800px; margin: auto; background: white; padding: 20px; border-radius: 10px; }
                h1 { color: #333; }
                .conversation { padding: 15px; margin: 10px 0; background: #f9f9f9; border-radius: 5px; }
                a { color: #667eea; text-decoration: none; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📜 تاريخ المحادثات</h1>
                <p>لا توجد محادثات سابقة حالياً.</p>
                <a href="/ai/chat/">← بدء محادثة جديدة</a>
            </div>
        </body>
        </html>
        """
        return HttpResponse(html)


@login_required
def analyze_idea(request, idea_id):
    """
    تحليل فكرة باستخدام الذكاء الاصطناعي
    """
    try:
        # محاولة جلب الفكرة من قاعدة البيانات
        # from apps.ideas.models import Idea
        # idea = get_object_or_404(Idea, id=idea_id)

        # تحليل تجريبي
        analysis = {
            'score': random.randint(70, 95),
            'innovation_score': random.randint(60, 100),
            'feasibility_score': random.randint(50, 90),
            'impact_score': random.randint(60, 95),
            'clarity_score': random.randint(70, 100),
            'feedback': 'هذه فكرة ممتازة ولديها إمكانيات كبيرة للنجاح. النقاط القوية تشمل الابتكار والوضوح في العرض.',
            'strengths': [
                'فكرة مبتكرة وجديدة',
                'قابلة للتطبيق العملي',
                'تحل مشكلة حقيقية',
                'واضحة ومفهومة'
            ],
            'weaknesses': [
                'تحتاج لموارد إضافية',
                'قد تواجه بعض التحديات التقنية',
                'تحتاج لدراسة السوق بشكل أعمق'
            ],
            'recommendations': [
                'إجراء دراسة جدوى تفصيلية',
                'تكوين فريق عمل متخصص',
                'البدء بنموذج أولي صغير',
                'البحث عن شركاء استراتيجيين'
            ]
        }

        return JsonResponse(analysis)

    except Exception as e:
        return JsonResponse({
            'error': 'حدث خطأ في تحليل الفكرة',
            'details': str(e)
        }, status=500)


@login_required
def analyze_survey(request):
    """
    تحليل نتائج الاستبيان بالذكاء الاصطناعي
    """
    if request.method == 'POST':
        survey_data = request.POST.get('survey_data', '{}')

        try:
            data = json.loads(survey_data)

            # تحليل تجريبي
            analysis = {
                'summary': 'تظهر النتائج توجهاً إيجابياً نحو الابتكار في المؤسسة',
                'key_findings': [
                    'ارتفاع مستوى الوعي بأهمية الابتكار',
                    'وجود رغبة قوية في المشاركة',
                    'الحاجة لمزيد من التدريب والدعم'
                ],
                'innovation_profile': {
                    'front_end': 35,
                    'middle': 45,
                    'back_end': 20
                },
                'recommendations': [
                    'تطوير برامج تدريبية متخصصة',
                    'إنشاء فرق ابتكار متعددة التخصصات',
                    'توفير موارد إضافية للمشاريع الابتكارية'
                ],
                'action_items': [
                    'عقد ورشة عمل للابتكار خلال الشهر القادم',
                    'تشكيل لجنة الابتكار المؤسسي',
                    'إطلاق منصة الأفكار الرقمية'
                ]
            }

            return JsonResponse(analysis)

        except json.JSONDecodeError:
            return JsonResponse({'error': 'بيانات غير صالحة'}, status=400)

    # عرض صفحة التحليل
    try:
        return render(request, 'ai_assistant/survey_analysis.html')
    except:
        html = """
        <!DOCTYPE html>
        <html lang="ar" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <title>تحليل الاستبيان</title>
            <style>
                body { font-family: Arial; direction: rtl; padding: 20px; background: #f5f5f5; }
                .container { max-width: 800px; margin: auto; background: white; padding: 20px; border-radius: 10px; }
                h1 { color: #333; }
                textarea { width: 100%; height: 200px; padding: 10px; }
                button { padding: 10px 20px; background: #667eea; color: white; border: none; border-radius: 5px; cursor: pointer; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 تحليل الاستبيان بالذكاء الاصطناعي</h1>
                <p>قم بإدخال نتائج الاستبيان للحصول على تحليل شامل</p>
                <textarea placeholder="أدخل البيانات هنا..."></textarea>
                <br><br>
                <button onclick="alert('جاري التحليل...')">تحليل البيانات</button>
            </div>
        </body>
        </html>
        """
        return HttpResponse(html)


@login_required
def generate_ideas(request):
    """
    توليد أفكار ابتكارية جديدة
    """
    context = request.GET.get('context', '')
    category = request.GET.get('category', 'general')

    # أفكار تجريبية حسب الفئة
    ideas_pool = {
        'technology': [
            {
                'title': 'منصة ذكية لإدارة الموارد',
                'description': 'نظام متكامل يستخدم الذكاء الاصطناعي لتحسين استخدام الموارد',
                'potential_impact': 'توفير 30% من التكاليف التشغيلية'
            },
            {
                'title': 'تطبيق الواقع المعزز للتدريب',
                'description': 'استخدام تقنية AR لتحسين برامج التدريب الداخلي',
                'potential_impact': 'زيادة كفاءة التدريب بنسبة 50%'
            }
        ],
        'process': [
            {
                'title': 'أتمتة العمليات الإدارية',
                'description': 'رقمنة وأتمتة الإجراءات الروتينية',
                'potential_impact': 'تقليل وقت الإنجاز بنسبة 60%'
            },
            {
                'title': 'نظام الاقتراحات الذكي',
                'description': 'منصة لجمع وتقييم اقتراحات الموظفين آلياً',
                'potential_impact': 'زيادة مشاركة الموظفين بنسبة 40%'
            }
        ],
        'general': [
            {
                'title': 'مساحات العمل التعاونية',
                'description': 'إنشاء مساحات مخصصة للعصف الذهني والابتكار',
                'potential_impact': 'تحسين التعاون والإبداع'
            },
            {
                'title': 'برنامج السفراء الداخليين',
                'description': 'تدريب موظفين كسفراء للابتكار في أقسامهم',
                'potential_impact': 'نشر ثقافة الابتكار في المؤسسة'
            }
        ]
    }

    # اختيار أفكار عشوائية
    ideas = ideas_pool.get(category, ideas_pool['general'])

    if request.headers.get('Accept') == 'application/json':
        return JsonResponse({'ideas': ideas})

    # عرض صفحة الأفكار
    try:
        return render(request, 'ai_assistant/idea_suggestions.html', {'ideas': ideas})
    except:
        html = """
        <!DOCTYPE html>
        <html lang="ar" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <title>توليد الأفكار</title>
            <style>
                body { font-family: Arial; direction: rtl; padding: 20px; background: #f5f5f5; }
                .container { max-width: 800px; margin: auto; background: white; padding: 20px; border-radius: 10px; }
                .idea { padding: 15px; margin: 10px 0; background: #f9f9f9; border-radius: 5px; border-right: 4px solid #667eea; }
                h1 { color: #333; }
                h3 { color: #667eea; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>💡 أفكار ابتكارية مقترحة</h1>
                <div class="idea">
                    <h3>منصة ذكية لإدارة الموارد</h3>
                    <p>نظام متكامل يستخدم الذكاء الاصطناعي لتحسين استخدام الموارد</p>
                    <small>الأثر المتوقع: توفير 30% من التكاليف التشغيلية</small>
                </div>
                <div class="idea">
                    <h3>تطبيق الواقع المعزز للتدريب</h3>
                    <p>استخدام تقنية AR لتحسين برامج التدريب الداخلي</p>
                    <small>الأثر المتوقع: زيادة كفاءة التدريب بنسبة 50%</small>
                </div>
                <a href="/ai/chat/" style="color: #667eea;">← طلب المزيد من الأفكار</a>
            </div>
        </body>
        </html>
        """
        return HttpResponse(html)


@login_required
def generate_report(request):
    """
    توليد تقرير بالذكاء الاصطناعي
    """
    if request.method == 'POST':
        report_type = request.POST.get('type', 'innovation')
        period = request.POST.get('period', 'monthly')

        # توليد تقرير تجريبي
        report = {
            'title': f'تقرير الابتكار - {period}',
            'generated_at': timezone.now().isoformat(),
            'summary': 'أداء ممتاز في مؤشرات الابتكار مع نمو ملحوظ في عدد الأفكار المقدمة',
            'highlights': [
                'ارتفاع عدد الأفكار المقدمة بنسبة 45%',
                'زيادة مشاركة الموظفين بنسبة 30%',
                'تنفيذ 5 مشاريع ابتكارية جديدة'
            ],
            'metrics': {
                'total_ideas': 87,
                'approved_ideas': 23,
                'in_progress_projects': 12,
                'completed_projects': 5,
                'active_users': 156
            },
            'recommendations': [
                'زيادة الدعم للأفكار الواعدة',
                'توسيع برامج التدريب على الابتكار',
                'تحسين آليات التقييم والمتابعة'
            ]
        }

        return JsonResponse(report)

    try:
        return render(request, 'ai_assistant/analysis_report.html')
    except:
        html = """
        <!DOCTYPE html>
        <html lang="ar" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <title>توليد التقارير</title>
            <style>
                body { font-family: Arial; direction: rtl; padding: 20px; background: #f5f5f5; }
                .container { max-width: 800px; margin: auto; background: white; padding: 20px; border-radius: 10px; }
                h1 { color: #333; }
                select, button { padding: 10px; margin: 5px; }
                button { background: #667eea; color: white; border: none; border-radius: 5px; cursor: pointer; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📈 توليد التقارير بالذكاء الاصطناعي</h1>
                <p>اختر نوع التقرير والفترة الزمنية:</p>
                <select>
                    <option>تقرير الابتكار</option>
                    <option>تقرير الأداء</option>
                    <option>تقرير المشاريع</option>
                </select>
                <select>
                    <option>شهري</option>
                    <option>ربع سنوي</option>
                    <option>سنوي</option>
                </select>
                <br><br>
                <button onclick="alert('جاري توليد التقرير...')">توليد التقرير</button>
            </div>
        </body>
        </html>
        """
        return HttpResponse(html)


@login_required
def summarize_content(request):
    """
    تلخيص المحتوى بالذكاء الاصطناعي
    """
    if request.method == 'POST':
        content = request.POST.get('content', '')
        max_length = int(request.POST.get('max_length', 500))

        if not content:
            return JsonResponse({'error': 'المحتوى فارغ'}, status=400)

        # تلخيص بسيط (يمكن استخدام OpenAI API هنا)
        if len(content) > max_length:
            summary = content[:max_length] + '...'
        else:
            summary = content

        # إضافة تحليل إضافي
        word_count = len(content.split())
        summary_data = {
            'summary': summary,
            'original_length': len(content),
            'summary_length': len(summary),
            'word_count': word_count,
            'reduction_ratio': f"{(1 - len(summary) / len(content)) * 100:.1f}%",
            'key_points': [
                'النقطة الرئيسية الأولى من المحتوى',
                'النقطة الرئيسية الثانية',
                'النقطة الرئيسية الثالثة'
            ]
        }

        return JsonResponse(summary_data)

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def translate_content(request):
    """
    ترجمة المحتوى بالذكاء الاصطناعي
    """
    if request.method == 'POST':
        content = request.POST.get('content', '')
        target_language = request.POST.get('target_language', 'en')

        if not content:
            return JsonResponse({'error': 'المحتوى فارغ'}, status=400)

        # ترجمة تجريبية (يمكن استخدام OpenAI API أو Google Translate API)
        translations = {
            'en': f"[Translated to English] {content[:100]}...",
            'ar': f"[مترجم للعربية] {content[:100]}...",
            'fr': f"[Traduit en français] {content[:100]}...",
            'es': f"[Traducido al español] {content[:100]}..."
        }

        translated = translations.get(target_language, content)

        return JsonResponse({
            'translated': translated,
            'source_language': 'ar',
            'target_language': target_language,
            'confidence': 0.95
        })

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def strategic_suggestions(request):
    """
    اقتراحات استراتيجية بالذكاء الاصطناعي
    """
    context = request.GET.get('context', 'general')

    # اقتراحات استراتيجية حسب السياق
    suggestions = {
        'innovation': [
            'إنشاء مختبر للابتكار داخل المؤسسة',
            'تطوير برنامج حاضنات للأفكار الواعدة',
            'عقد شراكات مع الجامعات ومراكز البحث',
            'تخصيص ميزانية سنوية للابتكار',
            'إطلاق مسابقات دورية للابتكار'
        ],
        'digital_transformation': [
            'رقمنة جميع العمليات الأساسية',
            'تطوير تطبيقات ذكية للموظفين والعملاء',
            'استخدام تحليلات البيانات لاتخاذ القرار',
            'تطبيق تقنيات الذكاء الاصطناعي',
            'بناء منصة رقمية موحدة'
        ],
        'general': [
            'التركيز على الابتكار في مجال الخدمات الرقمية',
            'تطوير برامج التدريب الداخلي',
            'زيادة الاستثمار في البحث والتطوير',
            'بناء ثقافة مؤسسية تشجع على الابتكار',
            'تحسين آليات قياس الأداء والنتائج'
        ]
    }

    selected_suggestions = suggestions.get(context, suggestions['general'])

    response_data = {
        'suggestions': selected_suggestions,
        'context': context,
        'generated_at': timezone.now().isoformat(),
        'priority_matrix': {
            'high_impact_high_feasibility': selected_suggestions[:2],
            'high_impact_low_feasibility': selected_suggestions[2:3],
            'low_impact_high_feasibility': selected_suggestions[3:4],
            'low_impact_low_feasibility': selected_suggestions[4:]
        }
    }

    return JsonResponse(response_data)