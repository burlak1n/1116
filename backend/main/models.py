from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from main.validators import CustomUsernameValidator


class CustomUser(AbstractUser):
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
    m = models.FloatField()
    alpha = models.FloatField()
    dof = models.IntegerField()

    class Meta:
        db_table = "experiment_plannings"


class Factors(models.Model):
    experiment_planning = models.ForeignKey(to=ExperimentPlannings, on_delete=models.CASCADE)
    factor_name = models.CharField(max_length=20)
    factor_value = models.FloatField()
    delta_name = models.CharField(max_length=20)
    delta_value = models.FloatField()

    class Meta:
        db_table = "factors"


class Exams(models.Model):
    comment = models.CharField(max_length=40)
    is_active = models.BooleanField()

    class Meta:
        db_table = "exams"


class UserActions(models.Model):
    class RegressionAnalysisType(models.TextChoices):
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
