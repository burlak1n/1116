import itertools

from django.http import JsonResponse
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from main.decorators import check_variant_number, get_experiment_data
from main.models import ExperimentPlannings
from main.services import is_model_appropriate, make_experiments_results_matrix, make_initial_results_matrix, \
    make_calculations, lists_to_dict, dict_to_lists, get_grubbs_criterion, get_fisher, get_grubbs_matrix, get_student, \
    get_specified_model, split_model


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
    prefix = "stage4_"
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

        true_experiments_results_matrix = make_experiments_results_matrix(initial_results_matrix, model_matrix,
                                                                          prefix=prefix)

        response = {
            prefix + "x0": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "x0"), true_x0)],
            prefix + "x1": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "x1"), true_x1)],
            prefix + "x2": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "x2"), true_x2)],
            prefix + "x3": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "x3"), true_x3)],
            prefix + "x1x2": [float(val) == ref if val else ref is None for val, ref in
                              zip(request.POST.getlist(prefix + "x1x2"), true_x1x2)],
            prefix + "x1x3": [float(val) == ref if val else ref is None for val, ref in
                              zip(request.POST.getlist(prefix + "x1x3"), true_x1x3)],
            prefix + "x2x3": [float(val) == ref if val else ref is None for val, ref in
                              zip(request.POST.getlist(prefix + "x2x3"), true_x2x3)],
            prefix + "x1x2x3": [float(val) == ref if val else ref is None for val, ref in
                                zip(request.POST.getlist(prefix + "x1x2x3"), true_x1x2x3)],
            prefix + "y1": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "y1"), true_experiments_results_matrix[prefix + "y1"])],
            prefix + "y2": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "y2"), true_experiments_results_matrix[prefix + "y2"])],
            prefix + "y3": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "y3"), true_experiments_results_matrix[prefix + "y3"])],
            prefix + "y4": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "y4"), true_experiments_results_matrix[prefix + "y4"])],
            prefix + "y5": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "y5"), true_experiments_results_matrix[prefix + "y5"])],
            prefix + "y6": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "y6"), true_experiments_results_matrix[prefix + "y6"])],
            prefix + "y7": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "y7"), true_experiments_results_matrix[prefix + "y7"])],
            prefix + "y8": [float(val) == ref if val else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "y8"), true_experiments_results_matrix[prefix + "y8"])],
        }
        return JsonResponse(response)

    planning_matrix_columns = ["x0", "x1", "x2", "x3", "x1x2", "x1x3", "x2x3", "x1x2x3"]
    experiment_results_columns = ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"]
    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "initial_results_matrix": initial_results_matrix,
        "planning_matrix_columns": planning_matrix_columns,
        "planning_matrix_columns_save_data": [prefix + col for col in planning_matrix_columns],
        "experiment_results_columns": experiment_results_columns,
        "experiment_results_columns_save_data": [prefix + col for col in experiment_results_columns],
    }
    return render(request, "experiment_planning/4.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_5(request):
    prefix = "stage5_"
    true_exp_results = make_experiments_results_matrix({}, {}, prefix=prefix)

    if request.method == "POST":
        true_exp_results_lists = dict_to_lists(true_exp_results, 8)
        calculations = make_calculations(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)
        true_calculated_values = lists_to_dict(calculations["calculated_lists_matrix"],
                                               ["y_avg", "s2", "s", "u_min", "u_max"])

        response = {
            prefix + "y_avg": [float(val) == ref if val != "" else ref is None for val, ref in
                               zip(request.POST.getlist(prefix + "y_avg"), true_calculated_values["y_avg"])],
            prefix + "s2": [float(val) == ref if val != "" else ref is None for val, ref in
                            zip(request.POST.getlist(prefix + "s2"), true_calculated_values["s2"])],
            prefix + "s": [float(val) == ref if val != "" else ref is None for val, ref in
                           zip(request.POST.getlist(prefix + "s"), true_calculated_values["s"])],
            prefix + "u_min": [float(val) == ref if val != "" else ref is None for val, ref in
                               zip(request.POST.getlist(prefix + "u_min"), true_calculated_values["u_min"])],
            prefix + "u_max": [float(val) == ref if val != "" else ref is None for val, ref in
                               zip(request.POST.getlist(prefix + "u_max"), true_calculated_values["u_max"])],
        }

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "y_columns": ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"],
        "experiments_result_matrix": true_exp_results,
        "calculation_matrix_inactive_columns": [prefix + el for el in
                                                ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"]],
        "calculation_matrix_columns": [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    }
    return render(request, "experiment_planning/5.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_6(request):
    prefix = "stage6_"
    true_exp_results = make_experiments_results_matrix({}, {}, prefix=prefix)
    true_exp_results_lists = dict_to_lists(true_exp_results, 8)
    calculations = make_calculations(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)
    calculated_values = lists_to_dict(
        calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]]
    )

    if request.method == "POST":
        true_u_table_value = get_grubbs_criterion(
            m=request.experiment_planning.m,
            alpha=request.experiment_planning.alpha
        )
        response = {
            prefix + "u_table_value": [float(val) == ref if val != "" else ref is None for val, ref in
                                       zip(request.POST.getlist(prefix + "u_table_value"), [true_u_table_value])]
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "calculated_values": calculated_values,
        "grubbs_matrix": get_grubbs_matrix(),
    }
    return render(request, "experiment_planning/6.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_7(request):
    prefix = "stage7_"
    true_exp_results = make_experiments_results_matrix({}, {}, prefix=prefix)
    true_exp_results_lists = dict_to_lists(true_exp_results, 8)
    calculations = make_calculations(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)
    calculated_values = lists_to_dict(
        calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]]
    )

    if request.method == "POST":
        response = {  # TODO: for now
            prefix + "y1": [True for _ in range(8)],
            prefix + "y2": [True for _ in range(8)],
            prefix + "y3": [True for _ in range(8)],
            prefix + "y4": [True for _ in range(8)],
            prefix + "y5": [True for _ in range(8)],
            prefix + "y6": [True for _ in range(8)],
            prefix + "y7": [True for _ in range(8)],
            prefix + "y8": [True for _ in range(8)],
            prefix + "y_avg": [True for _ in range(8)],
            prefix + "s2": [True for _ in range(8)],
            prefix + "s": [True for _ in range(8)],
            prefix + "u_min": [True for _ in range(8)],
            prefix + "u_max": [True for _ in range(8)],
            prefix + "u_table": [True],
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "experiments_result_matrix": true_exp_results,
        "y_columns": ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"],
        "calculated_values": calculated_values,
        "u_table": get_grubbs_criterion(
            m=request.experiment_planning.m,
            alpha=request.experiment_planning.alpha
        ),
    }
    return render(request, "experiment_planning/7.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_8(request):
    prefix = "stage8_"
    if request.method == "POST":
        true_fisher_table_value = get_fisher(row=3, col=3, alpha=request.experiment_planning.alpha)
        response = {
            prefix + "fisher": [float(val) == ref if val != "" else ref is None for val, ref in
                                zip(request.POST.getlist(prefix + "fisher"), [true_fisher_table_value])]
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "grubbs_matrix": get_grubbs_matrix(),  # TODO: temp
        "m": request.experiment_planning.m,
        "alpha": request.experiment_planning.alpha,
    }
    return render(request, "experiment_planning/8.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_9(request):
    prefix = "stage9_"
    true_exp_results = make_experiments_results_matrix({}, {}, prefix=prefix)
    true_exp_results_lists = dict_to_lists(true_exp_results, 8)
    calculations = make_calculations(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)
    calculated_values = lists_to_dict(
        calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]]
    )

    if request.method == "POST":
        is_homogenous_answer = "yes"  # TODO: temp
        given_fisher_value = request.POST.get(prefix + "fisher_value")
        response = {
            prefix + "fisher_value": float(given_fisher_value) == calculations[
                "fisher"] if given_fisher_value else False,
            prefix + "is_homogenous": request.POST.get(prefix + "is_homogenous") == is_homogenous_answer,
        }

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "experiments_result_matrix": true_exp_results,
        "y_columns": ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"],
        "calculated_values": calculated_values,
        "u_table": get_grubbs_criterion(
            m=request.experiment_planning.m,
            alpha=request.experiment_planning.alpha
        ),
        "f_table": get_fisher(row=3, col=3, alpha=request.experiment_planning.alpha),
    }
    return render(request, "experiment_planning/9.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_10(request):
    prefix = "stage10_"

    if request.method == "POST":
        true_exp_results = make_experiments_results_matrix({}, {}, prefix=prefix)
        true_exp_results_lists = dict_to_lists(true_exp_results, 8)
        calculations = make_calculations(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)

        response = {
            prefix + "model_coefficients": [float(val) == ref if val != "" else ref is None for val, ref in
                                            zip(
                                                request.POST.getlist(prefix + "model_coefficients"),
                                                calculations["model_coefficients"]
                                            )],
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "coefficient_names": ["a0", "a1", "a2", "a3", "a12"],
    }
    return render(request, "experiment_planning/10.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_11(request):
    prefix = "stage11_"
    true_exp_results = make_experiments_results_matrix({}, {}, prefix=prefix)
    true_exp_results_lists = dict_to_lists(true_exp_results, 8)
    calculations = make_calculations(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)
    calculated_values = lists_to_dict(
        calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]]
    )

    if request.method == "POST":
        response = {
            prefix + "s2_y": [float(val) == ref if val != "" else ref is None for val, ref in
                              zip(
                                  request.POST.getlist(prefix + "s2_y"),
                                  [calculations["s2_y"]]
                              )],
            prefix + "s2_a": [float(val) == ref if val != "" else ref is None for val, ref in
                              zip(
                                  request.POST.getlist(prefix + "s2_a"),
                                  [calculations["s2_a"]]
                              )],
            prefix + "t_criterion": [float(val) == ref if val != "" else ref is None for val, ref in
                                     zip(
                                         request.POST.getlist(prefix + "t_criterion"),
                                         calculations["t_criterion"]
                                     )],
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "calculated_values": calculated_values,
        "coefficients": list(zip(["a0", "a1", "a2", "a3", "a12"], calculations["model_coefficients"])),
    }
    return render(request, "experiment_planning/11.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_12(request):
    prefix = "stage12_"

    if request.method == "POST":
        given_css = request.POST.get(prefix + "coefficient_stat_significance")
        response = {
            prefix + "coefficient_stat_significance":
                float(given_css) == get_student(
                    m=request.experiment_planning.m,
                    N=8,
                    alpha=request.experiment_planning.alpha,
                ) if given_css else False,
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "m": request.experiment_planning.m,
        "alpha": request.experiment_planning.alpha,
        "N": 8,
    }
    return render(request, "experiment_planning/12.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_13(request):
    prefix = "stage13_"
    true_exp_results = make_experiments_results_matrix({}, {}, prefix=prefix)
    true_exp_results_lists = dict_to_lists(true_exp_results, 8)
    calculations = make_calculations(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)
    student_coef = get_student(
        m=request.experiment_planning.m,
        N=8,
        alpha=request.experiment_planning.alpha,
    )

    if request.method == "POST":
        true_significance = set()
        for t in calculations["t_criterion"]:
            if t > student_coef:
                true_significance.add(t)

        given_significance = [float(el) for el in request.POST.getlist(prefix + "significance")]
        significance_mapping = [None for _ in range(len(true_significance))]
        for i, s in enumerate(given_significance):
            if s in true_significance:
                significance_mapping[calculations["t_criterion"].index(s)] = s

        response = {
            prefix + "significance": [
                el in true_significance for el in significance_mapping
            ]
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "coefficients_and_t": list(zip(
            ["a0", "a1", "a2", "a3", "a12"],
            calculations["model_coefficients"],
            calculations["t_criterion"],
        )),
        "student_coef": student_coef,
    }
    return render(request, "experiment_planning/13.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_14(request):
    prefix = "stage14_"
    true_exp_results = make_experiments_results_matrix({}, {}, prefix=prefix)
    true_exp_results_lists = dict_to_lists(true_exp_results, 8)
    calculations = make_calculations(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)
    selected_model = "a0+a1x1+a2x2+a3x3+a12x1x2"  # TODO: get from DB
    coefficients = list(zip(["a0", "a1", "a2", "a3", "a12"], calculations["model_coefficients"]))

    if request.method == "POST":

        true_specified_model = get_specified_model(dict(coefficients), selected_model)
        given_model = request.POST.get(prefix + "specified_model")
        given_components = None
        if given_model:
            given_model = given_model.replace(",", ".")
            given_components = split_model(given_model)

        response = {
            prefix + "specified_model":
                true_specified_model == given_components,
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "selected_model": selected_model,
        "coefficients": coefficients,
    }
    return render(request, "experiment_planning/14.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_15(request):
    prefix = "stage15_"
    specified_model = "65.556-1.869x1+1.081x2+17.806x3-14.194x1x2"
    true_factors = request.factors.exclude(delta_value=0)

    central_values = [factor.factor_value for factor in true_factors]
    deltas = [factor.delta_value for factor in true_factors]
    positive_levels = [central_value + delta for central_value, delta in zip(central_values, deltas)]
    negative_levels = [central_value - delta for central_value, delta in zip(central_values, deltas)]

    true_specified_model_with_initial_factors = (
        "65.556-1.869(X1-0.5)/0.5+1.081(X2-6.0)/1.0+17.806(X3-10.0)/2.0-14.194(X1-0.5)/0.5(X2-6.0)/1.0"
    )
    given_specified_model_with_initial_factors = request.POST.get(prefix + "specified_model_with_initial_factors")
    if given_specified_model_with_initial_factors:
        given_specified_model_with_initial_factors = (given_specified_model_with_initial_factors.
                                                      replace(" ", "").
                                                      replace(",", ".")
                                                      )
    if request.method == "POST":
        response = {
            prefix + "specified_model_with_initial_factors":
                given_specified_model_with_initial_factors == true_specified_model_with_initial_factors,
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "specified_model": specified_model,
        "central_values": central_values,
        "deltas": deltas,
        "positive_levels": positive_levels,
        "negative_levels": negative_levels,
    }
    return render(request, "experiment_planning/15.html", context)


@login_required
@check_variant_number
@get_experiment_data
def experiment_planning_16(request):
    prefix = "stage16_"
    true_exp_results = make_experiments_results_matrix({}, {}, prefix=prefix)
    true_exp_results_lists = dict_to_lists(true_exp_results, 8)
    calculations = make_calculations(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)

    if request.method == "POST":
        response = {
            prefix + "y_triangle": [float(val) == ref if val != "" else ref is None for val, ref in
                                    zip(
                                        request.POST.getlist(prefix + "y_triangle"),
                                        calculations["y_triangle"]
                                    )],
            prefix + "s2_ad": [float(val) == ref if val != "" else ref is None for val, ref in
                               zip(
                                   request.POST.getlist(prefix + "s2_ad"),
                                   [calculations["s2_ad"]]
                               )],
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
    prefix = "stage17_"
    true_exp_results = make_experiments_results_matrix({}, {}, prefix=prefix)
    true_exp_results_lists = dict_to_lists(true_exp_results, 8)
    calculations = make_calculations(N=8, m=request.experiment_planning.m, matrix=true_exp_results_lists)

    if request.method == "POST":

        given_f_calc = request.POST.get(prefix + "f_calc")
        given_f_table = request.POST.get(prefix + "f_table")
        true_f_table = get_fisher(3, 24, request.experiment_planning.alpha)
        is_adequate_answer = "yes" if calculations["f_calc"] <= true_f_table else "no"

        response = {
            prefix + "f_calc": calculations["f_calc"] == float(given_f_calc) if given_f_calc else False,
            prefix + "f_table": true_f_table == float(given_f_table) if given_f_table else False,
            prefix + "is_adequate": request.POST.get(prefix + "is_adequate") == is_adequate_answer,
        }
        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "m": request.experiment_planning.m,
        "alpha": request.experiment_planning.alpha,
        "N": 8,
        "s2_y": calculations["s2_y"],
        "s2_ad": calculations["s2_ad"],
    }
    return render(request, "experiment_planning/17.html", context)
