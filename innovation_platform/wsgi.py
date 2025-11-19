# innovation_platform/wsgi.py
"""
WSGI config for innovation_platform project.
"""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'innovation_platform.settings')

application = get_wsgi_application()
