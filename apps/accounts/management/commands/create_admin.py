# management/commands/create_admin.py
# ضع هذا الملف في: apps/accounts/management/commands/create_admin.py

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import IntegrityError

User = get_user_model()


class Command(BaseCommand):
    help = 'إنشاء مستخدم مدير نظام افتراضي'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            default='admin',
            help='اسم المستخدم للمدير'
        )
        parser.add_argument(
            '--email',
            type=str,
            default='admin@innovation.com',
            help='البريد الإلكتروني للمدير'
        )
        parser.add_argument(
            '--password',
            type=str,
            default='admin123',
            help='كلمة المرور للمدير'
        )

    def handle(self, *args, **options):
        username = options['username']
        email = options['email']
        password = options['password']

        try:
            # التحقق من وجود المستخدم
            if User.objects.filter(username=username).exists():
                self.stdout.write(
                    self.style.WARNING(f'المستخدم {username} موجود بالفعل')
                )

                # تحديث المستخدم الموجود ليصبح مدير
                user = User.objects.get(username=username)
                user.role = 'admin'
                user.is_staff = True
                user.is_superuser = True
                user.save()

                self.stdout.write(
                    self.style.SUCCESS(f'تم تحديث {username} ليصبح مدير نظام')
                )
            else:
                # إنشاء مستخدم جديد
                user = User.objects.create_superuser(
                    username=username,
                    email=email,
                    password=password,
                    first_name='مدير',
                    last_name='النظام',
                    role='admin',
                    job_title='مدير النظام',
                    department='تقنية المعلومات',
                )

                self.stdout.write(
                    self.style.SUCCESS(f'تم إنشاء مدير النظام بنجاح!')
                )
                self.stdout.write(
                    self.style.SUCCESS(f'اسم المستخدم: {username}')
                )
                self.stdout.write(
                    self.style.SUCCESS(f'كلمة المرور: {password}')
                )

        except IntegrityError as e:
            self.stdout.write(
                self.style.ERROR(f'خطأ في إنشاء المستخدم: {e}')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'حدث خطأ غير متوقع: {e}')
            )

        # إنشاء مستخدمين تجريبيين من كل مستوى
        self.stdout.write(self.style.WARNING('\nإنشاء مستخدمين تجريبيين...'))

        # مدير تنفيذي ابتكار
        try:
            if not User.objects.filter(username='executive1').exists():
                User.objects.create_user(
                    username='executive1',
                    password='pass123',
                    email='executive@innovation.com',
                    first_name='أحمد',
                    last_name='المدير',
                    role='executive',
                    job_title='مدير تنفيذي للابتكار',
                    department='الابتكار والتطوير',
                    employee_id='EMP001',
                )
                self.stdout.write(
                    self.style.SUCCESS('تم إنشاء مدير تنفيذي: executive1 / pass123')
                )
        except:
            pass

        # عضو لجنة ابتكار
        try:
            if not User.objects.filter(username='committee1').exists():
                User.objects.create_user(
                    username='committee1',
                    password='pass123',
                    email='committee@innovation.com',
                    first_name='فاطمة',
                    last_name='اللجنة',
                    role='committee',
                    job_title='عضو لجنة الابتكار',
                    department='البحث والتطوير',
                    employee_id='EMP002',
                )
                self.stdout.write(
                    self.style.SUCCESS('تم إنشاء عضو لجنة: committee1 / pass123')
                )
        except:
            pass

        # موظف عادي
        try:
            if not User.objects.filter(username='employee1').exists():
                User.objects.create_user(
                    username='employee1',
                    password='pass123',
                    email='employee@innovation.com',
                    first_name='محمد',
                    last_name='الموظف',
                    role='employee',
                    job_title='محلل أعمال',
                    department='تطوير الأعمال',
                    employee_id='EMP003',
                )
                self.stdout.write(
                    self.style.SUCCESS('تم إنشاء موظف: employee1 / pass123')
                )
        except:
            pass

        self.stdout.write(
            self.style.SUCCESS('\n✅ تم إنشاء جميع المستخدمين التجريبيين بنجاح!')
        )