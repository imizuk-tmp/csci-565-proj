from asgiref.sync import async_to_sync
from channels.generic.websocket import JsonWebsocketConsumer
from django.db import transaction

from . import online
from .models import Room


class PingConsumer(JsonWebsocketConsumer):
    """Placeholder that proves WebSockets work."""

    def connect(self):
        self.accept()

    def receive_json(self, content):
        self.send_json({"pong": content})


class RoomConsumer(JsonWebsocketConsumer):
    """One open room page. Gets actions from its player and sends every state change to both."""

    def connect(self):
        self.code = self.scope["url_route"]["kwargs"]["code"]
        user = self.scope["user"]
        room = Room.objects.filter(code=self.code).first()
        self.seat = online.seat_of(room.state, user) if room and user.is_authenticated else None
        if not self.seat:
            self.close()
            return
        async_to_sync(self.channel_layer.group_add)(online.group(self.code), self.channel_name)
        self.accept()
        self.send_json({"state": online.public(room.state)})

    def disconnect(self, close_code):
        async_to_sync(self.channel_layer.group_discard)(online.group(self.code), self.channel_name)

    def receive_json(self, content):
        with transaction.atomic():
            room = Room.objects.select_for_update().get(code=self.code)
            error = online.handle(room.state, self.seat, content)
            if error:
                self.send_json({"error": error})
                return
            online.save_results(room.state)
            room.save()
        online.broadcast(self.code, room.state)

    def room_state(self, event):
        """Called for each broadcast to this room's group."""
        self.send_json({"state": event["state"]})
