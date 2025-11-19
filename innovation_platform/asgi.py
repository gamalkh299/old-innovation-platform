# innovation_platform/asgi.py
"""
ASGI config for innovation_platform project.
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'innovation_platform.settings')

application = get_asgi_application()