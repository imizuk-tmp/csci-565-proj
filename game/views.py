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


def offer(p):
    """The choice a tile gives the player who landed on it, or None. Event does nothing yet.

    max = most tokens that can be sold/bought; None for gamble (all-or-nothing bet).
    """
    kind = tile_type(p["pos"])
    if kind == "t2m" and p["tokens"] > 0:
        return {"kind": kind, "max": p["tokens"]}
    if kind == "m2t" and p["money"] >= TOKEN_PRICE:
        return {"kind": kind, "max": p["money"] // TOKEN_PRICE}
    if kind == "gamble" and p["tokens"] > 0:
        return {"kind": kind, "max": None}
    return None


def apply(p, kind, amount=None):
    """Do what the player chose on their tile."""
    if kind == "t2m":  # sell `amount` tokens
        p["tokens"] -= amount
        p["money"] += amount * TOKEN_PRICE
        p["note"] = f"Sold {amount} T"
    elif kind == "m2t":  # buy `amount` tokens
        p["tokens"] += amount
        p["money"] -= amount * TOKEN_PRICE
        p["note"] = f"Bought {amount} T"
    elif kind == "gamble":  # 50/50: double or halve your tokens
        if random.random() < 0.5:
            p["tokens"] *= 2
            p["note"] = "Gamble: won"
        else:
            p["tokens"] //= 2
            p["note"] = "Gamble: lost"


def step(p):
    p["roll"] = random.randint(1, 6)
    p["pos"] = (p["pos"] + p["roll"]) % TILE_COUNT
    p["note"] = ""


@require_POST
def roll(request):
    """You move and may get a choice (answered via /act/). The bot moves and decides on its own:
    it always takes the full deal."""
    players = get_players(request.session)
    you, bot = players["you"], players["bot"]
    if you.get("pending"):
        return JsonResponse({"error": "choose first"}, status=400)
    step(you)
    you["pending"] = offer(you)
    step(bot)
    o = offer(bot)
    if o:
        apply(bot, o["kind"], o["max"])
    request.session["players"] = players
    return JsonResponse(players)


@require_POST
def act(request):
    """Your answer to the pending choice: action=do (with amount) or action=skip."""
    players = get_players(request.session)
    you = players["you"]
    pending = you.get("pending")
    if not pending:
        return JsonResponse({"error": "nothing to choose"}, status=400)
    if request.POST.get("action") == "do":
        amount = None
        if pending["max"] is not None:
            try:
                amount = int(request.POST.get("amount", pending["max"]))
            except ValueError:
                return JsonResponse({"error": "bad amount"}, status=400)
            if not 1 <= amount <= pending["max"]:
                return JsonResponse({"error": "bad amount"}, status=400)
        apply(you, pending["kind"], amount)
    else:
        you["note"] = "Skipped"
    you["pending"] = None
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
