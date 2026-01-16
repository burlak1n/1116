"""
APScheduler configuration for periodic tasks.
"""

import logging
import os

logger = logging.getLogger(__name__)

# Only import APScheduler if it's installed
try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    from django_apscheduler.jobstores import DjangoJobStore
    from django_apscheduler.models import DjangoJobExecution
    APSCHEDULER_AVAILABLE = True
except ImportError:
    APSCHEDULER_AVAILABLE = False
    logger.warning("APScheduler not available. Install with: pip install django-apscheduler")

# Import tasks
try:
    from main.tasks import aggregate_analytics, cleanup_old_logs
    TASKS_AVAILABLE = True
except ImportError:
    logger.warning("Dramatiq tasks not available")
    aggregate_analytics = None
    cleanup_old_logs = None
    TASKS_AVAILABLE = False


def start_scheduler():
    """Initialize and start the APScheduler."""
    if not APSCHEDULER_AVAILABLE:
        logger.warning("APScheduler not available, skipping scheduler initialization")
        return None
    
    if not TASKS_AVAILABLE:
        logger.warning("Tasks not available, skipping scheduler initialization")
        return None
    
    # Don't start scheduler in test mode
    if os.environ.get("DJANGO_SETTINGS_MODULE") == "backend.settings" and os.environ.get("TESTING"):
        logger.info("Skipping scheduler in test mode")
        return None
    
    try:
        scheduler = BackgroundScheduler()
        scheduler.add_jobstore(DjangoJobStore(), "default")
        
        # Daily analytics aggregation at 2:00 AM
        if aggregate_analytics:
            scheduler.add_job(
                lambda: aggregate_analytics.send(),
                trigger=CronTrigger(hour=2, minute=0),
                id="daily_analytics_aggregation",
                name="Daily analytics aggregation",
                replace_existing=True,
                max_instances=1,
            )
            logger.info("Scheduled daily analytics aggregation at 2:00 AM")
        
        # Weekly cleanup of old logs on Sunday at 3:00 AM
        if cleanup_old_logs:
            scheduler.add_job(
                lambda: cleanup_old_logs.send(days=90),
                trigger=CronTrigger(day_of_week="sun", hour=3, minute=0),
                id="weekly_log_cleanup",
                name="Weekly log cleanup",
                replace_existing=True,
                max_instances=1,
            )
            logger.info("Scheduled weekly log cleanup on Sunday at 3:00 AM")
        
        # Cleanup old job executions (keep last 100)
        if APSCHEDULER_AVAILABLE:
            scheduler.add_job(
                cleanup_old_job_executions,
                trigger=CronTrigger(day_of_week="mon", hour=1, minute=0),
                id="cleanup_old_job_executions",
                name="Cleanup old job executions",
                replace_existing=True,
            )
        
        scheduler.start()
        logger.info("APScheduler started")
        return scheduler
        
    except Exception as e:
        logger.error(f"Error starting APScheduler: {e}", exc_info=True)
        return None


def cleanup_old_job_executions():
    """Delete old job execution logs, keeping only the last 100."""
    if not APSCHEDULER_AVAILABLE:
        return
    try:
        DjangoJobExecution.objects.delete_old_job_executions(max_age=604800)  # 7 days
    except Exception as e:
        logger.error(f"Error cleaning up old job executions: {e}", exc_info=True)


# Global scheduler instance
scheduler = None
