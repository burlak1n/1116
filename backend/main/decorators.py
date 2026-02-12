import logging
from functools import wraps

from django.core.exceptions import PermissionDenied
from django.db.models import Max
from django.utils import timezone

from main.models import Exams, ExperimentPlannings, Factors, UserActions
from main.stages import index_to_stage, stage_to_index
from main.services import (
    clean_none_vals,
    dict_to_lists,
    filter_experiments,
    get_planning_matrix_dct,
    make_calculations,
    make_experiments_results_matrix,
)

logger = logging.getLogger(__name__)


def record_stage_completion(request, stage):
    """Записать завершение этапа при успешной проверке (вызывать из view после all(valid_ans))."""
    if not isinstance(stage, (int, float)) or stage < 1:
        return
    variant_number = request.session.get("variant_number")
    user_last_attempt_num = UserActions.objects.filter(
        user_id=request.user.id,
        regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
    ).aggregate(Max("attempt_num"))["attempt_num__max"]
    if user_last_attempt_num is None:
        return
    user_last_exam = None
    if request.session.get("variant_type") == "exam":
        user_last_exam_id = (
            UserActions.objects.filter(user_id=request.user.id)
            .exclude(exam_id=None)
            .aggregate(last_exam=Max("exam_id"))["last_exam"]
        )
        if user_last_exam_id:
            user_last_exam = Exams.objects.get(id=user_last_exam_id)
    completed_index = stage_to_index(stage)
    if UserActions.objects.filter(
        user_id=request.user.id,
        attempt_num=user_last_attempt_num,
        completed_step_num=completed_index,
        regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
    ).exists():
        return
    UserActions.objects.create(
        attempt_num=user_last_attempt_num,
        completed_step_num=completed_index,
        regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
        user_id=request.user.id,
        variant_num=variant_number,
        exam=user_last_exam,
    )
    logger.info(
        "Этап завершён (успешная проверка): user_id=%s, attempt=%s, этап=%s",
        request.user.id,
        user_last_attempt_num,
        index_to_stage(completed_index),
    )
    try:
        from main.websocket_utils import send_activity_update
        send_activity_update()
    except Exception:
        pass


def track_user_progress(stage):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_staff:
                available_step = request.session.get("last_completed_step", 0) + 1
                if available_step == 4:
                    available_step = 4.1
                if available_step == 5.1:
                    available_step = 4.2
                if not available_step >= stage:
                    raise PermissionDenied

            user_last_exam = None
            variant_type = request.session.get("variant_type", None)
            if variant_type == "exam":
                user_last_exam_id = (
                    UserActions.objects.filter(user_id=request.user.id)
                    .exclude(exam_id=None)
                    .aggregate(last_exam=Max("exam_id"))["last_exam"]
                )
                if user_last_exam_id:
                    user_last_exam = Exams.objects.get(id=user_last_exam_id)

            user_last_attempt_num = UserActions.objects.filter(
                user_id=request.user.id,
                regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
            ).aggregate(Max("attempt_num"))["attempt_num__max"]
            variant_number = request.session.get("variant_number")

            # Запись в БД только для этапа 18 (страница «Завершено» — заход = завершение)
            if stage == 18:
                completed_step_index = stage_to_index(18)
                if not UserActions.objects.filter(
                    user_id=request.user.id,
                    attempt_num=user_last_attempt_num,
                    completed_step_num=completed_step_index,
                    regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
                ).exists():
                    if 0 < request.session["mistakes"] < 1:
                        request.session["mistakes"] = 1
                    penalty = (
                        0.02 * request.session["score"] * request.session["mistakes"]
                    )
                    request.session["score"] -= penalty

                    if variant_type == "exam":
                        last_attempt = (
                            UserActions.objects.filter(
                                user_id=request.user.id, exam_id__isnull=False
                            )
                            .order_by("-completed_step_at")
                            .first()
                        )
                        attempt_count = (
                            UserActions.objects.filter(
                                user_id=request.user.id, exam_id=last_attempt.exam_id
                            )
                            .values("attempt_num")
                            .distinct()
                            .count()
                        )

                        logger.debug(f"exam attempt count: {attempt_count}")
                        while attempt_count > 1:
                            request.session["score"] *= 0.8
                            attempt_count -= 1

                        start_time = (
                            UserActions.objects.filter(
                                user_id=request.user.id,
                                attempt_num=user_last_attempt_num,
                                completed_step_num=stage_to_index(0),
                                exam_id=last_attempt.exam_id,
                            )
                            .order_by("completed_step_at")
                            .values_list("completed_step_at", flat=True)
                            .first()
                        )

                        duration_seconds = (timezone.now() - start_time).total_seconds()
                        logger.debug(f"test time: {duration_seconds}")

                        max_good_duration = 7200  # 120 минут
                        duration_seconds = min(duration_seconds, max_good_duration)
                        bonus = (max_good_duration - duration_seconds) * 0.05

                        request.session["score"] += bonus
                        request.session["score"] = round(request.session["score"], 2)

                    user_action = UserActions(
                        attempt_num=user_last_attempt_num,
                        completed_step_num=completed_step_index,
                        regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
                        user_id=request.user.id,
                        variant_num=variant_number,
                        exam=user_last_exam,
                        score=request.session["score"],
                        mistakes=int(request.session["mistakes"]),
                    )
                    user_action.save()
                    logger.info(
                        "Этап завершён: user_id=%s, attempt=%s, этап=%s",
                        request.user.id,
                        user_last_attempt_num,
                        index_to_stage(completed_step_index),
                    )
                    try:
                        from main.websocket_utils import send_activity_update
                        send_activity_update()
                    except Exception:
                        pass

            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator


def get_experiment_data(do_calculations=False, prefix=""):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if "variant_number" not in request.session:
                raise PermissionDenied

            variant_number = request.session["variant_number"]
            request.factors = Factors.objects.filter(experiment_planning=variant_number)
            request.experiment_planning = ExperimentPlannings.objects.filter(
                pk=variant_number
            ).first()
            request.factors_num = request.factors.exclude(delta_value=0).count()
            request.experiment_results_columns = [
                f"y{i}" for i in range(1, int(request.experiment_planning.m) + 1)
            ]

            if request.factors_num == 3:
                request.planning_matrix_columns = [
                    "x0",
                    "x1",
                    "x2",
                    "x3",
                    "x1x2",
                    "x1x3",
                    "x2x3",
                    "x1x2x3",
                ]
            if request.factors_num == 4:
                request.planning_matrix_columns = [
                    "x0",
                    "x1",
                    "x2",
                    "x3",
                    "x4",
                    "x1x2",
                    "x1x3",
                    "x1x4",
                    "x2x3",
                    "x2x4",
                    "x1x2x3",
                    "x1x2x4",
                    "x2x3x4",
                    "x1x2x3x4",
                ]

            if do_calculations:
                true_exp_results = make_experiments_results_matrix(
                    {}, {}, variant_num=request.session["variant_number"], prefix=prefix
                )
                true_exp_results_lists = dict_to_lists(
                    true_exp_results, 2**request.factors_num
                )
                planning_matrix_dct = get_planning_matrix_dct(
                    planning_matrix_columns=request.planning_matrix_columns,
                    optional_component=request.session.get(
                        "selected_optional_model_component", "x1x2"
                    ),
                    factors_num=request.factors_num,
                )
                logger.debug(f"true exp results: {true_exp_results}")
                logger.debug(f"true_exp_results_lists: {true_exp_results_lists}")
                logger.debug(f"planning matrix dct: {planning_matrix_dct}")
                request.calculations = make_calculations(
                    m=request.experiment_planning.m,
                    matrix=true_exp_results_lists,
                    factors_num=request.factors_num,
                    planning_matrix_dct=planning_matrix_dct,
                )

                filtered_true_exp_results = filter_experiments(
                    true_exp_results, variant=request.session["variant_number"]
                )
                filtered_true_exp_results_lists = dict_to_lists(
                    filtered_true_exp_results, 2**request.factors_num
                )

                request.filtered_true_exp_results = filtered_true_exp_results
                request.calculations_after_filter = make_calculations(
                    m=request.experiment_planning.m,
                    matrix=filtered_true_exp_results_lists,
                    factors_num=request.factors_num,
                    planning_matrix_dct=clean_none_vals(
                        filter_experiments(
                            planning_matrix_dct,
                            variant=request.session["variant_number"],
                        )
                    ),
                )
                request.cleaned_true_exp_results = clean_none_vals(
                    filtered_true_exp_results
                )
                logger.debug(
                    f"calculations after filter: {request.calculations_after_filter}"
                )
                logger.debug(
                    f"cleaned true exp results: {request.cleaned_true_exp_results}"
                )

            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator
