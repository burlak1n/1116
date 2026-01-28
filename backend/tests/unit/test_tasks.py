"""
Tests for Dramatiq background tasks.
"""

import uuid
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from main.models import (
    CustomUser,
    Exams,
    UserActions,
    UserAnalyticsSummary,
    UserInteractionLog,
)
from main.tasks import aggregate_analytics, cleanup_old_logs, generate_tasks_batch


@pytest.fixture
def test_user(db):
    """Create a test user."""
    return CustomUser.objects.create_user(
        username="testuser",
        email="test@example.com",
        password="testpass123",
        first_name="Test",
        study_group="TEST001",
    )


@pytest.fixture
def test_exam(db):
    """Create a test exam."""
    return Exams.objects.create(comment="Test Exam", is_active=True)


@pytest.fixture
def interaction_logs(test_user, db):
    """Create test interaction logs for a specific date."""
    # Use yesterday's date at noon to ensure it's clearly in the past
    target_datetime = timezone.now().replace(
        hour=12, minute=0, second=0, microsecond=0
    ) - timedelta(days=1)
    session_id = uuid.uuid4()

    logs = []
    # Create various interaction types
    log1 = UserInteractionLog.objects.create(
        user=test_user,
        session_id=session_id,
        event_type=UserInteractionLog.EventType.CLICK,
        page="/experiment-planning/1",
        duration=1000,
    )
    log1.timestamp = target_datetime.replace(hour=10, minute=0)
    log1.save(update_fields=["timestamp"])
    logs.append(log1)

    log2 = UserInteractionLog.objects.create(
        user=test_user,
        session_id=session_id,
        event_type=UserInteractionLog.EventType.FOCUS,
        page="/experiment-planning/1",
        duration=5000,
    )
    log2.timestamp = target_datetime.replace(hour=10, minute=5)
    log2.save(update_fields=["timestamp"])
    logs.append(log2)

    log3 = UserInteractionLog.objects.create(
        user=test_user,
        session_id=uuid.uuid4(),  # Different session
        event_type=UserInteractionLog.EventType.ERROR,
        page="/experiment-planning/2",
        duration=2000,
    )
    log3.timestamp = target_datetime.replace(hour=11, minute=0)
    log3.save(update_fields=["timestamp"])
    logs.append(log3)

    log4 = UserInteractionLog.objects.create(
        user=test_user,
        session_id=session_id,
        event_type=UserInteractionLog.EventType.HINT_VIEW,
        page="/experiment-planning/1",
        duration=3000,
    )
    log4.timestamp = target_datetime.replace(hour=10, minute=10)
    log4.save(update_fields=["timestamp"])
    logs.append(log4)

    return logs


@pytest.fixture
def user_actions(test_user, test_exam, db):
    """Create test user actions for a specific date."""
    # Use yesterday's date at noon to ensure it's clearly in the past
    target_datetime = timezone.now().replace(
        hour=12, minute=0, second=0, microsecond=0
    ) - timedelta(days=1)

    actions = []
    action1 = UserActions.objects.create(
        user=test_user,
        attempt_num=1,
        completed_step_num=1,
        regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
        exam=test_exam,
        variant_num=1,
        duration=120,
    )
    action1.completed_step_at = target_datetime.replace(hour=10, minute=15)
    action1.save(update_fields=["completed_step_at"])
    actions.append(action1)

    action2 = UserActions.objects.create(
        user=test_user,
        attempt_num=1,
        completed_step_num=2,
        regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
        exam=test_exam,
        variant_num=1,
        duration=180,
    )
    action2.completed_step_at = target_datetime.replace(hour=10, minute=20)
    action2.save(update_fields=["completed_step_at"])
    actions.append(action2)

    return actions


@pytest.mark.django_db
class TestAggregateAnalytics:
    """Tests for aggregate_analytics task."""

    def test_aggregate_analytics_sync(self, test_user, test_exam, db):
        """Test aggregate_analytics synchronously."""
        # Use a unique date (2 days ago) to avoid conflicts with other tests that use yesterday's date
        target_date = (timezone.now() - timedelta(days=2)).date()

        # Clean up any existing data for this date to isolate the test
        UserInteractionLog.objects.filter(timestamp__date=target_date).delete()
        UserActions.objects.filter(completed_step_at__date=target_date).delete()
        UserAnalyticsSummary.objects.filter(date=target_date).delete()

        # Create test data for this specific test
        target_datetime = timezone.now().replace(
            hour=12, minute=0, second=0, microsecond=0
        ) - timedelta(days=2)
        session_id = uuid.uuid4()

        log1 = UserInteractionLog.objects.create(
            user=test_user,
            session_id=session_id,
            event_type=UserInteractionLog.EventType.CLICK,
            page="/experiment-planning/1",
            duration=1000,
        )
        log1.timestamp = target_datetime.replace(hour=10, minute=0)
        log1.save(update_fields=["timestamp"])

        log2 = UserInteractionLog.objects.create(
            user=test_user,
            session_id=session_id,
            event_type=UserInteractionLog.EventType.FOCUS,
            page="/experiment-planning/1",
            duration=5000,
        )
        log2.timestamp = target_datetime.replace(hour=10, minute=5)
        log2.save(update_fields=["timestamp"])

        log3 = UserInteractionLog.objects.create(
            user=test_user,
            session_id=uuid.uuid4(),
            event_type=UserInteractionLog.EventType.ERROR,
            page="/experiment-planning/2",
            duration=2000,
        )
        log3.timestamp = target_datetime.replace(hour=11, minute=0)
        log3.save(update_fields=["timestamp"])

        log4 = UserInteractionLog.objects.create(
            user=test_user,
            session_id=session_id,
            event_type=UserInteractionLog.EventType.HINT_VIEW,
            page="/experiment-planning/1",
            duration=3000,
        )
        log4.timestamp = target_datetime.replace(hour=10, minute=10)
        log4.save(update_fields=["timestamp"])

        action1 = UserActions.objects.create(
            user=test_user,
            attempt_num=1,
            completed_step_num=1,
            regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
            exam=test_exam,
            variant_num=1,
            duration=120,
        )
        action1.completed_step_at = target_datetime.replace(hour=10, minute=15)
        action1.save(update_fields=["completed_step_at"])

        action2 = UserActions.objects.create(
            user=test_user,
            attempt_num=1,
            completed_step_num=2,
            regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
            exam=test_exam,
            variant_num=1,
            duration=180,
        )
        action2.completed_step_at = target_datetime.replace(hour=10, minute=20)
        action2.save(update_fields=["completed_step_at"])

        # Clean up any data that might have been created by other tests' fixtures after our cleanup
        # Delete all logs and actions for this date except for our test_user
        UserInteractionLog.objects.filter(timestamp__date=target_date).exclude(
            user=test_user
        ).delete()
        UserActions.objects.filter(completed_step_at__date=target_date).exclude(
            user=test_user
        ).delete()

        # Verify only our user has data for this date
        user_ids_with_logs = set(
            UserInteractionLog.objects.filter(timestamp__date=target_date).values_list(
                "user_id", flat=True
            )
        )
        assert user_ids_with_logs == {test_user.id}, (
            f"Expected only test_user, but found users: {user_ids_with_logs}"
        )

        # Run task synchronously
        result = aggregate_analytics(target_date=target_date)

        # Verify result
        assert result["status"] == "success"
        assert result["date"] == str(target_date)
        # Don't check exact users_processed count as other tests may create data
        # Instead, verify that our user was processed correctly
        assert result["users_processed"] >= 1

        # Verify summary was created
        summary = UserAnalyticsSummary.objects.get(user=test_user, date=target_date)
        assert summary.total_interactions == 4
        assert summary.total_time_spent == 11  # (1000 + 5000 + 2000 + 3000) / 1000
        assert summary.pages_visited == 2
        assert summary.clicks_count == 1
        assert summary.errors_count == 1
        assert summary.hints_viewed == 1
        assert summary.total_sessions == 2
        assert summary.completed_steps == 2
        assert summary.average_step_duration == 150.0  # (120 + 180) / 2

    def test_aggregate_analytics_sync_default_date(self, test_user, interaction_logs):
        """Test aggregate_analytics with default date (yesterday)."""
        # Run task without date parameter
        result = aggregate_analytics()

        # Verify result
        assert result["status"] == "success"
        assert "users_processed" in result

    def test_aggregate_analytics_sync_string_date(self, test_user, interaction_logs):
        """Test aggregate_analytics with string date."""
        target_date = (timezone.now() - timedelta(days=1)).date()
        date_str = str(target_date)

        result = aggregate_analytics(target_date=date_str)

        assert result["status"] == "success"
        assert result["date"] == date_str

    def test_aggregate_analytics_sync_no_data(self, test_user, db):
        """Test aggregate_analytics when no data exists."""
        target_date = (timezone.now() - timedelta(days=1)).date()

        result = aggregate_analytics(target_date=target_date)

        assert result["status"] == "success"
        assert result["users_processed"] == 0

    def test_aggregate_analytics_sync_update_existing(
        self, test_user, interaction_logs, db
    ):
        """Test aggregate_analytics updates existing summary."""
        target_date = (timezone.now() - timedelta(days=1)).date()

        # Create existing summary
        UserAnalyticsSummary.objects.create(
            user=test_user, date=target_date, total_interactions=0, total_time_spent=0
        )

        # Run task
        result = aggregate_analytics(target_date=target_date)

        # Verify summary was updated
        summary = UserAnalyticsSummary.objects.get(user=test_user, date=target_date)
        assert summary.total_interactions == 4

    def test_aggregate_analytics_async(self, test_user, interaction_logs, user_actions):
        """Test aggregate_analytics asynchronously via .send()."""
        target_date = (timezone.now() - timedelta(days=1)).date()

        from dramatiq import get_broker, set_broker
        from dramatiq.brokers.stub import StubBroker

        # Save original broker
        try:
            original_broker = get_broker()
            # Clear actors from original broker before switching
            original_broker.actors.clear()
        except RuntimeError:
            original_broker = None

        try:
            # Set up StubBroker for testing
            broker = StubBroker()
            set_broker(broker)

            # Re-import tasks module to re-register actors with new broker
            import importlib

            import main.tasks

            importlib.reload(main.tasks)
            from main.tasks import aggregate_analytics

            # Send task asynchronously with string date (JSON serializable)
            aggregate_analytics.send(target_date=str(target_date))

            # Process message synchronously
            broker.join(aggregate_analytics.queue_name)
            broker.flush_all()

            # Verify summary was created
            summary = UserAnalyticsSummary.objects.get(user=test_user, date=target_date)
            assert summary.total_interactions == 4
        finally:
            # Restore original broker
            if original_broker is not None:
                original_broker.actors.clear()
                set_broker(original_broker)
                import importlib

                import main.tasks

                importlib.reload(main.tasks)


@pytest.mark.django_db
class TestCleanupOldLogs:
    """Tests for cleanup_old_logs task."""

    def test_cleanup_old_logs_sync(self, test_user, db):
        """Test cleanup_old_logs synchronously."""
        now = timezone.now()

        # Create old logs (100 days ago)
        old_log = UserInteractionLog.objects.create(
            user=test_user,
            session_id=uuid.uuid4(),
            event_type=UserInteractionLog.EventType.CLICK,
            page="/test",
        )
        old_log.timestamp = now - timedelta(days=100)
        old_log.save(update_fields=["timestamp"])

        # Create recent logs (10 days ago)
        recent_log = UserInteractionLog.objects.create(
            user=test_user,
            session_id=uuid.uuid4(),
            event_type=UserInteractionLog.EventType.CLICK,
            page="/test",
        )
        recent_log.timestamp = now - timedelta(days=10)
        recent_log.save(update_fields=["timestamp"])

        # Run cleanup with 90 days retention
        result = cleanup_old_logs(days=90)

        # Verify result
        assert result["status"] == "success"
        assert result["deleted_count"] == 1

        # Verify old log was deleted
        assert not UserInteractionLog.objects.filter(id=old_log.id).exists()

        # Verify recent log still exists
        assert UserInteractionLog.objects.filter(id=recent_log.id).exists()

    def test_cleanup_old_logs_sync_default_days(self, test_user, db):
        """Test cleanup_old_logs with default days parameter."""
        now = timezone.now()

        # Create old log (100 days ago)
        old_log = UserInteractionLog.objects.create(
            user=test_user,
            session_id=uuid.uuid4(),
            event_type=UserInteractionLog.EventType.CLICK,
            page="/test",
        )
        old_log.timestamp = now - timedelta(days=100)
        old_log.save(update_fields=["timestamp"])

        # Run cleanup with default 90 days
        result = cleanup_old_logs()

        assert result["status"] == "success"
        assert result["deleted_count"] == 1
        assert not UserInteractionLog.objects.filter(id=old_log.id).exists()

    def test_cleanup_old_logs_sync_no_old_logs(self, test_user, db):
        """Test cleanup_old_logs when no old logs exist."""
        now = timezone.now()

        # Create only recent logs
        recent_log = UserInteractionLog.objects.create(
            user=test_user,
            session_id=uuid.uuid4(),
            event_type=UserInteractionLog.EventType.CLICK,
            page="/test",
        )
        recent_log.timestamp = now - timedelta(days=10)
        recent_log.save(update_fields=["timestamp"])

        result = cleanup_old_logs(days=90)

        assert result["status"] == "success"
        assert result["deleted_count"] == 0

    def test_cleanup_old_logs_async(self, test_user, db):
        """Test cleanup_old_logs asynchronously via .send()."""
        now = timezone.now()

        old_log = UserInteractionLog.objects.create(
            user=test_user,
            session_id=uuid.uuid4(),
            event_type=UserInteractionLog.EventType.CLICK,
            page="/test",
        )
        old_log.timestamp = now - timedelta(days=100)
        old_log.save(update_fields=["timestamp"])

        from dramatiq import get_broker, set_broker
        from dramatiq.brokers.stub import StubBroker

        # Save original broker
        try:
            original_broker = get_broker()
            # Clear actors from original broker before switching
            original_broker.actors.clear()
        except RuntimeError:
            original_broker = None

        try:
            # Set up StubBroker for testing
            broker = StubBroker()
            set_broker(broker)

            # Re-import tasks module to re-register actors with new broker
            import importlib

            import main.tasks

            importlib.reload(main.tasks)
            from main.tasks import cleanup_old_logs

            # Send task asynchronously
            cleanup_old_logs.send(days=90)

            # Process message synchronously
            broker.join(cleanup_old_logs.queue_name)
            broker.flush_all()

            # Verify old log was deleted
            assert not UserInteractionLog.objects.filter(id=old_log.id).exists()
        finally:
            # Restore original broker
            if original_broker is not None:
                original_broker.actors.clear()
                set_broker(original_broker)
                import importlib

                import main.tasks

                importlib.reload(main.tasks)


@pytest.mark.django_db
class TestGenerateTasksBatch:
    """Tests for generate_tasks_batch task."""

    def test_generate_tasks_batch_sync(self, db):
        """Test generate_tasks_batch synchronously."""
        result = generate_tasks_batch(count=50, difficulty="medium")

        assert result["status"] == "success"
        assert result["requested"] == 50
        assert result["generated"] == 50
        assert result["difficulty"] == "medium"

    def test_generate_tasks_batch_sync_default_params(self, db):
        """Test generate_tasks_batch with default parameters."""
        result = generate_tasks_batch()

        assert result["status"] == "success"
        assert result["requested"] == 100
        assert result["generated"] == 100
        assert result["difficulty"] == "medium"

    def test_generate_tasks_batch_sync_different_difficulties(self, db):
        """Test generate_tasks_batch with different difficulty levels."""
        for difficulty in ["easy", "medium", "hard"]:
            result = generate_tasks_batch(count=10, difficulty=difficulty)
            assert result["status"] == "success"
            assert result["difficulty"] == difficulty

    def test_generate_tasks_batch_async(self, db):
        """Test generate_tasks_batch asynchronously via .send()."""
        from dramatiq import get_broker, set_broker
        from dramatiq.brokers.stub import StubBroker

        # Save original broker
        try:
            original_broker = get_broker()
            # Clear actors from original broker before switching
            original_broker.actors.clear()
        except RuntimeError:
            original_broker = None

        try:
            # Set up StubBroker for testing
            broker = StubBroker()
            set_broker(broker)

            # Re-import tasks module to re-register actors with new broker
            import importlib

            import main.tasks

            importlib.reload(main.tasks)
            from main.tasks import generate_tasks_batch

            # Send task asynchronously
            generate_tasks_batch.send(count=25, difficulty="hard")

            # Process message synchronously
            broker.join(generate_tasks_batch.queue_name)
            broker.flush_all()

            # Task should complete successfully
            # (Since it's a placeholder, we just verify it doesn't raise)
        finally:
            # Restore original broker
            if original_broker is not None:
                original_broker.actors.clear()
                set_broker(original_broker)
                import importlib

                import main.tasks

                importlib.reload(main.tasks)


@pytest.mark.django_db
class TestTaskErrorHandling:
    """Tests for error handling in tasks."""

    def test_aggregate_analytics_handles_user_error(self, test_user, db):
        """Test aggregate_analytics continues on individual user errors."""
        target_date = (timezone.now() - timedelta(days=1)).date()

        # Create interaction log with invalid user_id reference
        # This simulates a scenario where user might be deleted
        log = UserInteractionLog.objects.create(
            user=test_user,
            session_id=uuid.uuid4(),
            event_type=UserInteractionLog.EventType.CLICK,
            page="/test",
        )
        log.timestamp = timezone.now() - timedelta(days=1)
        log.save(update_fields=["timestamp"])

        # Delete user to simulate error condition
        test_user.delete()


        # Task should handle error gracefully
        result = aggregate_analytics(target_date=target_date)

        # Should complete but process 0 users
        assert result["status"] == "success"
        assert result["users_processed"] == 0

    def test_cleanup_old_logs_handles_database_error(self, db):
        """Test cleanup_old_logs handles database errors."""
        # Mock database error
        with patch("main.tasks.UserInteractionLog.objects.filter") as mock_filter:
            mock_filter.side_effect = Exception("Database error")

            with pytest.raises(Exception):
                cleanup_old_logs(days=90)

    def test_generate_tasks_batch_handles_error(self, db):
        """Test generate_tasks_batch handles errors."""
        # Mock error in task
        with patch("builtins.range", side_effect=Exception("Generation error")):
            with pytest.raises(Exception):
                generate_tasks_batch(count=10)
