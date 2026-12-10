import math
import random

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

TILE_COUNT = 24
BOARD_SIZE = 400  # svg units
RADIUS = 165  # center of board to center of a tile
TILE_SIZE = 36
TOKEN_RADIUS = 132  # token sits just inside its tile so the tag stays readable
BOT_RADIUS = 110  # bot token one step further in, so both are visible on the same tile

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
            "tx": round(c + TOKEN_RADIUS * math.cos(rad), 2),
            "ty": round(c + TOKEN_RADIUS * math.sin(rad), 2),
            "bx": round(c + BOT_RADIUS * math.cos(rad), 2),
            "by": round(c + BOT_RADIUS * math.sin(rad), 2),
        })
    return tiles


def move(session, key):
    """Roll one die for `key` ("pos" = player, "bot" = bot) and move it clockwise."""
    n = random.randint(1, 6)
    pos = (session.get(key, 0) + n) % TILE_COUNT
    session[key] = pos
    return n, pos


@require_POST
def roll(request):
    """Player rolls, then the bot takes its turn. Positions are kept in the session."""
    n, pos = move(request.session, "pos")
    bot_n, bot_pos = move(request.session, "bot")
    return JsonResponse({"roll": n, "pos": pos, "bot_roll": bot_n, "bot_pos": bot_pos})


def play(request):
    tiles = board_tiles()
    return render(request, "game/play.html", {
        "tiles": tiles,
        "start": tiles[request.session.get("pos", 0)],
        "bot": tiles[request.session.get("bot", 0)],
        "size": BOARD_SIZE,
        "half": TILE_SIZE / 2,
        "tile": TILE_SIZE,
    })
