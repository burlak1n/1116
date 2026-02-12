from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models import Max, OuterRef, Q, Subquery

from main.models import Exams, UserActions
from main.stages import STAGE_INDEX_COMPLETED, index_to_stage


def get_time_remaining_per_user(user_actions_queryset):
    """По действиям попытки возвращает dict: user_id -> минуты до конца или None."""
    actions = list(user_actions_queryset.values("user_id", "completed_step_num", "completed_step_at"))
    by_user = {}
    for a in actions:
        uid = a["user_id"]
        if uid not in by_user:
            by_user[uid] = []
        by_user[uid].append((a["completed_step_num"], a["completed_step_at"]))
    result = {}
    for uid, steps in by_user.items():
        start_time = None
        last_idx = -1
        last_time = None
        for idx, t in steps:
            if idx == 0:
                start_time = t
            if idx > last_idx:
                last_idx = idx
                last_time = t
        if start_time is None or last_time is None or last_idx < 1:
            result[uid] = None
            continue
        elapsed = (last_time - start_time).total_seconds()
        steps_done = last_idx + 1
        remaining = STAGE_INDEX_COMPLETED - last_idx
        if remaining <= 0:
            result[uid] = 0
            continue
        avg_sec = elapsed / steps_done
        result[uid] = max(0, round(avg_sec * remaining / 60))
    return result


def get_stage_durations_per_user(user_actions_queryset):
    """
    Для попыток в контрольном режиме (exam_id не null): по каждому user_id
    возвращает list[int] — длительности этапов в секундах (от этапа 0→1, 1→2, …).
    Для без экзамена возвращает None.
    """
    actions = list(
        user_actions_queryset.filter(exam_id__isnull=False).values(
            "user_id", "completed_step_num", "completed_step_at"
        )
    )
    by_user = {}
    for a in actions:
        uid = a["user_id"]
        if uid not in by_user:
            by_user[uid] = []
        by_user[uid].append((a["completed_step_num"], a["completed_step_at"]))
    result = {}
    for uid, steps in by_user.items():
        steps_sorted = sorted(steps, key=lambda x: x[0])
        if len(steps_sorted) < 2:
            result[uid] = None
            continue
        durations = []
        for i in range(1, len(steps_sorted)):
            delta = (steps_sorted[i][1] - steps_sorted[i - 1][1]).total_seconds()
            durations.append(int(round(delta)))
        result[uid] = durations
    return result


def send_activity_update():
    """
    Отправляет обновление статистики активности участников через WebSocket.
    """
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return

    try:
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
            idx = action.completed_step_num
            if action.user_id not in user_and_max_step or idx > user_and_max_step[action.user_id]:
                user_and_max_step[action.user_id] = idx

        time_remaining = get_time_remaining_per_user(user_actions)
        stage_durations = get_stage_durations_per_user(user_actions)
        sorted_users = sorted(user_and_max_step.items(), key=lambda x: x[1], reverse=True)
        anon_and_max_step = {f"Участник {i + 1}": index_to_stage(idx) for i, (_, idx) in enumerate(sorted_users)}
        time_remaining_minutes = [time_remaining.get(uid) for uid, _ in sorted_users]
        stage_durations_seconds = [stage_durations.get(uid) for uid, _ in sorted_users]

        data = {
            "users": list(anon_and_max_step.keys()),
            "completed_steps": list(anon_and_max_step.values()),
            "time_remaining_minutes": time_remaining_minutes,
            "stage_durations_seconds": stage_durations_seconds,
        }

        async_to_sync(channel_layer.group_send)(
            "activity_updates",
            {
                "type": "activity_update",
                "data": data,
            },
        )
    except Exception as e:
        import logging

        logger = logging.getLogger(__name__)
        logger.error(f"Error sending activity update: {e}")
