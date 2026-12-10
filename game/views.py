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

# Tile types: key -> label shown on the tile. No effects yet.
TILE_TYPES = {
    "start": "Start",
    "t2m": "T→$",  # tokens -> money
    "m2t": "$→T",  # money -> tokens
    "gamble": "Gamble",  # gamble -> tokens
    "event": "Event",  # event card (no events yet)
}
# Tile 0 is Start; the rest repeat this pattern around the board.
TYPE_PATTERN = ["t2m", "m2t", "gamble", "event"]


def tile_type(i):
    return "start" if i == 0 else TYPE_PATTERN[(i - 1) % len(TYPE_PATTERN)]


def board_tiles():
    """Positions of tiles evenly spaced on a circle, tile 0 at the top, going clockwise."""
    c = BOARD_SIZE / 2
    tiles = []
    for i in range(TILE_COUNT):
        deg = i * 360 / TILE_COUNT
        rad = math.radians(deg - 90)
        kind = tile_type(i)
        tiles.append({
            "i": i,
            "x": round(c + RADIUS * math.cos(rad), 2),
            "y": round(c + RADIUS * math.sin(rad), 2),
            "deg": round(deg, 2),
            "type": kind,
            "tag": TILE_TYPES[kind],
            "font": 12 if len(TILE_TYPES[kind]) <= 3 else 8,
            "tx": round(c + TOKEN_RADIUS * math.cos(rad), 2),
            "ty": round(c + TOKEN_RADIUS * math.sin(rad), 2),
            "bx": round(c + BOT_RADIUS * math.cos(rad), 2),
            "by": round(c + BOT_RADIUS * math.sin(rad), 2),
        })
    return tiles


START_TOKENS = 10
START_MONEY = 0
TOKEN_PRICE = 10  # $ per token, both ways (T→$ sells, $→T buys)


def get_players(session):
    """Player state kept in the session: position, tokens, money for "you" and "bot"."""
    players = session.get("players")
    if not players:
        start = {"pos": 0, "tokens": START_TOKENS, "money": START_MONEY}
        players = {"you": dict(start), "bot": dict(start)}
    return players


def land(p):
    """Apply the effect of the tile the player landed on. Event does nothing yet."""
    kind = tile_type(p["pos"])
    p["note"] = ""
    if kind == "gamble" and p["tokens"] > 0:  # 50/50: double or halve your tokens
        if random.random() < 0.5:
            p["tokens"] *= 2
            p["note"] = "Gamble: won"
        else:
            p["tokens"] //= 2
            p["note"] = "Gamble: lost"
    elif kind == "t2m":  # sell all tokens
        p["money"] += p["tokens"] * TOKEN_PRICE
        p["tokens"] = 0
    elif kind == "m2t":  # buy as many tokens as the money covers; change stays as money
        bought = p["money"] // TOKEN_PRICE
        p["tokens"] += bought
        p["money"] -= bought * TOKEN_PRICE


@require_POST
def roll(request):
    """Player rolls, then the bot takes its turn. Each moves clockwise, then its tile acts."""
    players = get_players(request.session)
    for p in players.values():
        p["roll"] = random.randint(1, 6)
        p["pos"] = (p["pos"] + p["roll"]) % TILE_COUNT
        land(p)
    request.session["players"] = players
    return JsonResponse(players)


def play(request):
    tiles = board_tiles()
    players = get_players(request.session)
    return render(request, "game/play.html", {
        "tiles": tiles,
        "players": players,
        "start": tiles[players["you"]["pos"]],
        "bot": tiles[players["bot"]["pos"]],
        "size": BOARD_SIZE,
        "half": TILE_SIZE / 2,
        "tile": TILE_SIZE,
    })
