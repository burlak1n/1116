from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from main.models import UserActions, Exams
from django.db.models import Max, OuterRef, Subquery


def send_activity_update():
    """
    Отправляет обновление статистики активности участников через WebSocket.
    """
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    
    try:
        last_exam_id = Exams.objects.latest("id").id
        recent_actions = UserActions.objects.filter(
            regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
            exam_id=last_exam_id,
        )
        user_actions = UserActions.objects.filter(
            regression_analysis_type=UserActions.RegressionAnalysisType.EXPERIMENT_PLANNING,
            exam_id=last_exam_id,
            attempt_num=Subquery(
                recent_actions.filter(user_id=OuterRef("user_id"))
                .values("user_id")
                .annotate(max_attempt_num=Max("attempt_num"))
                .values("max_attempt_num")[:1]
            ),
        )
        
        user_and_max_step = {}
        for action in user_actions:
            if action.user_id not in user_and_max_step:
                user_and_max_step[action.user_id] = action.completed_step_num
            elif action.completed_step_num > user_and_max_step[action.user_id]:
                user_and_max_step[action.user_id] = action.completed_step_num
        
        anon_and_max_step = {}
        for i, (key, value) in enumerate(user_and_max_step.items()):
            anon_user = f"Участник {i + 1}"
            anon_and_max_step[anon_user] = value
        
        anon_and_max_step = dict(
            sorted(anon_and_max_step.items(), key=lambda item: item[1])
        )
        
        data = {
            "users": list(anon_and_max_step.keys()),
            "completed_steps": list(anon_and_max_step.values()),
        }
        
        async_to_sync(channel_layer.group_send)(
            "activity_updates",
            {
                "type": "activity_update",
                "data": data,
            }
        )
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error sending activity update: {e}")
