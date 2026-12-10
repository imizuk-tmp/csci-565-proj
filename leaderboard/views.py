from django.db.models import Count, Max, Q, Sum
from django.shortcuts import render

from game.models import GameResult


def board(request):
    results = (
        GameResult.objects.values("player__username")
        .annotate(
            score=Sum("score"),
            wins=Count("id", filter=Q(won=True)),
            games=Count("id"),
            finished_at=Max("finished_at"),
        )
        .order_by("-score", "-wins", "player__username")
    )
    return render(request, "leaderboard/board.html", {"results": results})
