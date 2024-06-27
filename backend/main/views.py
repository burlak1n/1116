from datetime import timedelta
from http.client import HTTPException

from django.db.models import Max, Subquery, OuterRef
from django.http import JsonResponse
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect

from main.decorators import get_experiment_data, track_user_progress
from main.models import ExperimentPlannings, UserActions
from main.services import (
    is_model_appropriate,
    make_experiments_results_matrix,
    make_initial_results_matrix,
    lists_to_dict,
    get_grubbs_criterion,
    get_fisher,
    get_grubbs_matrix,
    get_student,
    get_specified_model,
    split_model,
    split_component,
    get_selected_model,
    get_planning_matrix_dct,
    get_specified_model_with_initial_factors,
    partly_int_format,
    get_fisher_matrix,
    get_steps,
)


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
    continue_exp_planning_url = None
    if "variant_number" in request.session and "last_completed_step" in request.session:
        step = str(request.session["last_completed_step"])
        continue_exp_planning_url = reverse("experiment_planning_" + step)

    return render(
        request,
        "account/profile.html",
        {
            "user": request.user,
            "continue_exp_planning_url": continue_exp_planning_url,
        },
    )


def experiment_planning_users_activity(request):
    """Сначала фильтровать из таблицы UserActions по regression_analysis_type="EXPERIMENT_PLANNING",
    далее по условию (например все записи за последний час).
    Затем брать максимальные completed_step_num из максимальных (последних) попыток каждого польз-ля.
    """

    recent_actions = UserActions.objects.filter(
        regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
        completed_step_at__gte=timezone.now() - timedelta(hours=1),
    )
    user_actions = UserActions.objects.filter(
        regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
        completed_step_at__gte=timezone.now() - timedelta(hours=1),
        attempt_num=Subquery(
            recent_actions.filter(user_id=OuterRef("user_id"))
            .values("user_id")
            .annotate(max_attempt_num=Max("attempt_num"))
            .values("max_attempt_num")[:1]
        ),
    )

    user_and_max_step = {}
    for action in user_actions:
        # print(action.user_id, action.attempt_num, action.completed_step_num)
        if action.user_id not in user_and_max_step:
            user_and_max_step[action.user_id] = action.completed_step_num
        elif action.completed_step_num > user_and_max_step[action.user_id]:
            user_and_max_step[action.user_id] = action.completed_step_num

    response = {
        "users": [f"Участник {idx+1}" for idx in range(len(user_and_max_step))],
        "completed_steps": list(user_and_max_step.values()),
    }

    return JsonResponse(response)


@login_required
@csrf_protect
def start_experiment_planning(request):
    if request.method == "POST":
        request.session.pop("variant_number", None)
        request.session.pop("last_completed_step", None)
        request.session.pop("selected_optional_model_component", None)

        experiment_planning = ExperimentPlannings.objects.order_by("?").first()
        if experiment_planning:
            request.session["variant_number"] = experiment_planning.id
        else:
            raise HTTPException(404)

        last_attempt_num = (
            UserActions.objects.filter(
                user_id=request.user.id,
                regression_analysis_type="EXPERIMENT_PLANNING",
            ).aggregate(Max("attempt_num"))["attempt_num__max"]
            or 0
        )

        UserActions.objects.create(
            attempt_num=last_attempt_num + 1,
            completed_step_num=0,
            regression_analysis_type="EXPERIMENT_PLANNING",
            user_id=request.user.id,
            variant_num=request.session["variant_number"],
        )

        request.session["test_started"] = True  # TODO: is it needed?
        request.session["last_completed_step"] = 1

        return JsonResponse({"message": ""}, status=200)
    return JsonResponse({"message": "Метод не поддерживается."}, status=405)


@login_required
@get_experiment_data()
@track_user_progress(stage=1)
def experiment_planning_1(request):
    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/1.html", context)


@login_required
@get_experiment_data()
@track_user_progress(stage=2)
def experiment_planning_2(request):

    if request.method == "POST":
        true_factors = request.factors.exclude(delta_value=0)

        true_central_values = [factor.factor_value for factor in true_factors]
        true_deltas = [factor.delta_value for factor in true_factors]
        true_positive_levels = [
            central_value + delta
            for central_value, delta in zip(true_central_values, true_deltas)
        ]
        true_negative_levels = [
            central_value - delta
            for central_value, delta in zip(true_central_values, true_deltas)
        ]

        central_values = [
            float(val) if val else None for val in request.POST.getlist("central")
        ]
        variation_intervals = [
            float(val) if val else None
            for val in request.POST.getlist("variation_interval")
        ]
        positive_levels = [
            float(val) if val else None
            for val in request.POST.getlist("positive_level")
        ]
        negative_levels = [
            float(val) if val else None
            for val in request.POST.getlist("negative_level")
        ]

        response = {
            "central": [
                val == ref for val, ref in zip(central_values, true_central_values)
            ],
            "variation_interval": [
                val == ref for val, ref in zip(variation_intervals, true_deltas)
            ],
            "positive_level": [
                val == ref for val, ref in zip(positive_levels, true_positive_levels)
            ],
            "negative_level": [
                val == ref for val, ref in zip(negative_levels, true_negative_levels)
            ],
        }
        valid_ans = all([all(lst) for key, lst in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 2:
            request.session["last_completed_step"] = 2

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/2.html", context)


@login_required
@get_experiment_data()
@track_user_progress(stage=3)
def experiment_planning_3(request):
    if request.method == "POST":
        true_experiments_amt = 2**request.factors_num
        true_m = request.experiment_planning.m

        given_model = request.POST.get("model")
        is_model_good = is_model_appropriate(
            model=given_model,
            experiments_amt=true_experiments_amt,
            degrees_of_freedom=3,
        )  # TODO: get degrees of freedom from db depending on variant?
        if is_model_good:
            for component in split_model(given_model):
                if component not in {"a0", "a1x1", "a2x2", "a3x3", "a4x4"}:
                    request.session["selected_optional_model_component"] = (
                        split_component(component)[-1]
                    )

        response = {
            "experiments_amt": str(true_experiments_amt)
            == request.POST.get("experiments_amt"),
            "m": str(int(true_m)) == request.POST.get("m"),
            "model": is_model_good,
        }
        valid_ans = all([val for key, val in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 3:
            request.session["last_completed_step"] = 3

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/3.html", context)


@login_required
@get_experiment_data()
@track_user_progress(stage=4)
def experiment_planning_4(request):
    prefix = "stage4_"
    initial_results_matrix = make_initial_results_matrix()
    selected_model = get_selected_model(
        optional_component=request.session.get(
            "selected_optional_model_component", "x1x2"
        ),
        factors_num=request.factors_num,
    )

    if request.method == "POST":
        true_cols_dct = get_planning_matrix_dct(
            request.planning_matrix_columns,
            optional_component=request.session.get(
                "selected_optional_model_component", "x1x2"
            ),
            factors_num=request.factors_num,
        )
        true_experiments_results_matrix = make_experiments_results_matrix(
            initial_results_matrix, model_matrix={}, prefix=prefix
        )
        response = {
            prefix
            + col: [
                float(val) == ref if val else ref is None
                for val, ref in zip(request.POST.getlist(prefix + col), true_lst)
            ]
            for col, true_lst in true_cols_dct.items()
        }
        response.update(
            {
                prefix
                + col: [
                    float(val) == ref if val else ref is None
                    for val, ref in zip(
                        request.POST.getlist(prefix + col),
                        true_experiments_results_matrix[prefix + col],
                    )
                ]
                for col in request.experiment_results_columns
            }
        )
        valid_ans = all([all(lst) for key, lst in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 4:
            request.session["last_completed_step"] = 4

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "selected_model": selected_model,
        "experiment_planning": request.experiment_planning,
        "initial_results_matrix": initial_results_matrix,
        "planning_matrix_columns": request.planning_matrix_columns,
        "planning_matrix_columns_save_data": [
            prefix + col for col in request.planning_matrix_columns
        ],
        "experiment_results_columns": request.experiment_results_columns,
        "experiment_results_columns_save_data": [
            prefix + col for col in request.experiment_results_columns
        ],
        "cols_to_check": [prefix + col for col in request.planning_matrix_columns]
        + [prefix + col for col in request.experiment_results_columns],
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/4.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage5_")
@track_user_progress(stage=5)
def experiment_planning_5(request):
    prefix = "stage5_"

    if request.method == "POST":
        true_calculated_values = lists_to_dict(
            request.calculations["calculated_lists_matrix"],
            ["y_avg", "s2", "s", "u_min", "u_max"],
        )

        response = {
            prefix
            + "y_avg": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "y_avg"),
                    true_calculated_values["y_avg"],
                )
            ],
            prefix
            + "s2": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "s2"), true_calculated_values["s2"]
                )
            ],
            prefix
            + "s": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "s"), true_calculated_values["s"]
                )
            ],
            prefix
            + "u_min": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "u_min"),
                    true_calculated_values["u_min"],
                )
            ],
            prefix
            + "u_max": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "u_max"),
                    true_calculated_values["u_max"],
                )
            ],
        }
        valid_ans = all([all(lst) for key, lst in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 5:
            request.session["last_completed_step"] = 5

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "y_columns": ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"],
        "experiments_result_matrix": make_experiments_results_matrix(
            {}, {}, prefix=prefix
        ),
        "calculation_matrix_inactive_columns": [
            prefix + el for el in ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"]
        ],
        "calculation_matrix_columns": [
            prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]
        ],
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/5.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage6_")
@track_user_progress(stage=6)
def experiment_planning_6(request):
    prefix = "stage6_"

    calculated_values = lists_to_dict(
        request.calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    )

    if request.method == "POST":
        true_u_table_value = get_grubbs_criterion(
            m=request.experiment_planning.m, alpha=request.experiment_planning.alpha
        )
        response = {
            prefix
            + "u_table_value": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "u_table_value"), [true_u_table_value]
                )
            ]
        }
        valid_ans = all([all(lst) for key, lst in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 6:
            request.session["last_completed_step"] = 6

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "calculated_values": calculated_values,
        "grubbs_matrix": get_grubbs_matrix(),
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/6.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage7_")
@track_user_progress(stage=7)
def experiment_planning_7(request):
    prefix = "stage7_"

    calculated_values = lists_to_dict(
        request.calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    )

    if request.method == "POST":
        response = {  # TODO: for now
            prefix + "y1": [True for _ in range(2**request.factors_num)],
            prefix + "y2": [True for _ in range(2**request.factors_num)],
            prefix + "y3": [True for _ in range(2**request.factors_num)],
            prefix + "y4": [True for _ in range(2**request.factors_num)],
            prefix + "y5": [True for _ in range(2**request.factors_num)],
            prefix + "y6": [True for _ in range(2**request.factors_num)],
            prefix + "y7": [True for _ in range(2**request.factors_num)],
            prefix + "y8": [True for _ in range(2**request.factors_num)],
            prefix + "y_avg": [True for _ in range(2**request.factors_num)],
            prefix + "s2": [True for _ in range(2**request.factors_num)],
            prefix + "s": [True for _ in range(2**request.factors_num)],
            prefix + "u_min": [True for _ in range(2**request.factors_num)],
            prefix + "u_max": [True for _ in range(2**request.factors_num)],
            prefix + "u_table": [True],
        }
        valid_ans = all([all(lst) for key, lst in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 7:
            request.session["last_completed_step"] = 7

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "experiments_result_matrix": make_experiments_results_matrix(
            {}, {}, prefix=prefix
        ),
        "y_columns": ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"],
        "calculated_values": calculated_values,
        "u_table": get_grubbs_criterion(
            m=request.experiment_planning.m, alpha=request.experiment_planning.alpha
        ),
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/7.html", context)


@login_required
@get_experiment_data()
@track_user_progress(stage=8)
def experiment_planning_8(request):
    prefix = "stage8_"
    if request.method == "POST":
        true_fisher_table_value = get_fisher(
            row=3, col=3, alpha=request.experiment_planning.alpha
        )
        response = {
            prefix
            + "fisher": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "fisher"), [true_fisher_table_value]
                )
            ]
        }
        valid_ans = all([all(lst) for key, lst in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 8:
            request.session["last_completed_step"] = 8

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "fisher_matrix_0": get_fisher_matrix(alpha=0.05),
        "fisher_matrix_1": get_fisher_matrix(alpha=0.1),
        "m": request.experiment_planning.m,
        "alpha": request.experiment_planning.alpha,
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/8.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage9_")
@track_user_progress(stage=9)
def experiment_planning_9(request):
    prefix = "stage9_"
    calculated_values = lists_to_dict(
        request.calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    )

    if request.method == "POST":
        is_homogenous_answer = "yes"  # TODO: temp
        given_fisher_value = request.POST.get(prefix + "fisher_value")
        response = {
            prefix
            + "fisher_value": (
                float(given_fisher_value) == request.calculations["fisher"]
                if given_fisher_value
                else False
            ),
            prefix + "is_homogenous": request.POST.get(prefix + "is_homogenous")
            == is_homogenous_answer,
        }
        valid_ans = all([val for key, val in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 9:
            request.session["last_completed_step"] = 9

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "experiments_result_matrix": make_experiments_results_matrix(
            {}, {}, prefix=prefix
        ),
        "y_columns": ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"],
        "calculated_values": calculated_values,
        "u_table": get_grubbs_criterion(
            m=request.experiment_planning.m, alpha=request.experiment_planning.alpha
        ),
        "f_table": get_fisher(row=3, col=3, alpha=request.experiment_planning.alpha),
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/9.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage10_")
@track_user_progress(stage=10)
def experiment_planning_10(request):
    prefix = "stage10_"
    x_cols_dct = get_planning_matrix_dct(
        request.planning_matrix_columns,
        optional_component=request.session.get(
            "selected_optional_model_component", "x1x2"
        ),
        factors_num=request.factors_num,
    )
    calculated_values = lists_to_dict(
        request.calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    )

    if request.method == "POST":

        response = {
            prefix
            + "model_coefficients": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "model_coefficients"),
                    request.calculations["model_coefficients"],
                )
            ],
        }
        valid_ans = all([all(lst) for key, lst in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 10:
            request.session["last_completed_step"] = 10

        return JsonResponse(response)

    selected_model = get_selected_model(
        optional_component=request.session.get(
            "selected_optional_model_component", "x1x2"
        ),
        factors_num=request.factors_num,
    )
    coefficient_names = [
        split_component(comp)[0] for comp in split_model(selected_model)
    ]

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "coefficient_names": coefficient_names,
        "experiments_result_matrix": make_experiments_results_matrix(
            {}, {}, prefix=prefix
        ),
        "y_columns": ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"],
        "calculated_values": calculated_values,
        "x_cols_dct": x_cols_dct,
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/10.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage11_")
@track_user_progress(stage=11)
def experiment_planning_11(request):
    prefix = "stage11_"
    calculated_values = lists_to_dict(
        request.calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    )

    if request.method == "POST":
        response = {
            prefix
            + "s2_y": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "s2_y"),
                    [request.calculations["s2_y"]],
                )
            ],
            prefix
            + "s2_a": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "s2_a"),
                    [request.calculations["s2_a"]],
                )
            ],
            prefix
            + "t_criterion": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "t_criterion"),
                    request.calculations["t_criterion"],
                )
            ],
        }
        valid_ans = all([all(lst) for key, lst in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 11:
            request.session["last_completed_step"] = 11

        return JsonResponse(response)

    selected_model = get_selected_model(
        optional_component=request.session.get(
            "selected_optional_model_component", "x1x2"
        ),
        factors_num=request.factors_num,
    )
    coefficient_names = [
        split_component(comp)[0] for comp in split_model(selected_model)
    ]

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "calculated_values": calculated_values,
        "coefficients": list(
            zip(coefficient_names, request.calculations["model_coefficients"])
        ),
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/11.html", context)


@login_required
@get_experiment_data()
@track_user_progress(stage=12)
def experiment_planning_12(request):
    prefix = "stage12_"

    if request.method == "POST":
        given_css = request.POST.get(prefix + "coefficient_stat_significance")
        response = {
            prefix
            + "coefficient_stat_significance": (
                float(given_css)
                == get_student(
                    m=request.experiment_planning.m,
                    N=2**request.factors_num,
                    alpha=request.experiment_planning.alpha,
                )
                if given_css
                else False
            ),
        }
        valid_ans = all([val for key, val in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 12:
            request.session["last_completed_step"] = 12

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "m": request.experiment_planning.m,
        "alpha": request.experiment_planning.alpha,
        "N": 2**request.factors_num,
        "student_matrix": {},
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/12.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage13_")
@track_user_progress(stage=13)
def experiment_planning_13(request):
    prefix = "stage13_"
    selected_model = get_selected_model(
        optional_component=request.session.get(
            "selected_optional_model_component", "x1x2"
        ),
        factors_num=request.factors_num,
    )
    coefficient_names = [
        split_component(comp)[0] for comp in split_model(selected_model)
    ]

    student_coef = get_student(
        m=request.experiment_planning.m,
        N=2**request.factors_num,
        alpha=request.experiment_planning.alpha,
    )

    if request.method == "POST":
        true_significance = set()
        for t in request.calculations["t_criterion"]:
            if t > student_coef:
                true_significance.add(t)

        given_significance = [
            float(el) for el in request.POST.getlist(prefix + "significance")
        ]
        significance_mapping = [None for _ in range(len(true_significance))]
        for i, s in enumerate(given_significance):
            if s in true_significance:
                significance_mapping[request.calculations["t_criterion"].index(s)] = s

        response = {
            prefix
            + "significance": [el in true_significance for el in significance_mapping]
        }
        valid_ans = all([all(lst) for key, lst in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 13:
            request.session["last_completed_step"] = 13

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "coefficients_and_t": list(
            zip(
                coefficient_names,
                request.calculations["model_coefficients"],
                request.calculations["t_criterion"],
            )
        ),
        "student_coef": student_coef,
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/13.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage14_")
@track_user_progress(stage=14)
def experiment_planning_14(request):
    prefix = "stage14_"
    selected_model = get_selected_model(
        optional_component=request.session.get(
            "selected_optional_model_component", "x1x2"
        ),
        factors_num=request.factors_num,
    )
    coefficient_names = [
        split_component(comp)[0] for comp in split_model(selected_model)
    ]
    coefficients = list(
        zip(coefficient_names, request.calculations["model_coefficients"])
    )

    if request.method == "POST":

        true_specified_model = get_specified_model(dict(coefficients), selected_model)
        given_model = request.POST.get(prefix + "specified_model")
        given_components = None
        if given_model:
            given_model = given_model.replace(",", ".")
            given_components = split_model(given_model)

        response = {
            prefix + "specified_model": true_specified_model == given_components,
        }
        valid_ans = all([val for key, val in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 14:
            request.session["last_completed_step"] = 14

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "selected_model": selected_model,
        "coefficients": coefficients,
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/14.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage15_")
@track_user_progress(stage=15)
def experiment_planning_15(request):
    prefix = "stage15_"
    selected_model = get_selected_model(
        optional_component=request.session.get(
            "selected_optional_model_component", "x1x2"
        ),
        factors_num=request.factors_num,
    )
    coefficient_names = [
        split_component(comp)[0] for comp in split_model(selected_model)
    ]
    coefficients = list(
        zip(coefficient_names, request.calculations["model_coefficients"])
    )
    specified_model = get_specified_model(dict(coefficients), selected_model)
    specified_model_str = ""
    for idx, el in enumerate(specified_model):
        if not el.startswith("-"):
            if idx == 0:
                specified_model_str += el
            else:
                specified_model_str += "+ " + el
        else:
            specified_model_str += "- " + el.strip("-")
        specified_model_str += " "
    true_factors = request.factors.exclude(delta_value=0)

    central_values = partly_int_format([factor.factor_value for factor in true_factors])
    deltas = partly_int_format([factor.delta_value for factor in true_factors])
    positive_levels = partly_int_format(
        [central_value + delta for central_value, delta in zip(central_values, deltas)]
    )
    negative_levels = partly_int_format(
        [central_value - delta for central_value, delta in zip(central_values, deltas)]
    )

    true_specified_model_with_initial_factors = (
        get_specified_model_with_initial_factors(
            variant=request.session["variant_number"],
            optional_component=request.session.get(
                "selected_optional_model_component", "x1x2"
            ),
        )
    )
    given_specified_model_with_initial_factors = request.POST.get(
        prefix + "specified_model_with_initial_factors"
    )
    if given_specified_model_with_initial_factors:
        given_specified_model_with_initial_factors = (
            given_specified_model_with_initial_factors.replace(" ", "").replace(
                ",", "."
            )
        )
    if request.method == "POST":
        response = {
            prefix
            + "specified_model_with_initial_factors": given_specified_model_with_initial_factors
            == true_specified_model_with_initial_factors,
        }
        valid_ans = all([val for key, val in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 15:
            request.session["last_completed_step"] = 15

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "specified_model": specified_model_str,
        "central_values": central_values,
        "deltas": deltas,
        "positive_levels": positive_levels,
        "negative_levels": negative_levels,
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/15.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage16_")
@track_user_progress(stage=16)
def experiment_planning_16(request):
    prefix = "stage16_"
    x_cols_dct = get_planning_matrix_dct(
        request.planning_matrix_columns,
        optional_component=request.session.get(
            "selected_optional_model_component", "x1x2"
        ),
        factors_num=request.factors_num,
    )
    calculated_values = lists_to_dict(
        request.calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    )

    if request.method == "POST":
        response = {
            prefix
            + "y_triangle": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "y_triangle"),
                    request.calculations["y_triangle"],
                )
            ],
            prefix
            + "s2_ad": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "s2_ad"),
                    [request.calculations["s2_ad"]],
                )
            ],
        }
        valid_ans = all([all(lst) for key, lst in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 16:
            request.session["last_completed_step"] = 16

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "experiments_result_matrix": make_experiments_results_matrix(
            {}, {}, prefix=prefix
        ),
        "y_columns": ["y1", "y2", "y3", "y4", "y5", "y6", "y7", "y8"],
        "calculated_values": calculated_values,
        "x_cols_dct": x_cols_dct,
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/16.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage17_")
@track_user_progress(stage=17)
def experiment_planning_17(request):
    prefix = "stage17_"

    if request.method == "POST":
        given_f_calc = request.POST.get(prefix + "f_calc")
        given_f_table = request.POST.get(prefix + "f_table")
        true_f_table = get_fisher(3, 24, request.experiment_planning.alpha)
        is_adequate_answer = (
            "yes" if request.calculations["f_calc"] <= true_f_table else "no"
        )

        response = {
            prefix
            + "f_calc": (
                request.calculations["f_calc"] == float(given_f_calc)
                if given_f_calc
                else False
            ),
            prefix
            + "f_table": (
                true_f_table == float(given_f_table) if given_f_table else False
            ),
            prefix + "is_adequate": request.POST.get(prefix + "is_adequate")
            == is_adequate_answer,
        }
        valid_ans = all([val for key, val in response.items()])
        if valid_ans and request.session.get("last_completed_step", 0) < 17:
            request.session["last_completed_step"] = 17

        return JsonResponse(response)

    context = {
        "user": request.user,
        "factors": request.factors,
        "experiment_planning": request.experiment_planning,
        "m": request.experiment_planning.m,
        "alpha": request.experiment_planning.alpha,
        "N": 2**request.factors_num,
        "s2_y": request.calculations["s2_y"],
        "s2_ad": request.calculations["s2_ad"],
        "fisher_matrix_0": get_fisher_matrix(alpha=0.05),
        "fisher_matrix_1": get_fisher_matrix(alpha=0.1),
        "last_completed_step": request.session.get("last_completed_step", 0),
        "steps": get_steps(),
        "current_step": request.session.get("last_completed_step", 0) + 1,
    }
    return render(request, "experiment_planning/17.html", context)


@login_required
@track_user_progress(stage=18)
def experiment_planning_completed(request):
    request.session.pop("variant_number", None)
    request.session.pop("last_completed_step", None)
    request.session.pop("selected_optional_model_component", None)

    context = {
        "user": request.user,
        "last_completed_step": 0,
    }
    return render(request, "experiment_planning/completed.html", context)
