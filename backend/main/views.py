import csv
import json
import logging
import uuid
from datetime import timedelta
from http.client import HTTPException
from urllib.parse import urlunparse

import requests
from allauth.account.views import logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count, Max, OuterRef, Q, Subquery
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from backend import settings
from main.decorators import get_experiment_data, record_stage_completion, track_user_progress
from main.models import (
    CustomUser,
    Exams,
    ExperimentPlannings,
    UserActions,
    UserInteractionLog,
)
from main.stages import index_to_stage, STAGE_INDEX_COMPLETED
from main.websocket_utils import get_stage_durations_per_user, get_time_remaining_per_user
from main.services import (
    clean_none_vals,
    filter_experiments,
    get_base_context,
    get_fisher,
    get_fisher_matrix_stage_8,
    get_fisher_matrix_stage_17,
    get_grubbs_criterion,
    get_grubbs_matrix,
    get_planning_matrix_dct,
    get_selected_model,
    get_specified_model,
    get_specified_model_str,
    get_specified_model_with_initial_factors,
    get_student,
    get_student_matrix,
    get_user_results,
    is_almost_equal,
    is_model_appropriate,
    lists_to_dict,
    make_experiments_results_matrix,
    make_initial_results_matrix,
    partly_int_format,
    split_component,
    split_model,
)

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


def main(request):
    """
    This is the main page view.
    """
    return render(
        request,
        "main.html",
        {
            "user": request.user,
        },
    )


@login_required
def logout_view(request):
    logout(request)
    return redirect("main")


@login_required
def manage_exam(request):
    if request.method == "POST":
        if request.user.is_staff:
            if request.POST.get("start_exam"):
                Exams.objects.create(
                    comment=request.POST.get("exam_comment"), is_active=True
                )
            elif request.POST.get("finish_exam"):
                Exams.objects.filter(is_active=True).update(is_active=False)
    return redirect(reverse("profile"))


@login_required
def user_profile(request):
    continue_exp_planning_url = None
    if "variant_number" in request.session and "last_completed_step" in request.session:
        step = str(request.session["last_completed_step"]).replace(".", "_")
        continue_exp_planning_url = reverse("experiment_planning_" + step)

    user_results = get_user_results()

    if request.method == "POST":
        new_username = request.POST.get("new_username")
        old_password = request.POST.get("old_password")
        new_password1 = request.POST.get("new_password1")
        new_password2 = request.POST.get("new_password2")

        user = request.user
        errors = []

        if new_username:
            if (
                CustomUser.objects.filter(username=new_username)
                .exclude(pk=user.pk)
                .exists()
            ):
                errors.append("Пользователь с таким именем уже существует")
            else:
                user.username = new_username

        all_passwords = old_password and new_password1 and new_password2
        if all_passwords:
            if new_password1 != new_password2:
                errors.append("Новые пароли не совпадают")
            elif not user.check_password(old_password):
                errors.append("Неверный текущий пароль")
            else:
                user.set_password(new_password1)
                update_session_auth_hash(request, user)

        if not errors and (new_username or all_passwords):
            user.save()
            return JsonResponse(
                {
                    "success": True,
                    "message": "Ваш профиль был успешно обновлен",
                    "new_username": new_username,
                }
            )
        else:
            return JsonResponse({"success": False, "errors": errors})

    return render(
        request,
        "account/profile.html",
        {
            "user": request.user,
            "continue_exp_planning_url": continue_exp_planning_url,
            "variant_type": request.session.get("variant_type", None),
            "exam_started": Exams.objects.filter(is_active=True).exists(),
            "user_results": user_results,
            "unique_exams": Exams.objects.all()
            .values_list("comment", flat=True)
            .distinct(),
        },
    )


def user_results_ajax(request):
    sort_column = request.GET.get("sort", "completed_step_at_utc3")
    order = request.GET.get("order", "asc")

    if sort_column not in [
        "user__first_name",
        "user__study_group",
        "regression_description",
        "variant_description",
        "attempt_num",
        "session_duration",
        "completed_step_at_utc3",
        "mistakes",
        "score",
    ]:
        sort_column = "completed_step_at_utc3"

    if order not in ["asc", "desc"]:
        order = "asc"

    user_results = get_user_results(sort_column, order)

    return JsonResponse({"results": user_results})


@login_required
def user_profile_stats(request):
    user_id = request.user.id
    attempt_num = request.GET.get("attempt_num")

    if attempt_num is None:
        final_attempt_num = UserActions.objects.filter(user_id=user_id).aggregate(
            max_attempt=Max("attempt_num")
        )["max_attempt"]
    else:
        final_attempt_num = int(attempt_num)

    # Personal Stats: Calculate time spent on each step for the current user's final attempt
    user_steps = UserActions.objects.filter(
        user_id=user_id, attempt_num=final_attempt_num
    ).order_by("completed_step_num")
    personal_stats = []
    previous_time = None

    for step in user_steps:
        if previous_time:
            time_spent = (
                step.completed_step_at - previous_time
            ).total_seconds() / 60  # Time in minutes
            personal_stats.append(round(time_spent, 2))
        previous_time = step.completed_step_at

    logger.debug(f"Personal stats for user_id {user_id}: {personal_stats}")

    # Common Stats: Average time spent for each step across all users
    all_users_stats = {}
    user_attempts = UserActions.objects.order_by(
        "user_id", "attempt_num", "completed_step_num"
    )

    current_user = None
    previous_time = None

    for step in user_attempts:
        if current_user != step.user_id:
            current_user = step.user_id
            previous_time = None  # Reset when switching to a new user

        if previous_time:
            time_spent = (
                step.completed_step_at - previous_time
            ).total_seconds() / 60  # Time in minutes
            if step.completed_step_num not in all_users_stats:
                all_users_stats[step.completed_step_num] = []
            all_users_stats[step.completed_step_num].append(time_spent)

        previous_time = step.completed_step_at

    common_stats = [
        round(sum(times) / len(times), 2) if len(times) > 0 else 0
        for step_num, times in sorted(all_users_stats.items())
    ]
    logger.debug(f"Common stats: {common_stats}")

    # Session Stats: Average time spent for each step across all users for the last exam_id
    last_exam_id = Exams.objects.latest("id").id

    session_users_stats = {}
    session_attempts = UserActions.objects.filter(exam_id=last_exam_id).order_by(
        "user_id", "attempt_num", "completed_step_num"
    )

    current_user = None
    previous_time = None

    for step in session_attempts:
        if current_user != step.user_id:
            current_user = step.user_id
            previous_time = None  # Reset when switching to a new user

        if previous_time:
            time_spent = (
                step.completed_step_at - previous_time
            ).total_seconds() / 60  # Time in minutes
            if step.completed_step_num not in session_users_stats:
                session_users_stats[step.completed_step_num] = []
            session_users_stats[step.completed_step_num].append(time_spent)

        previous_time = step.completed_step_at

    session_stats = [
        round(sum(times) / len(times), 2) if len(times) > 0 else 0
        for step_num, times in sorted(session_users_stats.items())
    ]
    logger.debug(f"Session stats for last exam_id {last_exam_id}: {session_stats}")

    attempts = list(
        UserActions.objects.filter(user_id=user_id)
        .values_list("attempt_num", flat=True)
        .distinct()
        .order_by("-attempt_num")
    )

    response_data = {
        "labels": list(range(1, 18)),
        "personalStats": personal_stats,
        "sessionStats": session_stats,
        "commonStats": common_stats,
        "attempts": attempts,
    }
    return JsonResponse(response_data)


def error_403(request, exception):
    return render(request, "403.html")


def error_404(request, exception):
    return render(request, "404.html")


def experiment_planning_users_activity(request):
    """
    Сначала фильтровать из таблицы UserActions по regression_analysis_type="EXPERIMENT_PLANNING",
    затем брать максимальные completed_step_num из максимальных (последних) попыток каждого польз-ля.
    Учитываются участники последнего экзамена и тренировки (exam_id=null).
    """
    try:
        last_exam_id = Exams.objects.latest("id").id
        exam_filter = Q(exam_id=last_exam_id) | Q(exam_id__isnull=True)
    except Exams.DoesNotExist:
        exam_filter = Q(exam_id__isnull=True)

    base = UserActions.objects.filter(
        regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING
    ).filter(exam_filter)
    recent_actions = base
    user_actions = base.filter(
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

    current_user_label = None
    anon_and_max_step = {}
    for i, (key, idx) in enumerate(user_and_max_step.items()):
        anon_user = f"Участник {i + 1}"
        anon_and_max_step[anon_user] = index_to_stage(idx)
        if key == request.user.id:
            current_user_label = anon_user

    anon_and_max_step = dict(
        sorted(anon_and_max_step.items(), key=lambda item: item[1], reverse=True)
    )
    sorted_user_ids = [uid for uid, _ in sorted(user_and_max_step.items(), key=lambda x: x[1], reverse=True)]
    time_remaining = get_time_remaining_per_user(user_actions)
    stage_durations = get_stage_durations_per_user(user_actions)
    response = {
        "users": list(anon_and_max_step.keys()),
        "completed_steps": list(anon_and_max_step.values()),
        "current_user_label": current_user_label,
        "time_remaining_minutes": [time_remaining.get(uid) for uid in sorted_user_ids],
        "stage_durations_seconds": [stage_durations.get(uid) for uid in sorted_user_ids],
    }

    return JsonResponse(response)


@login_required
def start_experiment_planning(request):
    if request.method == "POST":
        exam = None
        variant_type = request.POST.get("variant_type")
        if variant_type == "exam":
            exam = Exams.objects.filter(is_active=True).first()
            if not exam:
                raise PermissionDenied  # юзер кликнул по кр после завершения

        request.session.pop("variant_number", None)
        request.session.pop("last_completed_step", None)
        request.session.pop("selected_optional_model_component", None)
        request.session.pop("test_started", None)
        request.session.pop("variant_type", None)
        request.session["score"] = 0
        request.session["mistakes"] = 0

        request.session["variant_type"] = variant_type
        if variant_type == "complex":
            experiment_planning = ExperimentPlannings.objects.get(id=2)
        elif variant_type == "training":
            experiment_planning = (
                ExperimentPlannings.objects.exclude(id=2).order_by("?").first()
            )
        elif variant_type == "exam":
            experiment_planning = (
                ExperimentPlannings.objects.exclude(id=2).order_by("?").first()
            )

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
            exam=exam,
        )

        from main.websocket_utils import send_activity_update

        try:
            send_activity_update()
        except Exception:
            pass

        request.session["last_completed_step"] = 1

        return redirect(reverse("experiment_planning_1"))
    return JsonResponse({"message": "Метод не поддерживается"}, status=405)


@login_required
def experiment_planning_feedback(request):
    if request.method == "POST":
        message = request.POST.get("message")
        stage = float(request.POST.get("stage"))

        subject = "Новый отзыв по планированию эксперимента"
        email_message = f"""Сообщение от пользователя {request.user}: {message}
            Этап: {stage}
            Вариант: {request.session.get("variant_number")}"""
        recipient_list = [settings.EMAIL_RECIPIENT]

        if message:
            pass  # TODO: fix
            # send_mail(
            #     subject,
            #     email_message,
            #     settings.DEFAULT_FROM_EMAIL,
            #     recipient_list,
            #     fail_silently=True,
            # )

        if 4 < stage < 5:
            return redirect(
                reverse(f"experiment_planning_{int(stage)}_{str(stage).split('.')[1]}")
            )
        return redirect(reverse(f"experiment_planning_{int(stage)}"))
    return JsonResponse({"message": "Метод не поддерживается"}, status=405)


@login_required
@get_experiment_data()
@track_user_progress(stage=1)
def experiment_planning_1(request):
    clear_localstorage = False
    if "test_started" not in request.session:
        request.session["test_started"] = True
        clear_localstorage = True

    context = get_base_context(request=request, stage=1)
    context.update(
        {
            "clear_localstorage": clear_localstorage,
            "stage_title": "Задача",
            "show_navigation": False,
        }
    )
    return render(request, "experiment_planning/stages/1.html", context)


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
                is_almost_equal(val, ref, 0.0001)
                for val, ref in zip(central_values, true_central_values)
            ],
            "variation_interval": [
                is_almost_equal(val, ref, 0.0001)
                for val, ref in zip(variation_intervals, true_deltas)
            ],
            "positive_level": [
                is_almost_equal(val, ref, 0.0001)
                for val, ref in zip(positive_levels, true_positive_levels)
            ],
            "negative_level": [
                is_almost_equal(val, ref, 0.0001)
                for val, ref in zip(negative_levels, true_negative_levels)
            ],
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 2:
            if all(valid_ans):
                request.session["score"] += sum(len(lst) for lst in response.values())
                request.session["last_completed_step"] = 2
                record_stage_completion(request, 2)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=2)
    context.update(
        {
            "stage_title": "Этап 2. Заполнение матрицы кодирования",
            "show_info_button": True,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_1",
            "next_url": "experiment_planning_3",
            "next_enabled": request.session.get("last_completed_step", 0) >= 2
            or request.user.is_staff,
            "hr_class": "border-cellbg-cell2",
        }
    )
    return render(request, "experiment_planning/stages/2.html", context)


@login_required
@get_experiment_data()
@track_user_progress(stage=3)
def experiment_planning_3(request):
    if request.method == "POST":
        true_experiments_amt = 2**request.factors_num
        true_m = request.experiment_planning.m

        given_model = request.POST.get("model", "").strip()
        is_model_good = is_model_appropriate(
            model=given_model,
            experiments_amt=true_experiments_amt,
            degrees_of_freedom=request.experiment_planning.dof,
            factors_num=request.factors_num,
        )
        if is_model_good:
            request.session["selected_optional_model_component"] = None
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
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 3:
            if all(valid_ans):
                request.session["score"] += len(valid_ans)
                request.session["last_completed_step"] = 3
                record_stage_completion(request, 3)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=3)
    context.update(
        {
            "stage_title": "Этап 3. Выбор модели",
            "show_info_button": True,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_2",
            "next_url": "experiment_planning_4_1",
            "next_enabled": request.session.get("last_completed_step", 0) >= 3
            or request.user.is_staff,
        }
    )
    return render(request, "experiment_planning/stages/3.html", context)


@login_required
@get_experiment_data()
@track_user_progress(stage=4.1)
def experiment_planning_4_1(request):
    prefix = "stage4_1_"

    if request.method == "POST":
        given_planning_matrix_columns = request.POST.getlist(prefix + "columns")
        planning_matrix_columns_mapping = [
            None for _ in range(len(request.planning_matrix_columns))
        ]
        for i, col in enumerate(given_planning_matrix_columns):
            if col in request.planning_matrix_columns:
                planning_matrix_columns_mapping[
                    request.planning_matrix_columns.index(col)
                ] = col
        optional_component = request.session.get("selected_optional_model_component")

        true_planning_matrix_columns = request.planning_matrix_columns.copy()
        for i in range(len(true_planning_matrix_columns)):
            if (
                true_planning_matrix_columns[i] not in {"x0", "x1", "x2", "x3", "x4"}
                and true_planning_matrix_columns[i] != optional_component
            ):
                true_planning_matrix_columns[i] = None
        response = {
            prefix + "columns": [
                val == ref
                for val, ref in zip(
                    planning_matrix_columns_mapping, true_planning_matrix_columns
                )
            ]
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 4.1:
            if all(valid_ans):
                request.session["score"] += len(valid_ans)
                request.session["last_completed_step"] = 4.1
                record_stage_completion(request, 4.1)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    def split_list(input_list, chunk_size):
        return [
            input_list[i : i + chunk_size]
            for i in range(0, len(input_list), chunk_size)
        ]

    first_chunk = request.planning_matrix_columns
    second_chunk = []
    if len(request.planning_matrix_columns) > 8:
        chunks = split_list(
            request.planning_matrix_columns, len(request.planning_matrix_columns) // 2
        )
        first_chunk = chunks[0]
        second_chunk = chunks[1] if len(chunks) > 1 else []

    context = get_base_context(request=request, stage=4.1)
    context.update(
        {
            "stage_title": "Этап 4.1: выбор значений для матрицы планирования",
            "show_info_button": True,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_3",
            "next_url": "experiment_planning_4_2",
            "next_enabled": request.session.get("last_completed_step", 0) >= 4
            or request.user.is_staff,
            "planning_matrix_columns": request.planning_matrix_columns,
            "first_chunk": first_chunk,
            "second_chunk": second_chunk,
        }
    )
    return render(request, "experiment_planning/stages/4.1.html", context)


@login_required
@get_experiment_data()
@track_user_progress(stage=4.2)
def experiment_planning_4_2(request):
    prefix = "stage4_2_"
    initial_results_matrix = make_initial_results_matrix(
        variant_num=request.session["variant_number"]
    )
    selected_model = get_selected_model(
        optional_component=request.session.get("selected_optional_model_component"),
        factors_num=request.factors_num,
    )
    true_cols_dct = get_planning_matrix_dct(
        request.planning_matrix_columns,
        optional_component=request.session.get("selected_optional_model_component"),
        factors_num=request.factors_num,
    )
    true_experiments_results_matrix = make_experiments_results_matrix(
        initial_results_matrix,
        model_matrix={},
        variant_num=request.session["variant_number"],
        prefix=prefix,
    )

    if request.method == "POST":
        response = {
            prefix + col: [
                float(val) == ref if val else ref is None
                for val, ref in zip(request.POST.getlist(prefix + col), true_lst)
            ]
            for col, true_lst in true_cols_dct.items()
        }
        response.update(
            {
                prefix + col: [
                    float(val) == ref if val else ref is None
                    for val, ref in zip(
                        request.POST.getlist(prefix + col),
                        true_experiments_results_matrix[prefix + col],
                    )
                ]
                for col in request.experiment_results_columns
            }
        )
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 4.2:
            if all(valid_ans):
                request.session["score"] += sum(len(lst) for lst in response.values())
                request.session["last_completed_step"] = 4.2
                record_stage_completion(request, 4.2)
            else:
                request.session["mistakes"] += 0.3  # soft penalty

        return JsonResponse(response)

    context = get_base_context(request=request, stage=4.2)
    context.update(
        {
            "stage_title": "Этап 4.2: заполнение матрицы планирования",
            "show_info_button": False,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_4_1",
            "next_url": "experiment_planning_5",
            "next_enabled": request.session.get("last_completed_step", 0) >= 4
            or request.user.is_staff,
            "selected_model": selected_model,
            "initial_results_matrix": initial_results_matrix,
            "planning_matrix_columns": list(true_cols_dct.keys()),
            "planning_matrix_columns_save_data": [
                prefix + col for col in list(true_cols_dct.keys())
            ],
            "experiment_results_columns": request.experiment_results_columns,
            "experiment_results_columns_save_data": [
                prefix + col for col in request.experiment_results_columns
            ],
            "cols_to_check": [prefix + col for col in list(true_cols_dct.keys())]
            + [prefix + col for col in request.experiment_results_columns],
            "rows_num": 2**request.factors_num,
            "rows_num_sm": 2**request.factors_num - 1,
            "use_dynamic_container": True,
        }
    )
    return render(request, "experiment_planning/stages/4.2.html", context)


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
            prefix + "y_avg": [
                is_almost_equal(val, ref, 0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "y_avg"),
                    true_calculated_values["y_avg"],
                )
            ],
            prefix + "s2": [
                is_almost_equal(val, ref, 0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "s2"), true_calculated_values["s2"]
                )
            ],
            prefix + "s": [
                is_almost_equal(val, ref, 0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "s"), true_calculated_values["s"]
                )
            ],
            prefix + "u_min": [
                is_almost_equal(val, ref, 0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "u_min"),
                    true_calculated_values["u_min"],
                )
            ],
            prefix + "u_max": [
                is_almost_equal(val, ref, 0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "u_max"),
                    true_calculated_values["u_max"],
                )
            ],
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        logger.info(response.items())
        logger.info(valid_ans)
        if request.session.get("last_completed_step", 0) < 5:
            if all(valid_ans):
                request.session["score"] += sum(len(lst) for lst in response.values())
                request.session["last_completed_step"] = 5
                record_stage_completion(request, 5)
            else:
                request.session["mistakes"] += 0.5

        return JsonResponse(response)

    context = get_base_context(request=request, stage=5)
    context.update(
        {
            "stage_title": "Этап 5. Вычисления",
            "show_info_button": True,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_4_2",
            "next_url": "experiment_planning_6",
            "next_enabled": request.session.get("last_completed_step", 0) >= 5
            or request.user.is_staff,
            "use_dynamic_container": True,
            "y_columns": request.experiment_results_columns,
            "experiments_result_matrix": make_experiments_results_matrix(
                {}, {}, variant_num=request.session["variant_number"], prefix=prefix
            ),
            "calculation_matrix_columns": [
                prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]
            ],
            "rows_num_sm": 2**request.factors_num - 1,
        }
    )
    return render(request, "experiment_planning/stages/5.html", context)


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
            prefix + "u_table_value": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "u_table_value"), [true_u_table_value]
                )
            ]
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 6:
            request.session["mistakes"] = int(request.session["mistakes"])
            if all(valid_ans):
                request.session["score"] += sum(len(lst) for lst in response.values())
                request.session["last_completed_step"] = 6
                record_stage_completion(request, 6)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=6)
    context.update(
        {
            "stage_title": "Этап 6. Обработка результатов параллельных опытов: U-критерий",
            "show_info_button": True,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_5",
            "next_url": "experiment_planning_7",
            "next_enabled": request.session.get("last_completed_step", 0) >= 6
            or request.user.is_staff,
            "use_dynamic_container": True,
            "calculated_values": calculated_values,
            "grubbs_matrix": get_grubbs_matrix(),
            "rows_num_sm": 2**request.factors_num - 1,
        }
    )
    return render(request, "experiment_planning/stages/6.html", context)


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
        are_standout_values = "no"
        response = {
            prefix + "are_standout_values": request.POST.get(
                prefix + "are_standout_values"
            )
            == are_standout_values,
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 7:
            if all(valid_ans):
                request.session["score"] += len(valid_ans)
                request.session["last_completed_step"] = 7
                record_stage_completion(request, 7)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=7)
    context.update(
        {
            "stage_title": "Этап 7. U-критерий: Поиск резко выделяющихся значений",
            "show_info_button": True,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_6",
            "next_url": "experiment_planning_8",
            "next_enabled": request.session.get("last_completed_step", 0) >= 7
            or request.user.is_staff,
            "use_dynamic_container": True,
            "experiments_result_matrix": make_experiments_results_matrix(
                {}, {}, variant_num=request.session["variant_number"], prefix=prefix
            ),
            "y_columns": request.experiment_results_columns,
            "calculated_values": calculated_values,
            "u_table": get_grubbs_criterion(
                m=request.experiment_planning.m, alpha=request.experiment_planning.alpha
            ),
            "rows_num_sm": 2**request.factors_num - 1,
        }
    )
    return render(request, "experiment_planning/stages/7.html", context)


@login_required
@get_experiment_data()
@track_user_progress(stage=8)
def experiment_planning_8(request):
    prefix = "stage8_"
    if request.method == "POST":
        fisher_dof = int(request.experiment_planning.m) - 1
        true_fisher_table_value = get_fisher(
            fisher_dof, fisher_dof, request.experiment_planning.alpha
        )
        response = {
            prefix + "fisher": [
                float(val) == ref if val else ref is None
                for val, ref in zip(
                    request.POST.getlist(prefix + "fisher"), [true_fisher_table_value]
                )
            ]
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 8:
            if all(valid_ans):
                request.session["score"] += sum(len(lst) for lst in response.values())
                request.session["last_completed_step"] = 8
                record_stage_completion(request, 8)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=8)
    context.update(
        {
            "stage_title": "Этап 8. Обработка результатов параллельных опытов: F-критерий",
            "show_info_button": False,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_7",
            "next_url": "experiment_planning_9",
            "next_enabled": request.session.get("last_completed_step", 0) >= 8
            or request.user.is_staff,
            "fisher_matrix_0": get_fisher_matrix_stage_8(alpha=0.05),
            "fisher_matrix_1": get_fisher_matrix_stage_8(alpha=0.1),
            "fisher_matrix_keys": list(range(1, 11)),
            "m": request.experiment_planning.m,
            "alpha": request.experiment_planning.alpha,
        }
    )
    return render(request, "experiment_planning/stages/8.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage9_")
@track_user_progress(stage=9)
def experiment_planning_9(request):
    prefix = "stage9_"
    fisher_dof = int(request.experiment_planning.m) - 1
    experiments_results_matrix = make_experiments_results_matrix(
        {}, {}, variant_num=request.session["variant_number"], prefix=prefix
    )
    calculated_values = lists_to_dict(
        request.calculations["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    )
    true_fisher_table_value = get_fisher(
        row=fisher_dof, col=fisher_dof, alpha=request.experiment_planning.alpha
    )
    if request.method == "POST":
        is_homogenous_answer = "yes"
        if len(list(experiments_results_matrix.values())[0]) != len(
            request.calculations_after_filter["calculated_lists_matrix"]
        ):
            is_homogenous_answer = "no"

        given_fisher_value = request.POST.get(prefix + "fisher_value")
        response = {
            prefix + "y1": [
                is_almost_equal(val, ref, 0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "y1"),
                    request.filtered_true_exp_results[prefix + "y1"],
                )
            ],
            prefix + "y2": [
                is_almost_equal(val, ref, 0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "y2"),
                    request.filtered_true_exp_results[prefix + "y2"],
                )
            ],
            prefix + "y3": [
                is_almost_equal(val, ref, 0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "y3"),
                    request.filtered_true_exp_results[prefix + "y3"],
                )
            ],
            prefix + "fisher_value": (
                is_almost_equal(
                    given_value=given_fisher_value,
                    true_value=request.calculations_after_filter["fisher"],
                    precision=0.01,
                )
            ),
            prefix + "is_homogenous": request.POST.get(prefix + "is_homogenous")
            == is_homogenous_answer,
        }
        if request.session["variant_number"] not in [
            5,
            6,
        ]:  # can be checked another way
            response.update(
                {
                    prefix + "y4": [
                        is_almost_equal(val, ref, 0.01)
                        for val, ref in zip(
                            request.POST.getlist(prefix + "y4"),
                            request.filtered_true_exp_results[prefix + "y4"],
                        )
                    ]
                }
            )
        if request.session["variant_number"] == 2:
            response.update(
                {
                    prefix + "y5": [
                        is_almost_equal(val, ref, 0.01)
                        for val, ref in zip(
                            request.POST.getlist(prefix + "y5"),
                            request.filtered_true_exp_results[prefix + "y5"],
                        )
                    ],
                }
            )
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 9:
            if all(valid_ans):
                request.session["score"] += len(valid_ans)
                request.session["last_completed_step"] = 9
                record_stage_completion(request, 9)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=9)
    context.update(
        {
            "stage_title": "Этап 9. Проверка однородности дисперсии",
            "show_info_button": False,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_8",
            "next_url": "experiment_planning_10",
            "next_enabled": request.session.get("last_completed_step", 0) >= 9
            or request.user.is_staff,
            "use_dynamic_container": True,
            "experiments_result_matrix": experiments_results_matrix,
            "y_columns": request.experiment_results_columns,
            "calculated_values": calculated_values,
            "u_table": get_grubbs_criterion(
                m=request.experiment_planning.m, alpha=request.experiment_planning.alpha
            ),
            "f_table": true_fisher_table_value,
            "rows_num_sm": 2**request.factors_num - 1,
            "variant_num": request.session["variant_number"],
        }
    )
    return render(request, "experiment_planning/stages/9.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage10_")
@track_user_progress(stage=10)
def experiment_planning_10(request):
    prefix = "stage10_"
    x_cols_dct = get_planning_matrix_dct(
        request.planning_matrix_columns,
        optional_component=request.session.get("selected_optional_model_component"),
        factors_num=request.factors_num,
    )
    calculated_values = lists_to_dict(
        request.calculations_after_filter["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    )

    if request.method == "POST":
        response = {
            prefix + "model_coefficients": [
                is_almost_equal(given_value=val, true_value=ref, precision=0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "model_coefficients"),
                    request.calculations_after_filter["model_coefficients"],
                )
            ],
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 10:
            if all(valid_ans):
                request.session["score"] += sum(len(lst) for lst in response.values())
                request.session["last_completed_step"] = 10
                record_stage_completion(request, 10)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    selected_model = get_selected_model(
        optional_component=request.session.get("selected_optional_model_component"),
        factors_num=request.factors_num,
    )
    coefficient_names = [
        split_component(comp)[0] for comp in split_model(selected_model)
    ]
    context = get_base_context(request=request, stage=10)
    context.update(
        {
            "stage_title": "Этап 10. Определение коэффициентов модели",
            "show_info_button": False,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_9",
            "next_url": "experiment_planning_11",
            "next_enabled": request.session.get("last_completed_step", 0) >= 10
            or request.user.is_staff,
            "use_dynamic_container": True,
            "coefficient_names": coefficient_names,
            "experiments_result_matrix": request.cleaned_true_exp_results,
            "y_columns": request.experiment_results_columns,
            "calculated_values": calculated_values,
            "x_cols_dct": clean_none_vals(
                filter_experiments(
                    x_cols_dct, variant=request.session["variant_number"]
                )
            ),
            "rows_num_sm": len(list(request.cleaned_true_exp_results.values())[0]) - 1,
        }
    )
    return render(request, "experiment_planning/stages/10.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage11_")
@track_user_progress(stage=11)
def experiment_planning_11(request):
    prefix = "stage11_"
    calculated_values = lists_to_dict(
        request.calculations_after_filter["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    )

    if request.method == "POST":
        response = {
            prefix + "s2_y": [
                is_almost_equal(given_value=val, true_value=ref, precision=0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "s2_y"),
                    [request.calculations_after_filter["s2_y"]],
                )
            ],
            prefix + "s2_a": [
                is_almost_equal(given_value=val, true_value=ref, precision=0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "s2_a"),
                    [request.calculations_after_filter["s2_a"]],
                )
            ],
            prefix + "t_criterion": [
                is_almost_equal(given_value=val, true_value=ref, precision=0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "t_criterion"),
                    request.calculations_after_filter["t_criterion"],
                )
            ],
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 11:
            if all(valid_ans):
                request.session["score"] += sum(len(lst) for lst in response.values())
                request.session["last_completed_step"] = 11
                record_stage_completion(request, 11)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    selected_model = get_selected_model(
        optional_component=request.session.get("selected_optional_model_component"),
        factors_num=request.factors_num,
    )
    coefficient_names = [
        split_component(comp)[0] for comp in split_model(selected_model)
    ]

    context = get_base_context(request=request, stage=11)
    context.update(
        {
            "stage_title": "Этап 11. Статистическая значимость коэффициентов",
            "show_info_button": True,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_10",
            "next_url": "experiment_planning_12",
            "next_enabled": request.session.get("last_completed_step", 0) >= 11
            or request.user.is_staff,
            "calculated_values": calculated_values,
            "coefficients": list(
                zip(
                    coefficient_names,
                    request.calculations_after_filter["model_coefficients"],
                )
            ),
            "rows_num_sm": len(list(request.cleaned_true_exp_results.values())[0]) - 1,
        }
    )
    return render(request, "experiment_planning/stages/11.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage12_")
@track_user_progress(stage=12)
def experiment_planning_12(request):
    prefix = "stage12_"
    N = len(list(request.cleaned_true_exp_results.values())[0])

    if request.method == "POST":
        given_css = request.POST.get(prefix + "coefficient_stat_significance")
        response = {
            prefix + "coefficient_stat_significance": (
                float(given_css)
                == get_student(
                    m=request.experiment_planning.m,
                    N=N,
                    alpha=request.experiment_planning.alpha,
                )
                if given_css
                else False
            ),
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        logger.info(valid_ans)
        if request.session.get("last_completed_step", 0) < 12:
            if all(valid_ans):
                request.session["score"] += len(valid_ans)
                request.session["last_completed_step"] = 12
                record_stage_completion(request, 12)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=12)
    context.update(
        {
            "stage_title": "Этап 12. Статистическая значимость коэффициентов (табличный критерий)",
            "show_info_button": True,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_11",
            "next_url": "experiment_planning_13",
            "next_enabled": request.session.get("last_completed_step", 0) >= 12
            or request.user.is_staff,
            "m": request.experiment_planning.m,
            "alpha": request.experiment_planning.alpha,
            "N": N,
            "student_matrix": get_student_matrix(),
            "student_rows": [9, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28],
        }
    )
    return render(request, "experiment_planning/stages/12.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage13_")
@track_user_progress(stage=13)
def experiment_planning_13(request):
    prefix = "stage13_"
    selected_model = get_selected_model(
        optional_component=request.session.get("selected_optional_model_component"),
        factors_num=request.factors_num,
    )
    coefficient_names = [
        split_component(comp)[0] for comp in split_model(selected_model)
    ]

    student_coef = get_student(
        m=request.experiment_planning.m,
        N=len(list(request.cleaned_true_exp_results.values())[0]),
        alpha=request.experiment_planning.alpha,
    )

    if request.method == "POST":
        true_significance = set()
        for t in request.calculations_after_filter["t_criterion"]:
            if t > student_coef:
                true_significance.add(t)

        given_significance = [
            float(el) for el in request.POST.getlist(prefix + "significance")
        ]

        significance_mapping = [
            None for _ in range(len(request.calculations_after_filter["t_criterion"]))
        ]
        true_significance_count = {t: 0 for t in true_significance}

        for s in given_significance:
            if s in true_significance:
                count = true_significance_count[s]

                # Найти индекс нужного вхождения
                for idx, t in enumerate(
                    request.calculations_after_filter["t_criterion"]
                ):
                    if t == s:
                        if count == 0:  # Если это нужное вхождение
                            significance_mapping[idx] = s
                            break
                        count -= 1
                true_significance_count[s] += 1

        response = {
            prefix + "significance": [
                el in true_significance for el in significance_mapping
            ]
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 13:
            if all(valid_ans):
                request.session["score"] += sum(len(lst) for lst in response.values())
                request.session["last_completed_step"] = 13
                record_stage_completion(request, 13)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=13)
    context.update(
        {
            "stage_title": "Этап 13. Определение коэффициентов модели",
            "show_info_button": True,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_12",
            "next_url": "experiment_planning_14",
            "next_enabled": request.session.get("last_completed_step", 0) >= 13
            or request.user.is_staff,
            "coefficients_and_t": list(
                zip(
                    coefficient_names,
                    request.calculations_after_filter["model_coefficients"],
                    request.calculations_after_filter["t_criterion"],
                )
            ),
            "student_coef": student_coef,
        }
    )
    return render(request, "experiment_planning/stages/13.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage14_")
@track_user_progress(stage=14)
def experiment_planning_14(request):
    prefix = "stage14_"
    selected_model = get_selected_model(
        optional_component=request.session.get("selected_optional_model_component"),
        factors_num=request.factors_num,
    )
    coefficient_names = [
        split_component(comp)[0] for comp in split_model(selected_model)
    ]
    coefficients = list(
        zip(coefficient_names, request.calculations_after_filter["model_coefficients"])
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
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 14:
            if all(valid_ans):
                request.session["score"] += len(valid_ans)
                request.session["last_completed_step"] = 14
                record_stage_completion(request, 14)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=14)
    context.update(
        {
            "stage_title": "Этап 14. Уточнённая модель с закодированными факторами",
            "show_info_button": True,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_13",
            "next_url": "experiment_planning_15",
            "next_enabled": request.session.get("last_completed_step", 0) >= 14
            or request.user.is_staff,
            "selected_model": selected_model,
            "coefficients": coefficients,
        }
    )
    return render(request, "experiment_planning/stages/14.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage15_")
@track_user_progress(stage=15)
def experiment_planning_15(request):
    prefix = "stage15_"
    selected_model = get_selected_model(
        optional_component=request.session.get("selected_optional_model_component"),
        factors_num=request.factors_num,
    )
    specified_model_str = get_specified_model_str(
        selected_model,
        request.calculations_after_filter["model_coefficients"],
    )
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
            optional_component=request.session.get("selected_optional_model_component"),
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
        response = {  # TODO: now false positive answers possible but they have to be very close
            prefix
            + "specified_model_with_initial_factors": given_specified_model_with_initial_factors.replace(
                "/1", ""
            )
            == true_specified_model_with_initial_factors.replace("/1", ""),
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 15:
            if all(valid_ans):
                request.session["score"] += len(valid_ans)
                request.session["last_completed_step"] = 15
                record_stage_completion(request, 15)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=15)
    context.update(
        {
            "specified_model": specified_model_str,
            "central_values": central_values,
            "deltas": deltas,
            "positive_levels": positive_levels,
            "negative_levels": negative_levels,
        }
    )
    return render(request, "experiment_planning/15.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage16_")
@track_user_progress(stage=16)
def experiment_planning_16(request):
    prefix = "stage16_"
    selected_model = get_selected_model(
        optional_component=request.session.get("selected_optional_model_component"),
        factors_num=request.factors_num,
    )
    specified_model_str = get_specified_model_str(
        selected_model,
        request.calculations_after_filter["model_coefficients"],
    )
    x_cols_dct = get_planning_matrix_dct(
        request.planning_matrix_columns,
        optional_component=request.session.get("selected_optional_model_component"),
        factors_num=request.factors_num,
    )
    calculated_values = lists_to_dict(
        request.calculations_after_filter["calculated_lists_matrix"],
        [prefix + el for el in ["y_avg", "s2", "s", "u_min", "u_max"]],
    )

    if request.method == "POST":
        response = {
            prefix + "y_triangle": [
                is_almost_equal(given_value=val, true_value=ref, precision=0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "y_triangle"),
                    request.calculations_after_filter["y_triangle"],
                )
            ],
            prefix + "s2_ad": [
                is_almost_equal(given_value=val, true_value=ref, precision=0.01)
                for val, ref in zip(
                    request.POST.getlist(prefix + "s2_ad"),
                    [request.calculations_after_filter["s2_ad"]],
                )
            ],
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 16:
            if all(valid_ans):
                request.session["score"] += sum(len(lst) for lst in response.values())
                request.session["last_completed_step"] = 16
                record_stage_completion(request, 16)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=16)
    context.update(
        {
            "stage_title": "Этап 16. Дисперсия адекватности",
            "show_info_button": False,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_15",
            "next_url": "experiment_planning_17",
            "next_enabled": request.session.get("last_completed_step", 0) >= 16
            or request.user.is_staff,
            "selected_model": selected_model,
            "specified_model": specified_model_str,
            "experiments_result_matrix": request.cleaned_true_exp_results,
            "y_columns": request.experiment_results_columns,
            "calculated_values": calculated_values,
            "x_cols_dct": clean_none_vals(
                filter_experiments(
                    x_cols_dct, variant=request.session["variant_number"]
                )
            ),
            "rows_num_sm": len(list(request.cleaned_true_exp_results.values())[0]) - 1,
        }
    )
    return render(request, "experiment_planning/stages/16.html", context)


@login_required
@get_experiment_data(do_calculations=True, prefix="stage17_")
@track_user_progress(stage=17)
def experiment_planning_17(request):
    prefix = "stage17_"

    if request.method == "POST":
        given_f_calc = request.POST.get(prefix + "f_calc")
        given_f_table = request.POST.get(prefix + "f_table")
        fisher_dof = int(request.experiment_planning.m) - 1
        true_f_table = get_fisher(
            row=fisher_dof * request.calculations_after_filter["N"],
            col=request.calculations_after_filter["N"]
            - request.calculations_after_filter["significant_coefs"],
            alpha=request.experiment_planning.alpha,
        )
        is_adequate_answer = (
            "yes"
            if request.calculations_after_filter["f_calc"] <= true_f_table
            else "no"
        )

        response = {
            prefix + "f_calc": (
                is_almost_equal(
                    given_value=given_f_calc,
                    true_value=request.calculations_after_filter["f_calc"],
                    precision=0.01,
                )
            ),
            prefix + "f_table": (
                true_f_table == float(given_f_table) if given_f_table else False
            ),
            prefix + "is_adequate": request.POST.get(prefix + "is_adequate")
            == is_adequate_answer,
        }
        valid_ans = [
            all(val) if isinstance(val, (list, tuple)) else val
            for key, val in response.items()
        ]
        if request.session.get("last_completed_step", 0) < 17:
            if all(valid_ans):
                request.session["score"] += len(valid_ans)
                request.session["last_completed_step"] = 17
                record_stage_completion(request, 17)
            else:
                request.session["mistakes"] += 1

        return JsonResponse(response)

    context = get_base_context(request=request, stage=17)
    context.update(
        {
            "stage_title": "Этап 17. Проверка адекватности модели",
            "show_info_button": False,
            "show_score": True,
            "show_navigation": True,
            "prev_url": "experiment_planning_16",
            "next_url": None,
            "next_enabled": False,
            "m": request.experiment_planning.m,
            "alpha": request.experiment_planning.alpha,
            "s2_y": request.calculations_after_filter["s2_y"],
            "s2_ad": request.calculations_after_filter["s2_ad"],
            "fisher_matrix_0": get_fisher_matrix_stage_17(alpha=0.05),
            "fisher_matrix_1": get_fisher_matrix_stage_17(alpha=0.1),
            "fisher_matrix_keys": list(range(12, 26, 2)) + [28, 32, 64],
        }
    )
    return render(request, "experiment_planning/stages/17.html", context)


@login_required
@track_user_progress(stage=18)
def experiment_planning_completed(request):
    request.session.pop("variant_number", None)
    request.session.pop("last_completed_step", None)
    request.session.pop("selected_optional_model_component", None)
    request.session.pop("test_started", None)
    request.session.pop("mistakes", None)
    request.session.pop("variant_type", None)

    context = {
        "user": request.user,
        "last_completed_step": 0,
        "score": request.session["score"],
        "stage_title": "Завершено",
        "show_info_button": False,
        "show_score": False,
        "show_navigation": True,
    }
    return render(request, "experiment_planning/stages/completed.html", context)


@login_required
@get_experiment_data(do_calculations=True)
def get_correct_values(request):
    """
    API endpoint для получения правильных значений текущего этапа.
    Доступен только для администраторов.
    """
    if not request.user.is_staff:
        return JsonResponse({"error": "Permission denied"}, status=403)

    from main.admin_helpers import get_correct_values_for_stage

    stage = request.GET.get("stage")
    if not stage:
        return JsonResponse({"error": "Stage parameter required"}, status=400)

    try:
        stage = float(stage)
    except ValueError:
        return JsonResponse({"error": "Invalid stage parameter"}, status=400)

    correct_values = get_correct_values_for_stage(request, stage)

    if correct_values is None:
        return JsonResponse({"error": "Unable to get correct values"}, status=400)

    return JsonResponse({"correct_values": correct_values})


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def request_to_ollama(request):
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    model = data.get("model")
    prompt = data.get("prompt")

    if not model or not prompt:
        return JsonResponse({"error": "Missing model or prompt in request"}, status=400)

    data = {"model": model, "prompt": prompt}

    api_endpoint = "/api/generate"
    full_url = urlunparse(
        (
            "http",
            f"{settings.OLLAMA_BACKEND_HOST}:{settings.OLLAMA_BACKEND_PORT}",
            api_endpoint,
            "",
            "",
            "",
        )
    )

    try:
        response = requests.post(
            full_url, headers=settings.OLLAMA_BACKEND_HEADERS, data=json.dumps(data)
        )
        response.raise_for_status()
        full_response_text = ""
        # ответ от ollama это много jsons разделенных переводом строки, в каждом из которых есть "response" с частью
        # ответа, поэтому соединим все ответы в один и отправим в UI
        for line in response.text.split("\n"):
            if line.strip():
                try:
                    json_response = json.loads(line)
                    full_response_text += json_response.get("response", "")
                except json.JSONDecodeError:
                    continue

        # позже добавил логику с логированием запроса студента к LLM для статистики
        # UserActions.objects.create(
        #     user_id=request.user.id,
        #     action_type="OLLAMA_REQUEST",
        #     details=json.dumps(data)
        # )

        return JsonResponse({"response": full_response_text.strip()})
    except requests.RequestException as e:
        error_message = str(e)
        return JsonResponse(
            {"error": "Failed to contact Ollama backend", "details": error_message},
            status=500,
        )


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def log_analytics_event(request):
    """
    Endpoint to receive analytics events from frontend.
    Receives batch of events and stores them in UserInteractionLog.
    """
    try:
        data = json.loads(request.body)
        events = data.get("events", [])

        if not events:
            return JsonResponse(
                {"status": "error", "message": "No events provided"}, status=400
            )

        # Create log entries
        logs_to_create = []
        for event in events:
            try:
                # Преобразуем session_id в UUID
                session_id_str = event.get("session_id")
                try:
                    if session_id_str and session_id_str != "unknown":
                        session_id = uuid.UUID(session_id_str)
                    else:
                        # Генерируем новый UUID для неизвестных сессий
                        session_id = uuid.uuid4()
                except (ValueError, TypeError):
                    # Если невалидный UUID, генерируем новый
                    session_id = uuid.uuid4()

                logs_to_create.append(
                    UserInteractionLog(
                        user=request.user,
                        session_id=session_id,
                        event_type=event.get("event_type", "CLICK"),
                        page=event.get("page", request.path),
                        element_id=event.get("element_id"),
                        element_type=event.get("element_type"),
                        event_data=event.get("event_data"),
                        duration=event.get("duration"),
                    )
                )
            except Exception as e:
                logger.warning(f"Failed to process event: {e}", exc_info=True)
                continue

        # Bulk create
        if logs_to_create:
            UserInteractionLog.objects.bulk_create(logs_to_create)

        return JsonResponse({"status": "success", "logged_count": len(logs_to_create)})

    except json.JSONDecodeError:
        return JsonResponse({"status": "error", "message": "Invalid JSON"}, status=400)
    except Exception as e:
        logger.error(f"Error logging analytics: {e}")
        return JsonResponse({"status": "error", "message": str(e)}, status=500)


@login_required
def analytics_dashboard(request):
    """
    Main analytics dashboard for instructors.
    Shows overview of student activity and performance.
    """
    if not request.user.is_staff:
        raise PermissionDenied

    # Date range filter
    days = int(request.GET.get("days", 7))
    start_date = timezone.now() - timedelta(days=days)

    # Overall statistics
    total_users = CustomUser.objects.filter(is_staff=False).count()
    active_users = (
        UserActions.objects.filter(completed_step_at__gte=start_date)
        .values("user")
        .distinct()
        .count()
    )

    total_interactions = UserInteractionLog.objects.filter(
        timestamp__gte=start_date
    ).count()

    total_completions = UserActions.objects.filter(
        completed_step_num=STAGE_INDEX_COMPLETED, completed_step_at__gte=start_date
    ).count()

    # Top active users
    top_users = (
        UserInteractionLog.objects.filter(timestamp__gte=start_date)
        .values("user__username", "user__first_name")
        .annotate(interaction_count=Count("id"))
        .order_by("-interaction_count")[:10]
    )

    # Event type distribution
    event_distribution = (
        UserInteractionLog.objects.filter(timestamp__gte=start_date)
        .values("event_type")
        .annotate(count=Count("id"))
        .order_by("-count")
    )

    # Завершенные шаги по дням (отдельный график)
    daily_completed_steps = list(
        UserActions.objects.filter(completed_step_at__gte=start_date)
        .extra(select={"day": "DATE(completed_step_at)"})
        .values("day")
        .annotate(actions=Count("id"))
        .order_by("day")
    )

    # Взаимодействия по дням (отдельный график)
    daily_interactions = list(
        UserInteractionLog.objects.filter(timestamp__gte=start_date)
        .extra(select={"day": "DATE(timestamp)"})
        .values("day")
        .annotate(actions=Count("id"))
        .order_by("day")
    )

    # Ошибки по дням (отдельный график)
    daily_errors = list(
        UserInteractionLog.objects.filter(timestamp__gte=start_date, event_type="ERROR")
        .extra(select={"day": "DATE(timestamp)"})
        .values("day")
        .annotate(actions=Count("id"))
        .order_by("day")
    )

    # Ошибки для просмотра с поиском
    errors_query = UserInteractionLog.objects.filter(
        timestamp__gte=start_date, event_type="ERROR"
    ).select_related("user")

    # Универсальный поиск по всем полям
    search_query = request.GET.get("search", "").strip()
    if search_query:
        errors_query = errors_query.filter(
            Q(user__username__icontains=search_query)
            | Q(user__first_name__icontains=search_query)
            | Q(event_data__message__icontains=search_query)
            | Q(event_data__filename__icontains=search_query)
            | Q(page__icontains=search_query)
        )

    errors = errors_query.order_by("-timestamp")[:50]

    context = {
        "total_users": total_users,
        "active_users": active_users,
        "total_interactions": total_interactions,
        "total_completions": total_completions,
        "top_users": top_users,
        "event_distribution": event_distribution,
        "daily_completed_steps": daily_completed_steps,
        "daily_interactions": daily_interactions,
        "daily_errors": daily_errors,
        "errors": errors,
        "days": days,
        "search_query": search_query,
    }

    return render(request, "analytics/dashboard.html", context)


@login_required
def export_analytics_csv(request):
    """
    Export analytics data to CSV.
    """
    if not request.user.is_staff:
        raise PermissionDenied

    # Get filter parameters
    days = int(request.GET.get("days", 30))
    start_date = timezone.now() - timedelta(days=days)

    # Query data
    interactions = (
        UserInteractionLog.objects.filter(timestamp__gte=start_date)
        .select_related("user")
        .order_by("-timestamp")
    )

    # Create CSV response
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="analytics_{timezone.now().strftime("%Y%m%d")}.csv"'
    )

    writer = csv.writer(response)
    writer.writerow(
        [
            "Timestamp",
            "User",
            "First Name",
            "Session ID",
            "Event Type",
            "Page",
            "Element ID",
            "Element Type",
            "Duration (ms)",
            "Event Data",
        ]
    )

    for log in interactions:
        writer.writerow(
            [
                log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                log.user.username,
                log.user.first_name,
                str(log.session_id),
                log.event_type,
                log.page,
                log.element_id or "",
                log.element_type or "",
                log.duration or "",
                json.dumps(log.event_data) if log.event_data else "",
            ]
        )

    return response


@login_required
def export_analytics_excel(request):
    """
    Export analytics data to Excel.
    Requires openpyxl to be installed.
    """
    if not request.user.is_staff:
        raise PermissionDenied

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
    except ImportError:
        return HttpResponse("openpyxl is not installed", status=500)

    # Get filter parameters
    days = int(request.GET.get("days", 30))
    start_date = timezone.now() - timedelta(days=days)

    # Create workbook
    wb = Workbook()

    # Sheet 1: User Interactions
    ws1 = wb.active
    ws1.title = "Interactions"

    # Headers
    headers = [
        "Timestamp",
        "User",
        "First Name",
        "Event Type",
        "Page",
        "Element",
        "Duration (ms)",
    ]
    ws1.append(headers)

    # Style headers
    for cell in ws1[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill(
            start_color="CCE5FF", end_color="CCE5FF", fill_type="solid"
        )

    # Data
    interactions = (
        UserInteractionLog.objects.filter(timestamp__gte=start_date)
        .select_related("user")
        .order_by("-timestamp")[:5000]
    )  # Limit for performance

    for log in interactions:
        ws1.append(
            [
                log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                log.user.username,
                log.user.first_name,
                log.event_type,
                log.page,
                log.element_id or "",
                log.duration or "",
            ]
        )

    # Sheet 2: Summary Statistics
    ws2 = wb.create_sheet("Summary")
    ws2.append(["Metric", "Value"])

    total_users = (
        UserActions.objects.filter(completed_step_at__gte=start_date)
        .values("user")
        .distinct()
        .count()
    )
    total_interactions = interactions.count()

    ws2.append(["Period (days)", days])
    ws2.append(["Active Users", total_users])
    ws2.append(["Total Interactions", total_interactions])

    # Save to response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="analytics_{timezone.now().strftime("%Y%m%d")}.xlsx"'
    )
    wb.save(response)

    return response


@login_required
def analytics_api_stats(request):
    """
    API endpoint for analytics statistics.
    Returns JSON data for charts and visualizations.
    """
    if not request.user.is_staff:
        return JsonResponse({"error": "Permission denied"}, status=403)

    days = int(request.GET.get("days", 7))
    start_date = timezone.now() - timedelta(days=days)

    # Event types over time
    events_by_type = (
        UserInteractionLog.objects.filter(timestamp__gte=start_date)
        .values("event_type")
        .annotate(count=Count("id"))
    )

    # Most active pages
    active_pages = (
        UserInteractionLog.objects.filter(timestamp__gte=start_date)
        .values("page")
        .annotate(visits=Count("id"))
        .order_by("-visits")[:10]
    )

    # User engagement
    user_engagement = (
        UserInteractionLog.objects.filter(timestamp__gte=start_date)
        .values("user__username", "user__first_name")
        .annotate(interactions=Count("id"), avg_duration=Avg("duration"))
        .order_by("-interactions")[:20]
    )

    # Hourly distribution
    hourly_dist = (
        UserInteractionLog.objects.filter(timestamp__gte=start_date)
        .extra(select={"hour": "EXTRACT(hour FROM timestamp)"})
        .values("hour")
        .annotate(count=Count("id"))
        .order_by("hour")
    )

    return JsonResponse(
        {
            "events_by_type": list(events_by_type),
            "active_pages": list(active_pages),
            "user_engagement": list(user_engagement),
            "hourly_distribution": list(hourly_dist),
        }
    )


@login_required
def analytics_api_errors(request):
    """
    API endpoint for errors search.
    Returns JSON data for AJAX updates.
    """
    if not request.user.is_staff:
        return JsonResponse({"error": "Permission denied"}, status=403)

    days = int(request.GET.get("days", 7))
    start_date = timezone.now() - timedelta(days=days)
    search_query = request.GET.get("search", "").strip()

    errors_query = UserInteractionLog.objects.filter(
        timestamp__gte=start_date, event_type="ERROR"
    ).select_related("user")

    if search_query:
        errors_query = errors_query.filter(
            Q(user__username__icontains=search_query)
            | Q(user__first_name__icontains=search_query)
            | Q(event_data__message__icontains=search_query)
            | Q(event_data__filename__icontains=search_query)
            | Q(page__icontains=search_query)
        )

    errors = errors_query.order_by("-timestamp")[:50]

    errors_data = [
        {
            "timestamp": error.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "user_name": error.user.first_name,
            "username": error.user.username,
            "page": error.page,
            "message": error.event_data.get("message", "") if error.event_data else "",
            "filename": error.event_data.get("filename", "")
            if error.event_data
            else "",
            "lineno": error.event_data.get("lineno", "") if error.event_data else "",
            "colno": error.event_data.get("colno", "") if error.event_data else "",
        }
        for error in errors
    ]

    return JsonResponse({"errors": errors_data, "count": len(errors_data)})
