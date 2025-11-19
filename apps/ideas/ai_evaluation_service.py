# apps/ideas/ai_evaluation_service.py
# نسخة نظيفة بدون أي استخدام لـ proxies

import json
import os
from typing import Dict, List, Any
from django.conf import settings
from django.core.cache import cache
import hashlib
import logging

logger = logging.getLogger(__name__)

# التحقق من توفر OpenAI
try:
    from openai import OpenAI

    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI library not installed. Please install it using: pip install openai")


class AIEvaluationService:
    """خدمة تقييم الأفكار باستخدام OpenAI"""

    def __init__(self):
        # الحصول على API key
        self.api_key = getattr(settings, 'OPENAI_API_KEY', None) or os.environ.get('OPENAI_API_KEY')
        print(self.api_key)

        if not self.api_key:
            error_msg = "OpenAI API key is not configured. Please set OPENAI_API_KEY in settings.py or as environment variable."
            logger.error(error_msg)
            raise ValueError(error_msg)

        if not OPENAI_AVAILABLE:
            error_msg = "OpenAI library is not installed. Please run: pip install openai"
            logger.error(error_msg)
            raise ImportError(error_msg)

        # إنشاء OpenAI client - بدون proxies
        try:
            # الطريقة الصحيحة - بدون أي معاملات إضافية
            self.client = OpenAI(api_key=self.api_key)
            logger.info("✅ OpenAI client initialized successfully")

        except TypeError as e:
            # إذا كان هناك خطأ في المعاملات
            logger.error(f"TypeError initializing OpenAI client: {str(e)}")
            logger.info("Trying basic initialization...")

            # محاولة أخرى بأبسط طريقة
            try:
                os.environ['OPENAI_API_KEY'] = self.api_key
                self.client = OpenAI()
                logger.info("✅ OpenAI client initialized with environment variable")
            except Exception as e2:
                logger.error(f"Failed to initialize OpenAI client: {str(e2)}")
                raise

        except Exception as e:
            logger.error(f"Unexpected error initializing OpenAI client: {str(e)}")
            raise

    def test_connection(self) -> bool:
        """اختبار الاتصال بـ OpenAI"""
        try:
            # محاولة استدعاء بسيط
            response = self.client.chat.completions.create(
                model="GPT-4",
                messages=[{"role": "user", "content": "test"}],
                max_tokens=5
            )
            logger.info("✅ OpenAI connection test successful")
            return True
        except Exception as e:
            logger.error(f"❌ OpenAI connection test failed: {str(e)}")
            return False

    def evaluate_idea(self, idea_data: Dict, criteria: Dict, model: str = "GPT-4",
                      language: str = "ar") -> Dict:
        """تقييم الفكرة بناءً على المعايير المحددة"""

        logger.info(f"Starting AI evaluation for idea: {idea_data.get('title', 'Unknown')}")

        try:
            results = {
                'totalScore': 0,
                'impact': self._evaluate_category(idea_data, criteria['impact'], 'impact', model, language),
                'feasibility': self._evaluate_category(idea_data, criteria['feasibility'], 'feasibility', model,
                                                       language),
                'innovation': self._evaluate_category(idea_data, criteria['innovation'], 'innovation', model, language),
            }

            results['totalScore'] = self._calculate_total_score(results)
            results['recommendations'] = self._generate_recommendations(idea_data, results, model, language)
            results['executiveSummary'] = self._generate_executive_summary(idea_data, results, model, language)

            logger.info(f"✅ Evaluation completed. Score: {results['totalScore']}")
            return results

        except Exception as e:
            logger.error(f"❌ Error during evaluation: {str(e)}")
            # استخدام النتائج الاحتياطية
            return self._get_fallback_results(idea_data, criteria, str(e))

    def _evaluate_category(self, idea_data: Dict, category_data: Dict, category_name: str, model: str,
                           language: str) -> Dict:
        """تقييم فئة معينة من المعايير"""

        category_result = {
            'weight': category_data['weight'],
            'score': 0,
            'subcriteria': [],
            'feedback': ''
        }

        if not category_data.get('subcriteria'):
            return category_result

        total_weighted_score = 0
        total_weight = 0

        for criterion in category_data['subcriteria']:
            if criterion.get('manual'):
                score = criterion.get('manualScore', 50)
                details = "تقييم يدوي"
            else:
                score, details = self._evaluate_criterion_with_ai(
                    idea_data, criterion, category_name, model, language
                )

            criterion_result = {
                'name': criterion['name'],
                'description': criterion['description'],
                'weight': criterion['weight'],
                'score': score,
                'manual': criterion.get('manual', False),
                'details': details
            }

            category_result['subcriteria'].append(criterion_result)
            total_weighted_score += score * criterion['weight']
            total_weight += criterion['weight']

        if total_weight > 0:
            category_result['score'] = total_weighted_score / total_weight

        category_result['feedback'] = self._generate_category_feedback(
            category_name, category_result['score'], language
        )

        return category_result

    def _evaluate_criterion_with_ai(self, idea_data: Dict, criterion: Dict, category: str, model: str,
                                    language: str) -> tuple:
        """تقييم معيار واحد باستخدام AI"""

        # التحقق من الكاش
        cache_key = self._generate_cache_key(idea_data, criterion, model, language)
        cached_result = cache.get(cache_key)
        if cached_result:
            return cached_result

        prompt = self._build_evaluation_prompt(idea_data, criterion, category, language)

        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt(language)},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )

            result = self._parse_ai_response(response.choices[0].message.content)
            cache.set(cache_key, result, 3600)
            return result

        except Exception as e:
            logger.error(f"Error in AI evaluation: {str(e)}")
            return 60, f"تعذر التقييم: {str(e)}"

    def _build_evaluation_prompt(self, idea_data: Dict, criterion: Dict, category: str, language: str) -> str:
        """بناء برومبت التقييم"""

        if language == 'ar':
            return f"""
قم بتقييم الفكرة التالية بناءً على المعيار المحدد:

عنوان الفكرة: {idea_data.get('title', '')}
وصف الفكرة: {idea_data.get('description', '')}
المشكلة المستهدفة: {idea_data.get('problem_statement', '')}
الحل المقترح: {idea_data.get('proposed_solution', '')}
الأثر المتوقع: {idea_data.get('expected_impact', '')}

المعيار المطلوب تقييمه: {criterion['description']}

قم بتقييم هذا المعيار على مقياس من 0 إلى 100.

أريد الإجابة بالتنسيق التالي فقط:
النتيجة: [رقم من 0-100]
التفاصيل: [شرح مختصر في سطرين كحد أقصى]
"""
        else:
            return f"""
Evaluate the following idea based on the specified criterion:

Idea Title: {idea_data.get('title', '')}
Description: {idea_data.get('description', '')}
Problem Statement: {idea_data.get('problem_statement', '')}
Proposed Solution: {idea_data.get('proposed_solution', '')}
Expected Impact: {idea_data.get('expected_impact', '')}

Criterion to evaluate: {criterion['description']}

Rate this criterion on a scale from 0 to 100.

Please respond in this format only:
Score: [number from 0-100]
Details: [brief explanation in max 2 lines]
"""

    def _get_system_prompt(self, language: str) -> str:
        """الحصول على برومبت النظام"""

        if language == 'ar':
            return """أنت خبير في تقييم الأفكار الابتكارية والمشاريع الحكومية.
مهمتك هي تقييم الأفكار بشكل موضوعي ودقيق بناءً على المعايير المحددة.
يجب أن تأخذ في الاعتبار السياق المحلي لدولة الإمارات العربية المتحدة وإمارة الفجيرة بشكل خاص."""
        else:
            return """You are an expert in evaluating innovative ideas and government projects.
Your task is to objectively and accurately evaluate ideas based on specified criteria.
Consider the local context of the UAE and Fujairah Emirate specifically."""

    def _parse_ai_response(self, response_text: str) -> tuple:
        """تحليل استجابة AI"""

        try:
            import re

            # البحث عن النتيجة
            score_match = re.search(r'(?:النتيجة|Score)[:\s]*(\d+)', response_text, re.IGNORECASE)
            score = int(score_match.group(1)) if score_match else 50
            score = min(100, max(0, score))

            # البحث عن التفاصيل
            details_match = re.search(r'(?:التفاصيل|Details)[:\s]*(.+)', response_text, re.IGNORECASE | re.DOTALL)
            details = details_match.group(1).strip() if details_match else "تم التقييم بناءً على المعايير المحددة"

            # تحديد التفاصيل لسطرين
            details_lines = details.split('\n')[:2]
            details = ' '.join(details_lines)

            return score, details

        except Exception as e:
            logger.error(f"Error parsing response: {str(e)}")
            return 50, "تعذر تحليل الاستجابة"

    def _calculate_total_score(self, results: Dict) -> float:
        """حساب النتيجة الإجمالية"""

        total = 0

        for category in ['impact', 'feasibility', 'innovation']:
            if category in results and results[category]['weight'] > 0:
                total += results[category]['score'] * (results[category]['weight'] / 100)

        return round(total, 1)

    def _generate_recommendations(self, idea_data: Dict, results: Dict, model: str, language: str) -> str:
        """توليد التوصيات"""

        if language == 'ar':
            prompt = f"""
بناءً على نتائج التقييم:
- النتيجة الإجمالية: {results['totalScore']}%
- الأثر: {results['impact']['score']}%
- القابلية: {results['feasibility']['score']}%  
- الابتكار: {results['innovation']['score']}%

قدم 3-5 توصيات محددة وعملية لتحسين الفكرة "{idea_data.get('title', '')}"
"""
        else:
            prompt = f"""
Based on evaluation results:
- Total Score: {results['totalScore']}%
- Impact: {results['impact']['score']}%
- Feasibility: {results['feasibility']['score']}%
- Innovation: {results['innovation']['score']}%

Provide 3-5 specific recommendations to improve the idea "{idea_data.get('title', '')}"
"""

        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt(language)},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=300
            )
            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            return "تعذر توليد التوصيات" if language == 'ar' else "Could not generate recommendations"

    def _generate_executive_summary(self, idea_data: Dict, results: Dict, model: str, language: str) -> str:
        """توليد الملخص التنفيذي"""

        if language == 'ar':
            prompt = f"""
اكتب ملخصاً تنفيذياً مختصراً (3-4 أسطر) لنتائج تقييم الفكرة:
"{idea_data.get('title', '')}"
النتيجة الإجمالية: {results['totalScore']}%
"""
        else:
            prompt = f"""
Write a brief executive summary (3-4 lines) for the evaluation of:
"{idea_data.get('title', '')}"
Total Score: {results['totalScore']}%
"""

        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt(language)},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=200
            )
            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"Error generating summary: {str(e)}")
            if language == 'ar':
                return f"حصلت الفكرة على تقييم {results['totalScore']}% مع إمكانيات للتطوير."
            else:
                return f"The idea scored {results['totalScore']}% with potential for improvement."

    def _generate_category_feedback(self, category: str, score: float, language: str) -> str:
        """توليد ملاحظات للفئة"""

        if language == 'ar':
            if score >= 80:
                return "أداء ممتاز في هذا المعيار"
            elif score >= 60:
                return "أداء جيد مع فرص للتحسين"
            elif score >= 40:
                return "أداء متوسط يحتاج لتطوير"
            else:
                return "يحتاج لتحسين جوهري"
        else:
            if score >= 80:
                return "Excellent performance in this criterion"
            elif score >= 60:
                return "Good performance with room for improvement"
            elif score >= 40:
                return "Average performance needs development"
            else:
                return "Needs significant improvement"

    def _generate_cache_key(self, idea_data: Dict, criterion: Dict, model: str, language: str) -> str:
        """توليد مفتاح الكاش"""

        key_data = f"{idea_data.get('id', '')}_{criterion['name']}_{model}_{language}"
        return f"ai_eval_{hashlib.md5(key_data.encode()).hexdigest()}"

    def _get_fallback_results(self, idea_data: Dict, criteria: Dict, error_msg: str) -> Dict:
        """نتائج احتياطية في حالة الفشل"""

        logger.warning(f"Using fallback results: {error_msg}")

        return {
            'totalScore': 65.0,
            'impact': {
                'weight': criteria['impact']['weight'],
                'score': 65.0,
                'subcriteria': [],
                'feedback': 'تم استخدام التقييم الافتراضي'
            },
            'feasibility': {
                'weight': criteria['feasibility']['weight'],
                'score': 65.0,
                'subcriteria': [],
                'feedback': 'تم استخدام التقييم الافتراضي'
            },
            'innovation': {
                'weight': criteria['innovation']['weight'],
                'score': 65.0,
                'subcriteria': [],
                'feedback': 'تم استخدام التقييم الافتراضي'
            },
            'recommendations': f'تعذر الحصول على تقييم كامل. السبب: {error_msg}',
            'executiveSummary': f'التقييم الافتراضي: 65%. {error_msg}'
        }