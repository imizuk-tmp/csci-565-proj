"""Online 2-player rooms. Same rules as the bot game (views.py), but players take turns.

The room's state lives in Room.state (JSON). Players act over the WebSocket (consumers.py);
after every action the new state is sent to both players.
"""
import random
import string

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import GameResult, Room, Seat
from .views import (
    BOARD_SIZE, ROUNDS, START_MONEY, START_TOKENS, TILE_PRICE, TILE_SIZE, UPGRADE_PRICE,
    add_note, apply, board_tiles, buy_tile, can_buy, can_upgrade, draw_card, offer, pay_rent, step,
    upgrade_tile, worth,
)

SEATS = ("p1", "p2")  # p1 = red (room creator), p2 = blue


def new_state():
    start = {"pos": 0, "tokens": START_TOKENS, "money": START_MONEY}
    return {
        "ids": {"p1": None, "p2": None},  # user ids in each seat
        "names": {"p1": None, "p2": None},
        "players": {seat: dict(start) for seat in SEATS},
        "owners": {},  # {"<tile index>": "p1" | "p2"}
        "levels": {},  # {"<tile index>": 1..MAX_LEVEL}
        "turn": "p1",
        "rolled": False,  # has the turn player rolled yet
        "round": 1,  # a round = both players had a turn
        "saved": False,  # results written to the leaderboard
    }


def seat_of(state, user):
    for seat in SEATS:
        if state["ids"][seat] == user.id:
            return seat
    return None


def take_seat(state, user):
    """The user's seat, taking a free one if needed. None if the room is full."""
    seat = seat_of(state, user)
    if seat:
        return seat
    for seat in SEATS:
        if state["ids"][seat] is None:
            state["ids"][seat] = user.id
            state["names"][seat] = user.username
            return seat
    return None


def is_over(state):
    return state["round"] > ROUNDS


def public(state):
    """What both players' pages get: the board, worth, winner and what the turn player can do."""
    players, owners, levels = state["players"], state["owners"], state["levels"]
    turn = state["turn"]
    p = players[turn]
    over = is_over(state)
    ready = all(state["ids"].values())
    rolled = state["rolled"]
    w = {seat: worth(seat, players, owners, levels) for seat in SEATS}
    winner = None
    if over:
        winner = "p1" if w["p1"] > w["p2"] else "p2" if w["p2"] > w["p1"] else "tie"
    return {
        "names": state["names"], "players": players, "owners": owners, "levels": levels,
        "turn": turn, "round": min(state["round"], ROUNDS), "rounds": ROUNDS, "ready": ready,
        "worth": w, "winner": winner,
        "can": {  # for the turn player only
            "roll": ready and not over and not rolled,
            "end": not over and rolled and not p.get("pending"),
            "buy": not over and rolled and can_buy(p, owners),
            "upgrade": not over and rolled and can_upgrade(turn, p, owners, levels),
        },
    }


def handle(state, seat, msg):
    """Do one action for `seat`: roll, do/skip (answer the tile's choice), buy, upgrade, end (turn).
    Returns an error text, or None when it worked."""
    if not all(state["ids"].values()):
        return "Waiting for player 2."
    if is_over(state):
        return "Game over."
    if seat != state["turn"]:
        return "Not your turn."
    players, owners, levels = state["players"], state["owners"], state["levels"]
    me = players[seat]
    can = public(state)["can"]
    action = msg.get("action")
    if action == "roll":
        if not can["roll"]:
            return "Already rolled."
        step(me)
        pay_rent(seat, players, owners, levels)
        draw_card(seat, players, owners, levels)
        me["pending"] = offer(me)
        state["rolled"] = True
    elif action in ("do", "skip"):
        pending = me.get("pending")
        if not pending:
            return "Nothing to choose."
        if action == "do":
            amount = None
            if pending["max"] is not None:
                try:
                    amount = int(msg.get("amount"))
                except (TypeError, ValueError):
                    return "Bad amount."
                if not 1 <= amount <= pending["max"]:
                    return "Bad amount."
            apply(me, pending["kind"], amount)
        else:
            add_note(me, "Skipped")
        me["pending"] = None
    elif action == "buy":
        if not can["buy"]:
            return "Can't buy."
        buy_tile(seat, players, owners, levels)
    elif action == "upgrade":
        if not can["upgrade"]:
            return "Can't upgrade."
        upgrade_tile(seat, players, levels)
    elif action == "end":
        if not can["end"]:
            return "Roll and choose first."
        state["rolled"] = False
        if seat == "p2":
            state["round"] += 1
        state["turn"] = "p2" if seat == "p1" else "p1"
    else:
        return "Unknown action."
    return None


def save_results(room):
    """When the game is over, save one GameResult per player (once), linked to the room."""
    state = room.state
    if not is_over(state) or state["saved"]:
        return
    pub = public(state)
    for seat in SEATS:
        GameResult.objects.create(player_id=state["ids"][seat], score=pub["worth"][seat],
                                  won=pub["winner"] == seat, room=room)
    state["saved"] = True


def group(code):
    return f"room_{code}"


def broadcast(code, state):
    """Send the new state to every page open on this room."""
    async_to_sync(get_channel_layer().group_send)(group(code), {"type": "room.state", "state": public(state)})


@login_required
def lobby(request):
    code = request.GET.get("code", "").strip().upper()
    if code:
        return redirect("game:room", code=code)
    return render(request, "game/lobby.html")


@login_required
@require_POST
def create_room(request):
    code = "".join(random.choices(string.ascii_uppercase, k=4))
    while Room.objects.filter(code=code).exists():
        code = "".join(random.choices(string.ascii_uppercase, k=4))
    state = new_state()
    take_seat(state, request.user)
    room = Room.objects.create(code=code, state=state)
    Seat.objects.create(room=room, player=request.user, seat="p1")
    return redirect("game:room", code=code)


@login_required
def room(request, code):
    """Open a room. The first visitor who isn't in it yet takes the free seat."""
    with transaction.atomic():
        room = get_object_or_404(Room.objects.select_for_update(), code=code.upper())
        joined = seat_of(room.state, request.user) is None
        seat = take_seat(room.state, request.user)
        if seat is None:
            return render(request, "game/lobby.html", {"error": f"Room {room.code} is full."})
        if joined:
            room.save()
            Seat.objects.create(room=room, player=request.user, seat=seat)
    if joined:
        broadcast(room.code, room.state)
    return render(request, "game/room.html", {
        "code": room.code,
        "me": seat,
        "state": public(room.state),
        "tiles": board_tiles(),
        "tile_price": TILE_PRICE,
        "upgrade_price": UPGRADE_PRICE,
        "size": BOARD_SIZE,
        "half": TILE_SIZE / 2,
        "tile": TILE_SIZE,
    })
