from django.db import models


class ExperimentPlannings(models.Model):
    m = models.FloatField()
    alpha = models.FloatField()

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
