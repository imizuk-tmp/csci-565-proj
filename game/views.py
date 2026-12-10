import math
import random

from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import GameResult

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
            "ly": round(c + RADIUS * math.sin(rad) + 11, 2),  # upgrade stars, under the label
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
TILE_PRICE = 50  # $ to buy the tile you stand on (any tile but Start)
RENT = 10  # $ rent per tile level, paid when the other player lands on an owned tile
UPGRADE_PRICE = 50  # $ per upgrade of a tile you own
MAX_LEVEL = 3  # bought tile = level 1, so 2 upgrades max
ROUNDS = 20  # game ends after this many rolls; higher worth wins


def get_state(session):
    """Game state kept in the session.

    players: position, tokens, money for "you" and "bot"
    owners:  {"<tile index>": "you" | "bot"}
    levels:  {"<tile index>": 1..MAX_LEVEL} for owned tiles
    round:   rolls done so far (stored separately, see get_round)
    """
    players = session.get("players")
    if not players:
        start = {"pos": 0, "tokens": START_TOKENS, "money": START_MONEY}
        players = {"you": dict(start), "bot": dict(start)}
    return players, session.get("owners", {}), session.get("levels", {})


def add_note(p, text):
    p["note"] = f"{p['note']}; {text}" if p.get("note") else text


def can_buy(p, owners):
    return tile_type(p["pos"]) != "start" and str(p["pos"]) not in owners and p["money"] >= TILE_PRICE


def buy_tile(name, players, owners, levels):
    p = players[name]
    p["money"] -= TILE_PRICE
    owners[str(p["pos"])] = name
    levels[str(p["pos"])] = 1
    add_note(p, "Bought tile")


def can_upgrade(name, p, owners, levels):
    """You can upgrade the tile you stand on if it's yours, not maxed, and you have the money."""
    tile = str(p["pos"])
    return owners.get(tile) == name and levels.get(tile, 1) < MAX_LEVEL and p["money"] >= UPGRADE_PRICE


def upgrade_tile(name, players, levels):
    p = players[name]
    tile = str(p["pos"])
    p["money"] -= UPGRADE_PRICE
    levels[tile] = levels.get(tile, 1) + 1
    add_note(p, f"Upgraded tile to level {levels[tile]}")


def pay_rent(name, players, owners, levels):
    """Landing on the other player's tile costs RENT x tile level (or all your money if less)."""
    p = players[name]
    tile = str(p["pos"])
    owner = owners.get(tile)
    if owner and owner != name and p["money"] > 0:
        amount = min(RENT * levels.get(tile, 1), p["money"])
        p["money"] -= amount
        players[owner]["money"] += amount
        add_note(p, f"Paid ${amount} rent")


def get_round(session):
    return session.get("round", 0)


def worth(name, players, owners, levels):
    """Score: money + tokens at $10 + what you paid for your tiles and upgrades."""
    p = players[name]
    tiles = sum(TILE_PRICE + (levels.get(t, 1) - 1) * UPGRADE_PRICE for t, o in owners.items() if o == name)
    return p["money"] + p["tokens"] * TOKEN_PRICE + tiles


def is_over(session):
    """The game ends once all rounds are rolled and your last choice is answered."""
    players, _, _ = get_state(session)
    return get_round(session) >= ROUNDS and not players["you"].get("pending")


def page_state(session, players, owners, levels):
    """Everything the page needs: players, tiles, round, worth and the winner when the game is over."""
    you = players["you"]
    over = get_round(session) >= ROUNDS and not you.get("pending")
    you["can_buy"] = not over and can_buy(you, owners)
    you["can_upgrade"] = not over and can_upgrade("you", you, owners, levels)
    w = {name: worth(name, players, owners, levels) for name in players}
    winner = None
    if over:
        winner = "you" if w["you"] > w["bot"] else "bot" if w["bot"] > w["you"] else "tie"
    return {**players, "owners": owners, "levels": levels,
            "round": get_round(session), "rounds": ROUNDS, "worth": w, "winner": winner}


def save(request, players, owners, levels):
    """Store state and send it to the page. When the game just ended, save the result
    (once per game) for a logged-in player so it shows on the leaderboard."""
    session = request.session
    session["players"] = players
    session["owners"] = owners
    session["levels"] = levels
    state = page_state(session, players, owners, levels)
    if state["winner"] and request.user.is_authenticated and not session.get("saved"):
        GameResult.objects.create(player=request.user, score=state["worth"]["you"], won=state["winner"] == "you")
        session["saved"] = True
    return JsonResponse(state)


def offer(p):
    """The choice a tile gives the player who landed on it, or None (Event draws a card instead).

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
        add_note(p, f"Sold {amount} T")
    elif kind == "m2t":  # buy `amount` tokens
        p["tokens"] += amount
        p["money"] -= amount * TOKEN_PRICE
        add_note(p, f"Bought {amount} T")
    elif kind == "gamble":  # 50/50: double or halve your tokens
        if random.random() < 0.5:
            p["tokens"] *= 2
            add_note(p, "Gamble: won")
        else:
            p["tokens"] //= 2
            add_note(p, "Gamble: lost")


def step(p):
    p["roll"] = random.randint(1, 6)
    p["pos"] = (p["pos"] + p["roll"]) % TILE_COUNT
    p["note"] = ""
    p["card"] = ""


# Event cards. Each takes (me, other, my name, owners, levels) and changes the game.
def card_find(me, other, name, owners, levels):
    me["money"] += 40


def card_tax(me, other, name, owners, levels):
    me["money"] -= min(20, me["money"])


def card_token_rain(me, other, name, owners, levels):
    me["tokens"] += 3


def card_pickpocket(me, other, name, owners, levels):
    me["tokens"] -= min(2, me["tokens"])


def card_rob(me, other, name, owners, levels):
    amount = min(20, other["money"])
    other["money"] -= amount
    me["money"] += amount


def card_swap(me, other, name, owners, levels):
    me["pos"], other["pos"] = other["pos"], me["pos"]


def card_payday(me, other, name, owners, levels):
    me["money"] += 10 * sum(1 for owner in owners.values() if owner == name)


def card_free_upgrade(me, other, name, owners, levels):
    mine = [t for t, owner in owners.items() if owner == name and levels.get(t, 1) < MAX_LEVEL]
    if mine:
        tile = random.choice(mine)
        levels[tile] = levels.get(tile, 1) + 1


def card_back_to_start(me, other, name, owners, levels):
    me["pos"] = 0


def card_storm(me, other, name, owners, levels):
    """Every upgraded tile on the board loses one level."""
    for tile, level in levels.items():
        levels[tile] = max(1, level - 1)


CARDS = [
    ("Lucky find: +$40", card_find),
    ("Tax: -$20", card_tax),
    ("Token rain: +3 T", card_token_rain),
    ("Pickpocket: -2 T", card_pickpocket),
    ("Rob the other player: take $20", card_rob),
    ("Swap places with the other player", card_swap),
    ("Payday: +$10 per tile you own", card_payday),
    ("Free upgrade on one of your tiles", card_free_upgrade),
    ("Back to Start", card_back_to_start),
    ("Storm: all upgrades lose a level", card_storm),
]


def draw_card(name, players, owners, levels):
    """On an Event tile: draw a random card and do what it says."""
    me = players[name]
    if tile_type(me["pos"]) != "event":
        return
    other = next(p for key, p in players.items() if key != name)
    text, effect = random.choice(CARDS)
    effect(me, other, name, owners, levels)
    me["card"] = text
    add_note(me, f"Card: {text}")


@require_POST
def roll(request):
    """You move, pay rent if needed, and may get a choice (answered via /act/).
    The bot does the same but decides on its own: full deal, buys or upgrades its tile if it can."""
    players, owners, levels = get_state(request.session)
    you, bot = players["you"], players["bot"]
    if you.get("pending"):
        return JsonResponse({"error": "choose first"}, status=400)
    if is_over(request.session):
        return JsonResponse({"error": "game over"}, status=400)
    request.session["round"] = get_round(request.session) + 1
    step(you)
    pay_rent("you", players, owners, levels)
    draw_card("you", players, owners, levels)
    you["pending"] = offer(you)
    step(bot)
    pay_rent("bot", players, owners, levels)
    draw_card("bot", players, owners, levels)
    o = offer(bot)
    if o:
        apply(bot, o["kind"], o["max"])
    if can_buy(bot, owners):
        buy_tile("bot", players, owners, levels)
    elif can_upgrade("bot", bot, owners, levels):
        upgrade_tile("bot", players, levels)
    return save(request, players, owners, levels)


@require_POST
def buy(request):
    """Buy the tile you are standing on (allowed until your next roll)."""
    players, owners, levels = get_state(request.session)
    if is_over(request.session) or not can_buy(players["you"], owners):
        return JsonResponse({"error": "can't buy"}, status=400)
    buy_tile("you", players, owners, levels)
    return save(request, players, owners, levels)


@require_POST
def upgrade(request):
    """Upgrade your own tile you are standing on (allowed until your next roll)."""
    players, owners, levels = get_state(request.session)
    if is_over(request.session) or not can_upgrade("you", players["you"], owners, levels):
        return JsonResponse({"error": "can't upgrade"}, status=400)
    upgrade_tile("you", players, levels)
    return save(request, players, owners, levels)


@require_POST
def act(request):
    """Your answer to the pending choice: action=do (with amount) or action=skip."""
    players, owners, levels = get_state(request.session)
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
        add_note(you, "Skipped")
    you["pending"] = None
    return save(request, players, owners, levels)


@require_POST
def new_game(request):
    """Start over: clear the board, balances and round counter."""
    for key in ("players", "owners", "levels", "round", "saved"):
        request.session.pop(key, None)
    return redirect("game:play")


def play(request):
    tiles = board_tiles()
    players, owners, levels = get_state(request.session)
    return render(request, "game/play.html", {
        "tiles": tiles,
        "players": players,
        "state": page_state(request.session, players, owners, levels),
        "logged_in": request.user.is_authenticated,
        "tile_price": TILE_PRICE,
        "upgrade_price": UPGRADE_PRICE,
        "start": tiles[players["you"]["pos"]],
        "bot": tiles[players["bot"]["pos"]],
        "size": BOARD_SIZE,
        "half": TILE_SIZE / 2,
        "tile": TILE_SIZE,
    })
