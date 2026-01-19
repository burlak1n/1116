"""
Django project initialization.
"""

# Initialize Dramatiq
try:
    import django_dramatiq
    # django-dramatiq auto-configures on import in newer versions
except ImportError:
    pass
