import itertools

from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required

from main.decorators import check_variant_number, get_experiment_data
from main.models import Factors, ExperimentPlannings
from main.services import is_model_appropriate, make_experiments_results_matrix, make_initial_results_matrix, \
    calculate_stage5, lists_to_dict, dict_to_lists, get_grubbs_criterion, get_fisher, get_grubbs_matrix


def home(request):
    """
    This is the home page view.
    """
    return render(request, "home.html")


@login_required
def user_profile(request):
    """
    Display user profile information.

    Requires the user to be authenticated. Redirects to login page if the user is not authenticated.

    **Template:**

    :template:`account/profile.html`
    """

    experiment_planning = ExperimentPlannings.objects.order_by("?").first()
    if experiment_planning:
        request.session["variant_number"] = experiment_planning.id

    return render(request, "account/profile.html", {
        "user": request.user
    })


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_1(request):
    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/1.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_2(request):
    if request.method == "POST":
        true_factors = request.factors.exclude(delta_value=0)

        true_central_values = [factor.factor_value for factor in true_factors]
        true_deltas = [factor.delta_value for factor in true_factors]
        true_positive_levels = [central_value + delta for central_value, delta in zip(true_central_values, true_deltas)]
        true_negative_levels = [central_value - delta for central_value, delta in zip(true_central_values, true_deltas)]

        central_values = [float(val) if val else None for val in request.POST.getlist("central")]
        variation_intervals = [float(val) if val else None for val in request.POST.getlist("variation_interval")]
        positive_levels = [float(val) if val else None for val in request.POST.getlist("positive_level")]
        negative_levels = [float(val) if val else None for val in request.POST.getlist("negative_level")]

        response = {
            "central": [val == ref for val, ref in zip(central_values, true_central_values)],
            "variation_interval": [val == ref for val, ref in zip(variation_intervals, true_deltas)],
            "positive_level": [val == ref for val, ref in zip(positive_levels, true_positive_levels)],
            "negative_level": [val == ref for val, ref in zip(negative_levels, true_negative_levels)]
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/2.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_3(request):
    if request.method == "POST":
        factors_num = request.factors.exclude(delta_value=0).count()
        true_experiments_amt = 2 ** factors_num
        true_m = request.experiment_planning.m

        is_model_good = is_model_appropriate(
            model=request.POST.get("model"),
            experiments_amt=true_experiments_amt,
            degrees_of_freedom=3
        )  # TODO: get degrees of freedom from db depending on variant?
        if is_model_good:
            pass  # TODO: save to db or (better) define which option the user has selected

        response = {
            "experiments_amt": str(true_experiments_amt) == request.POST.get("experiments_amt"),
            "m": str(int(true_m)) == request.POST.get("m"),
            "model": is_model_good
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/3.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_4(request):
    initial_results_matrix = make_initial_results_matrix()

    if request.method == "POST":
        values = [-1, 1]
        combinations = list(itertools.product(values, repeat=3))  # TODO: change 3 to variable?

        true_x0 = [1 for _ in range(2 ** 3)]
        true_x1 = [comb[0] for comb in combinations]
        true_x2 = [comb[1] for comb in combinations]
        true_x3 = [comb[2] for comb in combinations]
        true_x1x2 = list(x1 * x2 for x1, x2 in zip(true_x1, true_x2))
        true_x1x3 = [None for _ in range(2 ** 3)]
        true_x2x3 = [None for _ in range(2 ** 3)]
        true_x1x2x3 = [None for _ in range(2 ** 3)]
        model_matrix = {
            "true_x0": true_x0,
            "true_x1": true_x1,
            "true_x2": true_x2,
            "true_x3": true_x3,
            "true_x1x2": true_x1x2,
            "true_x1x3": true_x1x3,
            "true_x2x3": true_x2x3,
            "true_x1x2x3": true_x1x2x3,
        }

        true_experiments_results_matrix = make_experiments_results_matrix(initial_results_matrix, model_matrix)

        response = {
            "x0": [float(val) == ref if val else ref is None for val, ref in zip(request.POST.getlist("x0"), true_x0)],
            "x1": [float(val) == ref if val else ref is None for val, ref in zip(request.POST.getlist("x1"), true_x1)],
            "x2": [float(val) == ref if val else ref is None for val, ref in zip(request.POST.getlist("x2"), true_x2)],
            "x3": [float(val) == ref if val else ref is None for val, ref in zip(request.POST.getlist("x3"), true_x3)],
            "x1x2": [float(val) == ref if val else ref is None for val, ref in
                     zip(request.POST.getlist("x1x2"), true_x1x2)],
            "x1x3": [float(val) == ref if val else ref is None for val, ref in
                     zip(request.POST.getlist("x1x3"), true_x1x3)],
            "x2x3": [float(val) == ref if val else ref is None for val, ref in
                     zip(request.POST.getlist("x2x3"), true_x2x3)],
            "x1x2x3": [float(val) == ref if val else ref is None for val, ref in
                       zip(request.POST.getlist("x1x2x3"), true_x1x2x3)],
            "y1": [float(val) == ref if val else ref is None for val, ref in
                   zip(request.POST.getlist("y1"), true_experiments_results_matrix["y1"])],
            "y2": [float(val) == ref if val else ref is None for val, ref in
                   zip(request.POST.getlist("y2"), true_experiments_results_matrix["y2"])],
            "y3": [float(val) == ref if val else ref is None for val, ref in
                   zip(request.POST.getlist("y3"), true_experiments_results_matrix["y3"])],
            "y4": [float(val) == ref if val else ref is None for val, ref in
                   zip(request.POST.getlist("y4"), true_experiments_results_matrix["y4"])],
            "y5": [float(val) == ref if val else ref is None for val, ref in
                   zip(request.POST.getlist("y5"), true_experiments_results_matrix["y5"])],
            "y6": [float(val) == ref if val else ref is None for val, ref in
                   zip(request.POST.getlist("y6"), true_experiments_results_matrix["y6"])],
            "y7": [float(val) == ref if val else ref is None for val, ref in
                   zip(request.POST.getlist("y7"), true_experiments_results_matrix["y7"])],
            "y8": [float(val) == ref if val else ref is None for val, ref in
                   zip(request.POST.getlist("y8"), true_experiments_results_matrix["y8"])],
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "initial_results_matrix": initial_results_matrix,
        "planning_matrix_columns": ["x0", "x1", "x2", "x3", "x1x2", "x1x3", "x2x3", "x1x2x3"],
        "experiment_results": ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"],
    }
    return render(request, "experiment_planning/4.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_5(request):
    true_exp_results = make_experiments_results_matrix({}, {})

    if request.method == "POST":
        true_exp_results_lists = dict_to_lists(true_exp_results, 8)
        calculated_lists_matrix = calculate_stage5(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)
        true_dict = lists_to_dict(calculated_lists_matrix, ["y_avg", "s2", "s", "u_min", "u_max"])
        print("true dict:", true_dict)

        response = {
            "stage5_y_avg": [float(val) == ref if val != "" else ref is None for val, ref in
                             zip(request.POST.getlist("stage5_y_avg"), true_dict["y_avg"])],
            "stage5_s2": [float(val) == ref if val != "" else ref is None for val, ref in
                          zip(request.POST.getlist("stage5_s2"), true_dict["s2"])],
            "stage5_s": [float(val) == ref if val != "" else ref is None for val, ref in
                         zip(request.POST.getlist("stage5_s"), true_dict["s"])],
            "stage5_u_min": [float(val) == ref if val != "" else ref is None for val, ref in
                             zip(request.POST.getlist("stage5_u_min"), true_dict["u_min"])],
            "stage5_u_max": [float(val) == ref if val != "" else ref is None for val, ref in
                             zip(request.POST.getlist("stage5_u_max"), true_dict["u_max"])],
        }

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "experiments_result_matrix": true_exp_results,
        "calculation_matrix_inactive_columns": ["stage5_" + el for el in
                                                ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"]],
        "calculation_matrix_columns": ["stage5_" + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    }
    return render(request, "experiment_planning/5.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_6(request):
    true_exp_results = make_experiments_results_matrix({}, {})
    true_exp_results_lists = dict_to_lists(true_exp_results, 8)
    calculated_lists_matrix = calculate_stage5(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)
    true_dict = lists_to_dict(calculated_lists_matrix, ["y_avg", "s2", "s", "u_min", "u_max"])

    if request.method == "POST":
        true_u_table_value = get_grubbs_criterion(
            m=request.experiment_planning.m,
            alpha=request.experiment_planning.alpha
        )
        response = {
            "stage6_u_table_value": [float(val) == ref if val != "" else ref is None for val, ref in
                              zip(request.POST.getlist("stage6_u_table_value"), [true_u_table_value])]
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "calculated_values": true_dict,
        "grubbs_matrix": get_grubbs_matrix(),
    }
    return render(request, "experiment_planning/6.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_7(request):
    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/7.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_8(request):
    if request.method == "POST":
        true_fisher = get_fisher(row=3, col=3, alpha=0.05)
        response = {
            "stage8_fisher": [float(val) == ref if val != "" else ref is None for val, ref in
                                     zip(request.POST.getlist("stage8_fisher"), [true_fisher])]
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/8.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_9(request):
    if request.method == "POST":
        response = {

        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/9.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_10(request):
    if request.method == "POST":
        response = {

        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/10.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_11(request):
    if request.method == "POST":
        response = {

        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/11.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_12(request):
    if request.method == "POST":
        response = {

        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/12.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_13(request):
    if request.method == "POST":
        response = {

        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/13.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_14(request):
    if request.method == "POST":
        response = {

        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/14.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_15(request):
    if request.method == "POST":
        response = {

        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/15.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_16(request):
    if request.method == "POST":
        response = {

        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/16.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_17(request):
    if request.method == "POST":
        response = {

        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
    }
    return render(request, "experiment_planning/17.html", context)
