from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from main.validators import CustomUsernameValidator


from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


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
        help_text=_("Required. 20 characters or fewer. Letters, digits and @/./+/_ only."),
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
    experiment_planning = models.ForeignKey(to=ExperimentPlannings, on_delete=models.CASCADE)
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
        completed_step_num (int): The number of steps completed in the analysis.
        completed_step_at (datetime): The timestamp when the step was completed.
        regression_analysis_type (str): The type of regression analysis. Choices are:
            - "EXPERIMENT_PLANNING"
            - "TRADITIONAL"
        exam (Exams): A foreign key linking to the exam (nullable).
        variant_num (int): The variant number of the task.
        score (decimal): The score obtained in the task (nullable).
        mistakes (int): The number of mistakes made (nullable).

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
    regression_analysis_type = models.CharField(max_length=50, choices=RegressionAnalysisType.choices)
    exam = models.ForeignKey(to=Exams, on_delete=models.CASCADE, null=True)
    variant_num = models.IntegerField()
    score = models.DecimalField(max_digits=6, decimal_places=2, null=True)
    mistakes = models.IntegerField(null=True)

    class Meta:
        db_table = "user_actions"
        indexes = [
            models.Index(fields=["completed_step_at"], name="idx_completed_step_at"),
            models.Index(fields=["user_id", "attempt_num"], name="idx_user_id_attempt_num"),
            models.Index(fields=["regression_analysis_type"], name="idx_regression_analysis_type"),
            models.Index(
                fields=["regression_analysis_type", "completed_step_at"],
                name="idx_reg_type_completed_step_at",
            ),
        ]

