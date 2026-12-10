from channels.generic.websocket import JsonWebsocketConsumer


class PingConsumer(JsonWebsocketConsumer):
    """Placeholder that proves WebSockets work. Multiplayer replaces this."""

    def connect(self):
        self.accept()

    def receive_json(self, content):
        self.send_json({"pong": content})
