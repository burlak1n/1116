from django.urls import re_path
from main import consumers

websocket_urlpatterns = [
    re_path(r"ws/activity/$", consumers.ActivityConsumer.as_asgi()),
]
