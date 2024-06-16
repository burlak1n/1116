from django.shortcuts import redirect
from functools import wraps

from main.models import Factors, ExperimentPlannings


def check_variant_number(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        variant_number = request.session.get("variant_number")
        if not variant_number:
            return redirect("profile")
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def get_experiment_data(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        variant_number = request.session.get("variant_number")
        request.factors = Factors.objects.filter(experiment_planning=variant_number)
        request.experiment_planning = ExperimentPlannings.objects.filter(pk=variant_number).first()
        return view_func(request, *args, **kwargs)
    return _wrapped_view
