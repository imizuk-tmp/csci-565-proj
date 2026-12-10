from django.shortcuts import render


def board(request):
    # Akash: read game.models.GameResult here
    return render(request, "leaderboard/board.html")
