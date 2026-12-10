from django.urls import path

from . import consumers

websocket_urlpatterns = [
    path("ws/ping/", consumers.PingConsumer.as_asgi()),
    path("ws/room/<str:code>/", consumers.RoomConsumer.as_asgi()),
]
