"""
Pytest configuration for Django tests.
"""
import os
import django
from django.conf import settings

# Set Django settings module if not already set
if not settings.configured:
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    django.setup()

# Use SQLite for tests if DATABASES is not configured
if 'test' in os.sys.argv or 'pytest' in os.sys.argv[0]:
    # Override database settings for tests to use SQLite
    from django.test.utils import override_settings
    import tempfile
    
    # Create temporary database file
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)
    
    # This will be applied via pytest-django's database setup
