"""
Django project initialization.
"""

# Initialize Dramatiq
try:
    import django_dramatiq
    django_dramatiq.setup()
except ImportError:
    pass
