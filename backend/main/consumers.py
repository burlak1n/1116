import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth import get_user_model
from django.db.models import Max, OuterRef, Q, Subquery

from main.models import Exams, UserActions
from main.stages import index_to_stage
from main.websocket_utils import get_stage_durations_per_user, get_time_remaining_per_user

User = get_user_model()


class ActivityConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_group_name = "activity_updates"

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)

        await self.accept()

        await self.send_initial_data()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message = text_data_json.get("message")

        if message == "get_activity":
            await self.send_initial_data()

    async def activity_update(self, event):
        data = event["data"]
        await self.send(text_data=json.dumps(data))

    async def send_initial_data(self):
        data = await self.get_activity_data()
        await self.send(text_data=json.dumps(data))

    @database_sync_to_async
    def get_activity_data(self):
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
        return {
            "users": list(anon_and_max_step.keys()),
            "completed_steps": list(anon_and_max_step.values()),
            "time_remaining_minutes": time_remaining_minutes,
            "stage_durations_seconds": stage_durations_seconds,
        }
