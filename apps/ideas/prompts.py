# apps/ideas/prompts.py

import json
import random
from typing import Dict, List, Any


def get_ai_evaluation(idea) -> Dict[str, Any]:
    """
    تقييم الفكرة باستخدام الذكاء الاصطناعي
    في بيئة الإنتاج، يمكن استخدام OpenAI API أو نموذج محلي
    """

    # محاكاة تقييم AI
    # في الإنتاج، استخدم:
    # - OpenAI GPT API
    # - Google Gemini API
    # - نموذج محلي مدرب

    prompt = f"""
    قم بتقييم الفكرة التالية وأعطني:
    1. نقاط من 100 بناءً على الابتكار وقابلية التطبيق والأثر
    2. ملاحظات تفصيلية
    3. نقاط القوة والضعف
    4. اقتراحات للتحسين

    العنوان: {idea.title}
    الوصف: {idea.description}
    المشكلة: {idea.problem_statement}
    الحل المقترح: {idea.proposed_solution}
    الأثر المتوقع: {idea.expected_impact}
    """

    # محاكاة النتيجة
    # في الإنتاج، أرسل الـ prompt إلى API واحصل على النتيجة

    # تقييم عشوائي للمحاكاة
    innovation_score = random.randint(60, 95)
    feasibility_score = random.randint(50, 90)
    impact_score = random.randint(55, 92)

    total_score = (innovation_score * 0.4 + feasibility_score * 0.3 + impact_score * 0.3)

    strengths = [
        "الفكرة مبتكرة وتحل مشكلة حقيقية",
        "قابلة للتطبيق بالموارد المتاحة",
        "لها أثر إيجابي واضح على المؤسسة",
    ]

    weaknesses = [
        "تحتاج إلى مزيد من التفاصيل في خطة التنفيذ",
        "قد تواجه بعض التحديات التقنية",
    ]

    suggestions = [
        "إضافة جدول زمني واضح للتنفيذ",
        "تحديد الموارد المطلوبة بدقة أكبر",
        "إجراء دراسة جدوى مفصلة",
    ]

    feedback = f"""
    ## تقييم الفكرة

    **النقاط الإجمالية: {total_score:.1f}/100**

    ### التقييم التفصيلي:
    - الابتكار: {innovation_score}/100
    - قابلية التطبيق: {feasibility_score}/100
    - الأثر المتوقع: {impact_score}/100

    ### نقاط القوة:
    {chr(10).join([f'• {s}' for s in strengths])}

    ### نقاط الضعف:
    {chr(10).join([f'• {w}' for w in weaknesses])}

    ### اقتراحات للتحسين:
    {chr(10).join([f'• {s}' for s in suggestions])}

    ### الخلاصة:
    الفكرة واعدة وتستحق الدراسة والتطوير. مع بعض التحسينات، يمكن أن تحقق نتائج ممتازة.
    """

    return {
        'score': total_score,
        'feedback': feedback,
        'innovation_score': innovation_score,
        'feasibility_score': feasibility_score,
        'impact_score': impact_score,
        'strengths': strengths,
        'weaknesses': weaknesses,
        'suggestions': suggestions,
    }


def get_ai_suggestions(user_interests: List[str]) -> List[Dict[str, Any]]:
    """
    الحصول على اقتراحات أفكار بناءً على اهتمامات المستخدم
    """

    # قاعدة بيانات محاكاة للأفكار المقترحة
    idea_database = [
        {
            'title': 'منصة تعلم آلي لتحليل البيانات المؤسسية',
            'description': 'استخدام الذكاء الاصطناعي لتحليل البيانات واستخراج رؤى قيمة',
            'category': 'تقنية',
            'tags': ['AI', 'تحليل البيانات', 'التعلم الآلي'],
            'confidence': 92
        },
        {
            'title': 'برنامج تدوير النفايات الإلكترونية',
            'description': 'مبادرة لجمع وإعادة تدوير الأجهزة الإلكترونية القديمة',
            'category': 'بيئة',
            'tags': ['استدامة', 'تدوير', 'بيئة'],
            'confidence': 87
        },
        {
            'title': 'تطبيق الواقع المعزز للتدريب',
            'description': 'استخدام AR لتحسين برامج التدريب والتطوير',
            'category': 'تعليم',
            'tags': ['AR', 'تدريب', 'تقنية'],
            'confidence': 89
        },
        {
            'title': 'نظام مكافآت قائم على البلوك تشين',
            'description': 'استخدام تقنية البلوك تشين لإدارة نظام المكافآت والحوافز',
            'category': 'إدارة',
            'tags': ['blockchain', 'مكافآت', 'حوافز'],
            'confidence': 85
        },
        {
            'title': 'حديقة عمودية ذكية',
            'description': 'إنشاء حدائق عمودية داخل المباني باستخدام IoT',
            'category': 'بيئة',
            'tags': ['IoT', 'زراعة', 'استدامة'],
            'confidence': 88
        },
        {
            'title': 'منصة تعاون افتراضية ثلاثية الأبعاد',
            'description': 'مساحة عمل افتراضية للاجتماعات والتعاون عن بعد',
            'category': 'تقنية',
            'tags': ['VR', 'تعاون', 'عمل عن بعد'],
            'confidence': 90
        },
        {
            'title': 'برنامج صحة نفسية للموظفين',
            'description': 'تطبيق لدعم الصحة النفسية وإدارة الضغوط',
            'category': 'صحة',
            'tags': ['صحة نفسية', 'رفاهية', 'موظفين'],
            'confidence': 93
        },
        {
            'title': 'نظام ذكي لإدارة الطاقة',
            'description': 'استخدام AI لتحسين استهلاك الطاقة في المباني',
            'category': 'بيئة',
            'tags': ['طاقة', 'AI', 'استدامة'],
            'confidence': 91
        },
    ]

    # فلترة الأفكار بناءً على الاهتمامات
    suggestions = []
    for idea in idea_database:
        # حساب مدى التطابق مع اهتمامات المستخدم
        match_score = 0
        for interest in user_interests:
            if interest.lower() in idea['title'].lower() or \
                    interest.lower() in idea['description'].lower() or \
                    interest in idea['tags']:
                match_score += 1

        if match_score > 0:
            idea['match_score'] = match_score
            suggestions.append(idea)

    # ترتيب حسب التطابق والثقة
    suggestions.sort(key=lambda x: (x.get('match_score', 0), x['confidence']), reverse=True)

    # إذا لم توجد اقتراحات كافية، أضف بعض الأفكار العامة
    if len(suggestions) < 5:
        general_ideas = [i for i in idea_database if i not in suggestions]
        random.shuffle(general_ideas)
        suggestions.extend(general_ideas[:5 - len(suggestions)])

    return suggestions[:10]


def generate_idea_title_suggestions(description: str) -> List[str]:
    """
    اقتراح عناوين للفكرة بناءً على الوصف
    """

    # في الإنتاج، استخدم AI لتوليد عناوين
    # هنا محاكاة بسيطة

    keywords = description.lower().split()[:5]

    templates = [
        "منصة {0} مبتكرة",
        "نظام {0} ذكي",
        "تطبيق {0} متقدم",
        "حل {0} متكامل",
        "مبادرة {0} رائدة",
    ]

    suggestions = []
    for template in templates[:3]:
        if keywords:
            title = template.format(random.choice(keywords))
            suggestions.append(title)

    return suggestions


def analyze_idea_similarity(idea1, idea2) -> float:
    """
    تحليل التشابه بين فكرتين
    يُرجع نسبة التشابه من 0 إلى 100
    """

    # في الإنتاج، استخدم:
    # - TF-IDF
    # - Word embeddings
    # - Sentence transformers

    # محاكاة بسيطة
    text1 = f"{idea1.title} {idea1.description}".lower()
    text2 = f"{idea2.title} {idea2.description}".lower()

    words1 = set(text1.split())
    words2 = set(text2.split())

    intersection = words1.intersection(words2)
    union = words1.union(words2)

    if not union:
        return 0.0

    similarity = (len(intersection) / len(union)) * 100

    # إضافة وزن للفئة المشتركة
    if idea1.category == idea2.category:
        similarity += 10

    # إضافة وزن للوسوم المشتركة
    tags1 = set(idea1.tags.all())
    tags2 = set(idea2.tags.all())
    if tags1 and tags2:
        tag_similarity = len(tags1.intersection(tags2)) / len(tags1.union(tags2))
        similarity += tag_similarity * 20

    return min(similarity, 100)


def get_implementation_roadmap(idea) -> Dict[str, Any]:
    """
    إنشاء خارطة طريق لتنفيذ الفكرة
    """

    # في الإنتاج، استخدم AI لتوليد خطة مفصلة

    phases = [
        {
            'phase': 1,
            'title': 'التخطيط والإعداد',
            'duration': '2 أسابيع',
            'tasks': [
                'تشكيل فريق العمل',
                'إعداد دراسة الجدوى',
                'تحديد الموارد المطلوبة',
                'وضع الجدول الزمني التفصيلي',
            ],
            'deliverables': ['خطة المشروع', 'دراسة الجدوى'],
        },
        {
            'phase': 2,
            'title': 'التصميم والنمذجة',
            'duration': '3 أسابيع',
            'tasks': [
                'تصميم النموذج الأولي',
                'مراجعة التصميم مع الفريق',
                'إجراء التعديلات المطلوبة',
                'اعتماد التصميم النهائي',
            ],
            'deliverables': ['النموذج الأولي', 'وثائق التصميم'],
        },
        {
            'phase': 3,
            'title': 'التنفيذ والتطوير',
            'duration': '6 أسابيع',
            'tasks': [
                'بدء التنفيذ الفعلي',
                'متابعة التقدم اليومي',
                'حل المشاكل والتحديات',
                'إجراء الاختبارات الأولية',
            ],
            'deliverables': ['المنتج/الخدمة الأولية', 'تقارير الاختبار'],
        },
        {
            'phase': 4,
            'title': 'الاختبار والتحسين',
            'duration': '2 أسابيع',
            'tasks': [
                'اختبار شامل للمنتج/الخدمة',
                'جمع الملاحظات والتغذية الراجعة',
                'إجراء التحسينات المطلوبة',
                'التحضير للإطلاق',
            ],
            'deliverables': ['المنتج النهائي', 'دليل المستخدم'],
        },
        {
            'phase': 5,
            'title': 'الإطلاق والمتابعة',
            'duration': '1 أسبوع',
            'tasks': [
                'الإطلاق الرسمي',
                'تدريب المستخدمين',
                'متابعة الأداء',
                'جمع التغذية الراجعة',
            ],
            'deliverables': ['تقرير الإطلاق', 'خطة المتابعة'],
        },
    ]

    total_duration = sum([int(p['duration'].split()[0]) for p in phases])

    return {
        'phases': phases,
        'total_duration': f'{total_duration} أسبوع',
        'estimated_cost': random.randint(10000, 100000),
        'team_size': random.randint(3, 8),
        'risk_level': random.choice(['منخفض', 'متوسط', 'مرتفع']),
        'success_probability': random.randint(70, 95),
    }


def categorize_idea_automatically(title: str, description: str) -> str:
    """
    تصنيف الفكرة تلقائياً بناءً على المحتوى
    """

    # كلمات مفتاحية لكل فئة
    category_keywords = {
        'تقنية': ['تطبيق', 'برمجة', 'AI', 'ذكاء اصطناعي', 'بيانات', 'نظام', 'برنامج', 'تقنية'],
        'بيئة': ['بيئة', 'استدامة', 'تدوير', 'طاقة', 'أخضر', 'نفايات', 'مياه'],
        'تعليم': ['تعليم', 'تدريب', 'تعلم', 'دورة', 'مهارة', 'طلاب', 'معلم'],
        'صحة': ['صحة', 'طبي', 'علاج', 'مرضى', 'رعاية', 'لياقة', 'تغذية'],
        'إدارة': ['إدارة', 'موارد بشرية', 'تنظيم', 'كفاءة', 'إنتاجية', 'عمليات'],
        'تسويق': ['تسويق', 'مبيعات', 'عملاء', 'ترويج', 'إعلان', 'علامة تجارية'],
    }

    text = f"{title} {description}".lower()

    scores = {}
    for category, keywords in category_keywords.items():
        score = sum(1 for keyword in keywords if keyword in text)
        if score > 0:
            scores[category] = score

    if scores:
        return max(scores, key=scores.get)

    return 'أخرى'