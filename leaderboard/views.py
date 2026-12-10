from django.shortcuts import render

from game.models import GameResult


def board(request):
    results = GameResult.objects.select_related("player").order_by("-score", "finished_at")
    return render(request, "leaderboard/board.html", {"results": results})
