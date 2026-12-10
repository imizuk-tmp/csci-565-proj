from django.conf import settings
from django.db import models


class GameResult(models.Model):
    """One row per player per finished match. Shared contract: see README before changing."""

    player = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="results")
    score = models.IntegerField(default=0)
    won = models.BooleanField(default=False)
    finished_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-finished_at"]

    def __str__(self):
        return f"{self.player} {self.score}{' W' if self.won else ''}"


class Room(models.Model):
    """An online 2-player game. The whole game state is one JSON blob (see game/online.py)."""

    code = models.CharField(max_length=8, unique=True)
    state = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.code
