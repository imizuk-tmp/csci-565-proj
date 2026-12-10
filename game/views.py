import math
import random

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

TILE_COUNT = 24
BOARD_SIZE = 400  # svg units
RADIUS = 165  # center of board to center of a tile
TILE_SIZE = 36

# Tag shown on each tile. Tile 0 is Start; the rest repeat this pattern around the board.
START_TAG = "Start"
TAG_PATTERN = ["+1", "+2", "-1", "+3", "-2"]


def tile_tag(i):
    return START_TAG if i == 0 else TAG_PATTERN[(i - 1) % len(TAG_PATTERN)]


def board_tiles():
    """Positions of tiles evenly spaced on a circle, tile 0 at the top, going clockwise."""
    c = BOARD_SIZE / 2
    tiles = []
    for i in range(TILE_COUNT):
        deg = i * 360 / TILE_COUNT
        rad = math.radians(deg - 90)
        tiles.append({
            "i": i,
            "x": round(c + RADIUS * math.cos(rad), 2),
            "y": round(c + RADIUS * math.sin(rad), 2),
            "deg": round(deg, 2),
            "tag": tile_tag(i),
        })
    return tiles


@require_POST
def roll(request):
    """Server rolls one die, so players can't pick their own number."""
    return JsonResponse({"roll": random.randint(1, 6)})


def play(request):
    return render(request, "game/play.html", {
        "tiles": board_tiles(),
        "size": BOARD_SIZE,
        "half": TILE_SIZE / 2,
        "tile": TILE_SIZE,
    })
