import openai
from django.conf import settings
from typing import Dict, Any
import json

openai.api_key = settings.OPENAI_API_KEY


def evaluate_idea_with_ai(idea) -> Dict[str, Any]:
    """
    Evaluate an idea using AI and return score and feedback
    """
    prompt = f"""
    قم بتقييم الفكرة الابتكارية التالية وأعطها درجة من 100:

    العنوان: {idea.title}
    الوصف: {idea.description}
    المشكلة: {idea.problem_statement}
    الحل المقترح: {idea.proposed_solution}
    الأثر المتوقع: {idea.expected_impact}

    قم بتقييم الفكرة بناءً على:
    1. الابتكار والأصالة (25 نقطة)
    2. الجدوى التقنية (25 نقطة)
    3. الأثر المتوقع (25 نقطة)
    4. وضوح العرض (25 نقطة)

    أعد الإجابة بصيغة JSON:
    {{
        "score": درجة من 100,
        "innovation_score": درجة الابتكار,
        "feasibility_score": درجة الجدوى,
        "impact_score": درجة الأثر,
        "clarity_score": درجة الوضوح,
        "feedback": "تعليق تفصيلي",
        "strengths": ["نقاط القوة"],
        "weaknesses": ["نقاط الضعف"],
        "recommendations": ["التوصيات"]
    }}
    """

    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "أنت خبير في تقييم الأفكار الابتكارية"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000
        )

        result = json.loads(response.choices[0].message.content)
        return result

    except Exception as e:
        print(f"Error in AI evaluation: {e}")
        return {
            "score": 0,
            "feedback": "حدث خطأ في التقييم الآلي"
        }


def generate_idea_suggestions(context: str) -> list:
    """
    Generate innovative idea suggestions based on context
    """
    prompt = f"""
    بناءً على السياق التالي، اقترح 5 أفكار ابتكارية:
    {context}

    قدم الأفكار بصيغة JSON:
    [
        {{
            "title": "عنوان الفكرة",
            "description": "وصف مختصر",
            "potential_impact": "الأثر المحتمل"
        }}
    ]
    """

    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "أنت مستشار ابتكار محترف"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=800
        )

        ideas = json.loads(response.choices[0].message.content)
        return ideas

    except Exception as e:
        print(f"Error generating ideas: {e}")
        return []


def analyze_survey_responses(survey_data: dict) -> dict:
    """
    Analyze survey responses and provide insights
    """
    prompt = f"""
    حلل نتائج الاستبيان التالية وقدم توصيات:
    {json.dumps(survey_data, ensure_ascii=False)}

    قدم التحليل بصيغة JSON:
    {{
        "summary": "ملخص عام",
        "key_findings": ["النتائج الرئيسية"],
        "innovation_profile": {{
            "front_end": نسبة_مئوية,
            "middle": نسبة_مئوية,
            "back_end": نسبة_مئوية
        }},
        "recommendations": ["التوصيات"],
        "action_items": ["خطوات العمل المقترحة"]
    }}
    """

    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "أنت محلل بيانات متخصص في الابتكار المؤسسي"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.6,
            max_tokens=1000
        )

        analysis = json.loads(response.choices[0].message.content)
        return analysis

    except Exception as e:
        print(f"Error analyzing survey: {e}")
        return {}


def summarize_content(content: str, max_length: int = 500) -> str:
    """
    Summarize long content using AI
    """
    prompt = f"""
    لخص المحتوى التالي في حدود {max_length} حرف:
    {content}
    """

    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "أنت خبير في تلخيص المحتوى"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.5,
            max_tokens=max_length
        )

        return response.choices[0].message.content

    except Exception as e:
        print(f"Error summarizing content: {e}")
        return content[:max_length]