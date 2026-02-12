import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from main.validators import CustomUsernameValidator


class CustomUser(AbstractUser):
    """
    Custom user model extending the default Django user.

    Attributes:
        username (str): A unique username with a maximum length of 20 characters.
            Must contain only letters, digits, and @/./+/_ characters.
        first_name (str): The user's first name, with a maximum length of 50 characters.
        study_group (str): A study group identifier with a maximum length of 10 characters.

    Meta:
        db_table (str): The database table name for the model is "auth_user".
    """

    username_validator = CustomUsernameValidator()

    username = models.CharField(
        _("username"),
        max_length=20,
        unique=True,
        help_text=_(
            "Required. 20 characters or fewer. Letters, digits and @/./+/_ only."
        ),
        validators=[username_validator],
    )
    first_name = models.CharField(_("first name"), max_length=50)
    study_group = models.CharField(max_length=10)

    class Meta:
        db_table = "auth_user"


class ExperimentPlannings(models.Model):
    """
    Model representing the settings for experiment planning.

    Attributes:
        m (float): The value of `m` parameter.
        alpha (float): The value of `alpha` parameter.
        dof (int): Degrees of freedom.

    Meta:
        db_table (str): The database table name for the model is "experiment_plannings".
    """

    m = models.FloatField()
    alpha = models.FloatField()
    dof = models.IntegerField()

    class Meta:
        db_table = "experiment_plannings"


class Factors(models.Model):
    """
    Model representing factors in an experiment planning.

    Attributes:
        experiment_planning (ExperimentPlannings): A foreign key linking to the experiment planning.
        factor_name (str): Name of the factor, with a maximum length of 20 characters.
        factor_value (float): Value of the factor.
        delta_name (str): Name of the delta parameter, with a maximum length of 20 characters.
        delta_value (float): Value of the delta parameter.

    Meta:
        db_table (str): The database table name for the model is "factors".
    """

    experiment_planning = models.ForeignKey(
        to=ExperimentPlannings, on_delete=models.CASCADE
    )
    factor_name = models.CharField(max_length=20)
    factor_value = models.FloatField()
    delta_name = models.CharField(max_length=20)
    delta_value = models.FloatField()

    class Meta:
        db_table = "factors"


class Exams(models.Model):
    """
    Model representing exams.

    Attributes:
        comment (str): A comment about the exam, with a maximum length of 30 characters.
        is_active (bool): Indicates whether the exam is active.

    Meta:
        db_table (str): The database table name for the model is "exams".
    """

    comment = models.CharField(max_length=30)
    is_active = models.BooleanField()

    class Meta:
        db_table = "exams"


class UserActions(models.Model):
    """
    Model representing user actions during regression analysis.

    Attributes:
        user (CustomUser): A foreign key linking to the custom user.
        attempt_num (int): The number of the user's attempt.
        completed_step_num (int): Индекс этапа в main.stages.STAGES (0=старт, 19=этап 18).
        completed_step_at (datetime): The timestamp when the step was completed.
        regression_analysis_type (str): The type of regression analysis. Choices are:
            - "EXPERIMENT_PLANNING"
            - "TRADITIONAL"
        exam (Exams): A foreign key linking to the exam (nullable).
        variant_num (int): The variant number of the task.
        score (decimal): The score obtained in the task (nullable).
        mistakes (int): The number of mistakes made (nullable).
        duration (int): Duration of the step in seconds (nullable).
        ip_address (str): IP address of the user (nullable).
        user_agent (str): Browser user agent string (nullable).

    Meta:
        db_table (str): The database table name for the model is "user_actions".
        indexes (list): List of database indexes:
            - idx_completed_step_at
            - idx_user_id_attempt_num
            - idx_regression_analysis_type
            - idx_reg_type_completed_step_at
    """

    class RegressionAnalysisType(models.TextChoices):
        """
        Enum for regression analysis types.
        """

        EXPERIMENT_PLANNING = "EXPERIMENT_PLANNING"
        TRADITIONAL = "TRADITIONAL"

    user = models.ForeignKey(to=CustomUser, on_delete=models.CASCADE)
    attempt_num = models.IntegerField()
    completed_step_num = models.IntegerField()
    completed_step_at = models.DateTimeField(auto_now_add=True)
    regression_analysis_type = models.CharField(
        max_length=50, choices=RegressionAnalysisType.choices
    )
    exam = models.ForeignKey(to=Exams, on_delete=models.CASCADE, null=True)
    variant_num = models.IntegerField()
    score = models.DecimalField(max_digits=6, decimal_places=2, null=True)
    mistakes = models.IntegerField(null=True)

    # Новые поля для аналитики
    duration = models.IntegerField(
        null=True, blank=True, help_text="Duration in seconds"
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "user_actions"
        indexes = [
            models.Index(fields=["completed_step_at"], name="idx_completed_step_at"),
            models.Index(
                fields=["user_id", "attempt_num"], name="idx_user_id_attempt_num"
            ),
            models.Index(
                fields=["regression_analysis_type"], name="idx_regression_analysis_type"
            ),
            models.Index(
                fields=["regression_analysis_type", "completed_step_at"],
                name="idx_reg_type_completed_step_at",
            ),
        ]


class UserInteractionLog(models.Model):
    """
    Model for detailed user interaction logging.

    Attributes:
        id (UUID): Unique identifier for the log entry.
        user (CustomUser): A foreign key linking to the user.
        session_id (UUID): Session identifier for grouping interactions.
        event_type (str): Type of event (click, focus, input, submit, etc).
        page (str): Page or view name where event occurred.
        element_id (str): HTML element ID (optional).
        element_type (str): Type of HTML element (button, input, etc).
        event_data (JSON): Additional event data as JSON.
        timestamp (datetime): When the event occurred.
        duration (int): Duration in milliseconds (for focus/input events).

    Meta:
        db_table (str): The database table name for the model is "user_interaction_logs".
        indexes (list): List of database indexes for performance.
    """

    class EventType(models.TextChoices):
        """Event type choices for better categorization."""

        CLICK = "CLICK", "Click"
        FOCUS = "FOCUS", "Focus"
        BLUR = "BLUR", "Blur"
        INPUT = "INPUT", "Input"
        SUBMIT = "SUBMIT", "Submit"
        PAGE_VIEW = "PAGE_VIEW", "Page View"
        PAGE_LEAVE = "PAGE_LEAVE", "Page Leave"
        SCROLL = "SCROLL", "Scroll"
        ERROR = "ERROR", "Error"
        HINT_VIEW = "HINT_VIEW", "Hint Viewed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        to=CustomUser, on_delete=models.CASCADE, related_name="interactions"
    )
    session_id = models.UUIDField(db_index=True)
    event_type = models.CharField(
        max_length=20, choices=EventType.choices, db_index=True
    )
    page = models.CharField(max_length=200, db_index=True)
    element_id = models.CharField(max_length=200, null=True, blank=True)
    element_type = models.CharField(max_length=50, null=True, blank=True)
    event_data = models.JSONField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    duration = models.IntegerField(
        null=True, blank=True, help_text="Duration in milliseconds"
    )

    class Meta:
        db_table = "user_interaction_logs"
        indexes = [
            models.Index(fields=["user", "timestamp"], name="idx_user_timestamp"),
            models.Index(
                fields=["session_id", "timestamp"], name="idx_session_timestamp"
            ),
            models.Index(
                fields=["event_type", "timestamp"], name="idx_event_timestamp"
            ),
            models.Index(fields=["page", "timestamp"], name="idx_page_timestamp"),
        ]
        ordering = ["-timestamp"]

    def __str__(self):
        return (
            f"{self.user.username} - {self.event_type} - {self.page} - {self.timestamp}"
        )


class UserAnalyticsSummary(models.Model):
    """
    Aggregated analytics summary for faster queries.
    Updated periodically by background task.

    Attributes:
        user (CustomUser): A foreign key linking to the user.
        date (date): Date for which statistics are aggregated.
        total_sessions (int): Number of sessions.
        total_interactions (int): Total number of interactions.
        total_time_spent (int): Total time spent in seconds.
        pages_visited (int): Number of unique pages visited.
        completed_steps (int): Number of steps completed.
        average_step_duration (float): Average duration per step.
        clicks_count (int): Total number of clicks.
        errors_count (int): Total number of errors.
        hints_viewed (int): Number of hints viewed.

    Meta:
        db_table (str): The database table name for the model is "user_analytics_summary".
    """

    user = models.ForeignKey(
        to=CustomUser, on_delete=models.CASCADE, related_name="analytics"
    )
    date = models.DateField(db_index=True)
    total_sessions = models.IntegerField(default=0)
    total_interactions = models.IntegerField(default=0)
    total_time_spent = models.IntegerField(default=0, help_text="Total time in seconds")
    pages_visited = models.IntegerField(default=0)
    completed_steps = models.IntegerField(default=0)
    average_step_duration = models.FloatField(null=True, blank=True)
    clicks_count = models.IntegerField(default=0)
    errors_count = models.IntegerField(default=0)
    hints_viewed = models.IntegerField(default=0)

    class Meta:
        db_table = "user_analytics_summary"
        unique_together = ["user", "date"]
        indexes = [
            models.Index(fields=["date"], name="idx_analytics_date"),
            models.Index(fields=["user", "date"], name="idx_analytics_user_date"),
        ]
        ordering = ["-date"]

    def __str__(self):
        return f"{self.user.username} - {self.date}"
