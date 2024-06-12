from django.db import models


class ExperimentPlannings(models.Model):
    m = models.DecimalField(max_digits=18, decimal_places=8)
    alpha = models.DecimalField(max_digits=8, decimal_places=8)

    class Meta:
        db_table = "experiment_plannings"


class Factors(models.Model):
    experiment_planning = models.ForeignKey(to=ExperimentPlannings, on_delete=models.CASCADE)
    factor_name = models.CharField(max_length=20)
    factor_value = models.DecimalField(max_digits=18, decimal_places=8)
    delta_name = models.CharField(max_length=20)
    delta_value = models.DecimalField(max_digits=18, decimal_places=8)

    class Meta:
        db_table = "factors"
