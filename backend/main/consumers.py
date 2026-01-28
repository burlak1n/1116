import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from main.models import UserActions, Exams
from django.db.models import Max, OuterRef, Subquery

User = get_user_model()


class ActivityConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_group_name = "activity_updates"
        
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        await self.send_initial_data()
    
    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
    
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
            
            return {
                "users": list(anon_and_max_step.keys()),
                "completed_steps": list(anon_and_max_step.values()),
            }
        except Exams.DoesNotExist:
            return {
                "users": [],
                "completed_steps": [],
            }
