# setup_users.py
# ضع هذا الملف في المجلد الرئيسي للمشروع وقم بتشغيله

import os
import sys
import django

# إعداد Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'innovation_platform.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.db import IntegrityError

User = get_user_model()


def create_users():
    """إنشاء المستخدمين التجريبيين"""

    users_data = [
        {
            'username': 'admin',
            'password': 'admin123',
            'email': 'admin@innovation.com',
            'first_name': 'مدير',
            'last_name': 'النظام',
            'role': 'admin',
            'job_title': 'مدير النظام',
            'department': 'تقنية المعلومات',
            'is_staff': True,
            'is_superuser': True,
        },
        {
            'username': 'executive1',
            'password': 'pass123',
            'email': 'executive@innovation.com',
            'first_name': 'أحمد',
            'last_name': 'المدير',
            'role': 'executive',
            'job_title': 'مدير تنفيذي للابتكار',
            'department': 'الابتكار والتطوير',
            'employee_id': 'EMP001',
        },
        {
            'username': 'committee1',
            'password': 'pass123',
            'email': 'committee@innovation.com',
            'first_name': 'فاطمة',
            'last_name': 'اللجنة',
            'role': 'committee',
            'job_title': 'عضو لجنة الابتكار',
            'department': 'البحث والتطوير',
            'employee_id': 'EMP002',
        },
        {
            'username': 'employee1',
            'password': 'pass123',
            'email': 'employee@innovation.com',
            'first_name': 'محمد',
            'last_name': 'الموظف',
            'role': 'employee',
            'job_title': 'محلل أعمال',
            'department': 'تطوير الأعمال',
            'employee_id': 'EMP003',
        },
    ]

    for user_data in users_data:
        username = user_data['username']
        password = user_data.pop('password')
        is_superuser = user_data.pop('is_superuser', False)

        try:
            # التحقق من وجود المستخدم
            if User.objects.filter(username=username).exists():
                print(f'❌ المستخدم {username} موجود بالفعل')
                user = User.objects.get(username=username)
                # تحديث البيانات
                for key, value in user_data.items():
                    setattr(user, key, value)
                user.save()
                print(f'✅ تم تحديث بيانات {username}')
            else:
                # إنشاء المستخدم
                if is_superuser:
                    user = User.objects.create_superuser(
                        username=username,
                        password=password,
                        email=user_data.pop('email'),
                        **user_data
                    )
                else:
                    user = User.objects.create_user(
                        username=username,
                        password=password,
                        **user_data
                    )
                print(f'✅ تم إنشاء المستخدم: {username} / {password}')

        except IntegrityError as e:
            print(f'❌ خطأ في إنشاء {username}: {e}')
        except Exception as e:
            print(f'❌ خطأ غير متوقع: {e}')

    print('\n' + '=' * 50)
    print('🎉 تم إنشاء جميع المستخدمين بنجاح!')
    print('=' * 50)
    print('\n📋 بيانات الدخول:')
    print('  مدير النظام: admin / admin123')
    print('  مدير تنفيذي: executive1 / pass123')
    print('  عضو لجنة: committee1 / pass123')
    print('  موظف: employee1 / pass123')
    print('=' * 50)


if __name__ == '__main__':
    create_users()