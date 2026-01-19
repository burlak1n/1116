"""
Dramatiq tasks for background processing.
"""

import logging
from datetime import date, timedelta
from django.utils import timezone
from django.db.models import Count, Avg, Sum, Q
from django.db import transaction

from main.models import UserInteractionLog, UserAnalyticsSummary, UserActions

logger = logging.getLogger(__name__)

# Import dramatiq after Django setup
try:
    import dramatiq
    # Use standard dramatiq.actor for better test compatibility
    actor = dramatiq.actor
except ImportError:
    # Fallback for when dramatiq is not installed
    def actor(*args, **kwargs):
        def decorator(func):
            return func
        return decorator
    dramatiq = None


@actor(max_retries=3, time_limit=300000)  # 5 minutes
def aggregate_analytics(target_date=None):
    """
    Aggregate analytics data for a specific date.
    Creates or updates UserAnalyticsSummary records.
    
    Args:
        target_date: Date object or None (defaults to yesterday)
    """
    if target_date is None:
        target_date = (timezone.now() - timedelta(days=1)).date()
    
    if isinstance(target_date, str):
        target_date = date.fromisoformat(target_date)
    
    logger.info(f"Starting analytics aggregation for {target_date}")
    
    try:
        # Get all users who had interactions on this date
        user_ids = (
            UserInteractionLog.objects.filter(timestamp__date=target_date)
            .values_list("user_id", flat=True)
            .distinct()
        )
        
        aggregated_count = 0
        
        for user_id in user_ids:
            try:
                # Get all logs for this user on this date
                logs = UserInteractionLog.objects.filter(
                    user_id=user_id,
                    timestamp__date=target_date
                )
                
                # Calculate metrics
                total_interactions = logs.count()
                total_time_spent = (
                    logs.aggregate(total=Sum("duration"))["total"] or 0
                ) // 1000  # Convert ms to seconds
                
                pages_visited = logs.values("page").distinct().count()
                clicks_count = logs.filter(event_type="CLICK").count()
                errors_count = logs.filter(event_type="ERROR").count()
                hints_viewed = logs.filter(event_type="HINT_VIEW").count()
                
                # Get unique sessions
                sessions = logs.values("session_id").distinct().count()
                
                # Get completed steps from UserActions
                completed_steps = UserActions.objects.filter(
                    user_id=user_id,
                    completed_step_at__date=target_date
                ).count()
                
                # Calculate average step duration
                step_durations = UserActions.objects.filter(
                    user_id=user_id,
                    completed_step_at__date=target_date,
                    duration__isnull=False
                ).aggregate(avg=Avg("duration"))["avg"]
                
                # Create or update summary
                summary, created = UserAnalyticsSummary.objects.update_or_create(
                    user_id=user_id,
                    date=target_date,
                    defaults={
                        "total_sessions": sessions,
                        "total_interactions": total_interactions,
                        "total_time_spent": total_time_spent,
                        "pages_visited": pages_visited,
                        "completed_steps": completed_steps,
                        "average_step_duration": step_durations,
                        "clicks_count": clicks_count,
                        "errors_count": errors_count,
                        "hints_viewed": hints_viewed,
                    }
                )
                
                aggregated_count += 1
                
            except Exception as e:
                logger.error(f"Error aggregating analytics for user {user_id}: {e}", exc_info=True)
                continue
        
        logger.info(f"Analytics aggregation completed: {aggregated_count} users processed for {target_date}")
        return {"status": "success", "date": str(target_date), "users_processed": aggregated_count}
        
    except Exception as e:
        logger.error(f"Error in aggregate_analytics: {e}", exc_info=True)
        raise


@actor(max_retries=2, time_limit=600000)  # 10 minutes
def cleanup_old_logs(days=90):
    """
    Delete old interaction logs older than specified days.
    
    Args:
        days: Number of days to keep logs (default: 90)
    """
    cutoff_date = timezone.now() - timedelta(days=days)
    logger.info(f"Starting cleanup of logs older than {cutoff_date}")
    
    try:
        deleted_count = UserInteractionLog.objects.filter(
            timestamp__lt=cutoff_date
        ).count()
        
        UserInteractionLog.objects.filter(
            timestamp__lt=cutoff_date
        ).delete()
        
        logger.info(f"Deleted {deleted_count} old log entries")
        return {"status": "success", "deleted_count": deleted_count, "cutoff_date": str(cutoff_date)}
        
    except Exception as e:
        logger.error(f"Error in cleanup_old_logs: {e}", exc_info=True)
        raise


@actor(max_retries=3, time_limit=1800000)  # 30 minutes
def generate_tasks_batch(count=100, difficulty="medium"):
    """
    Batch generation of tasks (placeholder for future implementation).
    
    Args:
        count: Number of tasks to generate
        difficulty: Difficulty level (easy/medium/hard)
    
    Returns:
        dict: Status and count of generated tasks
    """
    logger.info(f"Starting batch generation of {count} tasks with difficulty {difficulty}")
    
    try:
        # TODO: Implement actual task generation logic
        # This is a placeholder for task 4 implementation
        
        generated = 0
        # Placeholder logic
        for i in range(count):
            # Future implementation will generate actual tasks
            generated += 1
        
        logger.info(f"Generated {generated} tasks")
        return {
            "status": "success",
            "requested": count,
            "generated": generated,
            "difficulty": difficulty
        }
        
    except Exception as e:
        logger.error(f"Error in generate_tasks_batch: {e}", exc_info=True)
        raise
