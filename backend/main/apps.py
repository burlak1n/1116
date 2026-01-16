from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)


class MainConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "main"

    def ready(self):
        """Initialize scheduler when Django is ready."""
        # Only start scheduler if not in migration mode and not in worker
        import sys
        is_worker = "rundramatiq" in sys.argv or "dramatiq" in sys.argv
        is_migration = "migrate" in sys.argv or "makemigrations" in sys.argv
        
        if not is_worker and not is_migration:
            try:
                from main.scheduler import start_scheduler
                start_scheduler()
                logger.info("APScheduler initialized")
            except Exception as e:
                logger.warning(f"Could not start scheduler: {e}")
