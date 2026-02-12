from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models import Max, OuterRef, Q, Subquery

from main.models import Exams, UserActions
from main.stages import index_to_stage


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

        anon_and_max_step = {
            f"Участник {i + 1}": index_to_stage(idx)
            for i, (_, idx) in enumerate(
                sorted(user_and_max_step.items(), key=lambda x: x[1], reverse=True)
            )
        }

        data = {
            "users": list(anon_and_max_step.keys()),
            "completed_steps": list(anon_and_max_step.values()),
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
