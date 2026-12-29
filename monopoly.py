"""A property trading game for ?monopoly. The board is in monopoly_board.py.

Game holds the rules and knows nothing about Discord. Monopoly runs one game
per channel, and saves them after every move so they survive a restart.
"""

import asyncio
import base64
import difflib
import io
import json
import logging
import random
import re
import struct
import time
import zlib
from functools import cache
from pathlib import Path

import discord
from discord.ext import commands

from monopoly_board import (
    BACKGROUND, GLYPHS, HEIGHT, HOUSE_COSTS, PALETTE, PIXELS, SQUARE_HEIGHT, SQUARE_WIDTH, SQUARES,
    WIDTH,
)

log = logging.getLogger("redwood.monopoly")

START_CASH = 1500
SALARY = 200  # for passing Start
FINE = 50  # to get out of jail
ROUNDS = 20  # in a normal game
JAIL = next(i for i, square in enumerate(SQUARES) if square[0] == "jail")
HOTEL = 5  # houses
AUCTION_SECONDS = 30  # since the last bid
SKIP_MINUTES = 5  # how long before others can skip someone
KEEP_DAYS = 14  # forget games nobody has touched for this long
BANK = -1

# Emoji, and the matching color on the board
COLORS = [
    ("🔴", (214, 48, 49)), ("🔵", (41, 98, 214)), ("🟢", (38, 158, 72)),
    ("🟡", (245, 196, 20)), ("🟣", (142, 68, 190)), ("🟠", (243, 124, 30)),
]
SPOTS = {
    "Moss": "🟤", "Sky": "🩵", "Rose": "🩷", "Orange": "🟧", "Red": "🟥", "Gold": "🟨",
    "Green": "🟩", "Violet": "🟪",
}
BOT_NAMES = ["Redwood", "Baron Redwood", "Granny Redwood", "Shady Redwood", "Redwood Junior"]
MAX_PLAYERS = len(COLORS)

BUYABLE = [i for i, square in enumerate(SQUARES) if square[0] in ("street", "station", "utility")]
GROUPS: dict[str, list[int]] = {}
for _i in BUYABLE:
    GROUPS.setdefault(SQUARES[_i][3] or SQUARES[_i][0], []).append(_i)

# What cards say, what they do, and how much or where. Money for "each" comes
# from every other player, or goes to them if it's negative.
CARDS = {
    "campfire": [
        ("Your marshmallow recipe goes viral.", "money", 100),
        ("A bear ate your picnic. And your cooler. And your tent.", "money", -50),
        ("You found a wallet and, disappointingly, returned it. Reward!", "money", 50),
        ("The dentist says it was the marshmallows.", "money", -100),
        ("You sold firewood to people standing in a forest.", "money", 25),
        ("Your ghost story was so good that everyone tips you.", "each", 20),
        ("It's your birthday, and you've told everyone. Twice.", "each", 10),
        ("Lost a bet about how far you could throw a raccoon.", "money", -40),
        ("Great Aunt Sequoia left you something in her will.", "money", 150),
        ("The storm wrecked your roofs.", "repairs", (40, 115)),
        ("You burned down the wrong campsite.", "jail", 0),
        ("A ranger owes you a favor. Keep this to get out of jail.", "free", 0),
        ("Follow the smell of coffee back to Start.", "go", 0),
        ("Your tax return came back, somehow in your favor.", "money", 20),
    ],
    "trail": [
        ("You took the scenic route and ended up at Redwood Manor.", "go", 39),
        ("The signpost was upside down. Go to Moose Crossing.", "go", 24),
        ("Your guide swears this is a shortcut to Foxglove Lane.", "go", 11),
        ("Your map was drawn by a squirrel. Go back 3 squares.", "back", 3),
        ("You hear a train! Run to the next station. If it's owned, pay double.", "station", 0),
        ("Last train out! Run to the next station. If it's owned, pay double.", "station", 0),
        ("You were caught feeding the geese. That's a crime here.", "jail", 0),
        ("You did a park ranger's paperwork. Keep this to get out of jail.", "free", 0),
        ("You were caught speeding on a rented tandem.", "money", -15),
        ("Your photo of a blurry shape sells as Bigfoot.", "money", 150),
        ("Trail maintenance is due on everything you've built.", "repairs", (25, 100)),
        ("You got everyone lost, so dinner's on you.", "each", -50),
        ("You won the pinecone toss. It's a real sport.", "money", 50),
        ("All trails lead back to Start.", "go", 0),
    ],
}


class MonopolyError(Exception):
    """Something that isn't allowed. The text is safe to show in chat."""


class Player:
    def __init__(
        self, id: int, name: str, is_bot: bool = False, cash: int = START_CASH, place: int = 0,
        jailed: int = 0, passes: int = 0, out: bool = False,
    ):
        self.id = id
        self.name = name
        self.is_bot = is_bot
        self.cash = cash
        self.place = place  # square number
        self.jailed = jailed  # tries left to roll doubles; 0 when free
        self.passes = passes  # cards that get you out of jail
        self.out = out


# Understanding what people type


def money(amount: int) -> str:
    return f"${amount:,}"


def plain(text: str) -> str:
    return " ".join(re.sub(r"[^a-z ]", " ", text.lower()).split())


def clip(text: str) -> str:
    return discord.utils.escape_markdown(text.strip()[:40])


def listed(names: list[str], word: str = "and") -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} {word} {names[-1]}"


def find_property(text: str) -> int:
    """Work out which property someone means, allowing for shortcuts and typos."""
    wanted = plain(text)
    if not wanted:
        raise MonopolyError("Which property?")
    names = {plain(SQUARES[i][1]): i for i in BUYABLE}
    if wanted in names:
        return names[wanted]
    words = wanted.split()
    found = [
        i for name, i in names.items()
        if len(name.split()) >= len(words)
        and all(have.startswith(word) for word, have in zip(words, name.split()))
    ] or [i for name, i in names.items() if any(w.startswith(wanted) for w in name.split())]
    if len(found) == 1:
        return found[0]
    if found:
        raise MonopolyError(f"Which one: {listed([SQUARES[i][1] for i in found], 'or')}?")
    close = difflib.get_close_matches(wanted, names, n=1, cutoff=0.7)
    if close:
        return names[close[0]]
    raise MonopolyError(f"There's no property called **{clip(text)}**. `?monopoly map` shows them.")


def split_count(text: str) -> tuple[str, int]:
    """Split "maple grove 2" into a name and a number, which is 1 if missing."""
    number = re.search(r"\b\d{1,3}\b", text)
    if not number:
        return text, 1
    return f"{text[:number.start()]} {text[number.end():]}", int(number[0])


def parse_amount(text: str) -> int:
    digits = re.sub(r"[$,\s]", "", text)
    if not re.fullmatch(r"[0-9]{1,6}", digits):
        raise MonopolyError("How much? Try `?monopoly bid 120`.")
    return int(digits)


def parse_side(text: str) -> tuple[list[int], int]:
    """Split "elm street, $100" into properties and money."""
    squares, cash = [], 0
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)  # $1,000
    for part in re.split(r"[,+&]|\band\b", text):
        part = part.strip()
        if not part or part.lower() in ("nothing", "free", "none"):
            continue
        if re.fullmatch(r"\$?\s*\d{1,6}\s*\$?", part):
            cash += int(re.sub(r"\D", "", part))
        elif (square := find_property(part)) not in squares:
            squares.append(square)
    return squares, cash


# The rules


def group_of(square: int) -> list[int]:
    return GROUPS[SQUARES[square][3] or SQUARES[square][0]]


def rents(square: int) -> list[int]:
    """What a street charges with 0 to 4 houses, then a hotel."""
    _, _, price, color = SQUARES[square]
    base = max(2, price // 10 - 4)
    dear = list(HOUSE_COSTS).index(color)  # 0 for the cheapest color
    return [
        base, base * 5, base * 15, base * (44 - 2 * dear), base * (68 - 4 * dear), base * (92 - 6 * dear),
    ]


def title(square: int) -> str:
    kind, name, _, color = SQUARES[square]
    return f"{SPOTS[color]} {name}" if color else f"{'🚂' if kind == 'station' else '⚙️'} {name}"


class Game:
    def __init__(self, host: Player):
        self.players = [host]
        self.host_id = host.id
        self.started = False
        self.endless = False  # play until one player is left
        self.owners: dict[str, int] = {}  # square -> player number
        self.houses: dict[str, int] = {}  # square -> 1 to 4, or 5 for a hotel
        self.mortgaged: list[int] = []
        self.turn = 0  # player number
        self.round = 1
        # "roll", "buy", "auction" or "debt": what the game is waiting for
        self.phase = "roll"
        self.doubles = 0  # rolled in a row
        self.again = False  # rolled doubles, so has another go
        self.landed: int | None = None  # a square that's up for sale
        self.auction: dict | None = None
        self.debts: list[list[int]] = []  # [who owes, who to or BANK, how much]
        self.offer: dict | None = None  # one trade waiting for an answer
        self.asked: dict[str, int] = {}  # what bots asked people for -> the round
        self.decks: dict[str, list[int]] = {"campfire": [], "trail": []}
        self.winner: int | None = None
        self.step = 0  # goes up whenever the game moves on
        self.moved_at = time.time()
        self.message_id = 0  # the newest board, whose buttons work
        self.news: list[str] = []  # what's happened since it was last shown

    # Saving

    def to_dict(self) -> dict:
        return {**vars(self), "players": [vars(player) for player in self.players]}

    @classmethod
    def from_dict(cls, data: dict) -> "Game":
        game = cls(Player(0, ""))
        if set(data) != set(vars(game)):
            raise ValueError("not a saved game")
        vars(game).update(data)
        game.players = [Player(**player) for player in data["players"]]
        return game

    # Looking things up. Saved games need text for keys, so owners and houses
    # are only used through these.

    @property
    def current(self) -> Player:
        return self.players[self.turn]

    def number(self, user_id: int) -> int | None:
        return next((i for i, p in enumerate(self.players) if p.id == user_id), None)

    def owner(self, square: int) -> int | None:
        return self.owners.get(str(square))

    def built(self, square: int) -> int:
        return self.houses.get(str(square), 0)

    def owned(self, who: int) -> list[int]:
        return [i for i in BUYABLE if self.owner(i) == who]

    def has_set(self, who: int, square: int) -> bool:
        return all(self.owner(i) == who for i in group_of(square))

    def label(self, who: int) -> str:
        return f"{COLORS[who][0]} **{self.players[who].name}**"

    def alive(self) -> list[int]:
        return [i for i, p in enumerate(self.players) if not p.out]

    def waiting_on(self) -> int | None:
        """The player who has to do something, or None during an auction."""
        if self.phase == "auction":
            return None
        return self.debts[0][0] if self.phase == "debt" else self.turn

    def wealth(self, who: int) -> int:
        total = self.players[who].cash
        for i in self.owned(who):
            total += SQUARES[i][2] // (2 if i in self.mortgaged else 1)
            if self.built(i):
                total += self.built(i) * HOUSE_COSTS[SQUARES[i][3]]
        return total

    def could_raise(self, who: int) -> int:
        """All the cash someone could get by selling and mortgaging."""
        total = self.players[who].cash
        for i in self.owned(who):
            if i not in self.mortgaged:
                total += SQUARES[i][2] // 2
            if self.built(i):
                total += self.built(i) * HOUSE_COSTS[SQUARES[i][3]] // 2
        return total

    def rent(self, square: int, dice: int) -> int:
        kind, owner = SQUARES[square][0], self.owner(square)
        held = sum(self.owner(i) == owner for i in group_of(square))
        if kind == "station":
            return 25 * 2 ** (held - 1)
        if kind == "utility":
            return dice * (10 if held == 2 else 4)
        if self.built(square):
            return rents(square)[self.built(square)]
        return rents(square)[0] * (2 if self.has_set(owner, square) else 1)

    # Taking a turn

    def begin(self) -> None:
        if len(self.players) < 2:
            raise MonopolyError("You need someone to bankrupt. Get a friend to join, or add a bot.")
        random.shuffle(self.players)
        self.started = True
        self._moved_on()

    def _moved_on(self) -> None:
        self.step += 1
        self.moved_at = time.time()

    def _need(self, phase: str) -> None:
        if self.phase != phase:
            raise MonopolyError({
                "roll": "It's time to roll: `?monopoly roll`",
                "buy": "First decide whether to buy: `?monopoly buy` or `?monopoly auction`",
                "auction": "There's an auction on. Bid or pass first.",
                "debt": "There's a debt to pay first.",
            }[self.phase])

    def roll(self) -> None:
        self._need("roll")
        player = self.current
        dice = random.randint(1, 6), random.randint(1, 6)
        double = dice[0] == dice[1]
        text = f"🎲 {self.label(self.turn)} rolled **{dice[0]} + {dice[1]}**"
        self.again = False
        if player.jailed:
            player.jailed -= 1
            if double:
                player.jailed = 0
                self.news.append(f"{text}. Doubles! They're out of jail.")
            elif player.jailed:
                self.news.append(f"{text}. Still in jail.")
                self._carry_on()
                return
            else:
                self.news.append(f"{text}. That was the last try, so they pay {money(FINE)} and go.")
                self.debts.append([self.turn, BANK, FINE])
        elif double:
            self.doubles += 1
            if self.doubles == 3:
                self.news.append(f"{text}. Three doubles in a row is suspicious, so it's off to jail.")
                self._jail()
                self._carry_on()
                return
            self.again = True
            self.news.append(f"{text}. Doubles, so they go again after this.")
        else:
            self.news.append(text + ".")
        self._go_to((player.place + sum(dice)) % len(SQUARES), sum(dice))
        self._carry_on()

    def _go_to(self, square: int, dice: int, forward: bool = True, station_card: bool = False) -> None:
        """Move the current player and deal with where they land."""
        player = self.current
        if forward and square < player.place:
            player.cash += SALARY
            self.news.append(f"🏁 Passed Start and collected {money(SALARY)}.")
        player.place = square
        kind, name, price, _ = SQUARES[square]
        me = self.label(self.turn)
        if kind == "tax":
            self.news.append(f"💸 {me} landed on {name} and owes {money(price)}.")
            self.debts.append([self.turn, BANK, price])
        elif kind == "arrest":
            self.news.append(f"🚔 {me} was sent to jail.")
            self._jail()
        elif kind in CARDS:
            self._draw_card(kind, dice)
        elif square in BUYABLE:
            owner = self.owner(square)
            if owner is None:
                self.landed = square
                self.news.append(f"📍 {me} landed on **{title(square)}**, which is for sale.")
            elif owner == self.turn:
                self.news.append(f"📍 {me} is home at {title(square)}.")
            elif square in self.mortgaged:
                self.news.append(f"📍 {me} landed on {title(square)}. It's mortgaged, so no rent.")
            else:
                due = self.rent(square, dice) * (2 if station_card else 1)
                self.news.append(f"💰 {me} landed on {title(square)} and owes {self.label(owner)} **{money(due)}**.")
                self.debts.append([self.turn, owner, due])
        else:
            self.news.append(f"📍 {me} landed on {name}.")

    def _jail(self) -> None:
        self.current.place = JAIL
        self.current.jailed = 3
        self.again = False

    def _draw_card(self, deck: str, dice: int) -> None:
        if not self.decks[deck]:
            self.decks[deck] = random.sample(range(len(CARDS[deck])), len(CARDS[deck]))
        text, kind, value = CARDS[deck][self.decks[deck].pop()]
        me, player = self.turn, self.current
        others = [i for i in self.alive() if i != me]
        note = ""
        if kind == "money":
            note = f"{'Collect' if value > 0 else 'Pay'} {money(abs(value))}."
        elif kind == "each":
            note = f"Collect {money(value)} from everyone." if value > 0 else f"Pay everyone {money(-value)}."
        elif kind == "repairs":
            houses = [self.built(i) for i in self.owned(me)]
            due = sum(value[1] if n == HOTEL else n * value[0] for n in houses)
            note = f"{money(value[0])} a house and {money(value[1])} a hotel comes to {money(due)}."
        elif kind == "jail":
            note = "Go to jail."
        self.news.append(f"🃏 {self.label(me)} drew: *{text}* {note}".rstrip())

        if kind == "money" and value > 0:
            player.cash += value
        elif kind == "money":
            self.debts.append([me, BANK, -value])
        elif kind == "each":
            self.debts += [[i, me, value] if value > 0 else [me, i, -value] for i in others]
        elif kind == "repairs" and due:
            self.debts.append([me, BANK, due])
        elif kind == "jail":
            self._jail()
        elif kind == "free":
            player.passes += 1
        elif kind == "go":
            self._go_to(value, dice)
        elif kind == "back":
            self._go_to((player.place - value) % len(SQUARES), dice, forward=False)
        elif kind == "station":
            ahead = [(player.place + n) % len(SQUARES) for n in range(1, len(SQUARES))]
            self._go_to(next(i for i in ahead if SQUARES[i][0] == "station"), dice, station_card=True)

    def _carry_on(self) -> None:
        """Settle debts, then a sale, then move to the next turn."""
        self._moved_on()
        while self.debts:
            who, creditor, amount = self.debts[0]
            player = self.players[who]
            if player.out or (creditor != BANK and self.players[creditor].out):
                self.debts.pop(0)
            elif player.cash >= amount:
                player.cash -= amount
                if creditor != BANK:
                    self.players[creditor].cash += amount
                self.debts.pop(0)
            elif self.could_raise(who) < amount:
                self.debts.pop(0)
                self._bankrupt(who, creditor)
                if self.winner is not None:
                    return
            else:
                self.phase = "debt"
                return
        if self.landed is not None and not self.current.out:
            self.phase = "buy"
            return
        self.landed = None
        self.phase = "roll"
        if self.again and not self.current.out:
            self.again = False
            return
        self._next_player()

    def _next_player(self) -> None:
        self.doubles, self.again = 0, False
        while True:
            self.turn += 1
            if self.turn == len(self.players):
                self.turn, self.round = 0, self.round + 1
                if self.round > ROUNDS and not self.endless:
                    self.round = ROUNDS
                    self.winner = max(self.alive(), key=self.wealth)
                    self.turn = self.winner
                    self.news.append("⏰ Time's up! The richest player wins.")
                    return
            if not self.current.out:
                return

    def _bankrupt(self, who: int, creditor: int) -> None:
        player = self.players[who]
        gets = "the bank" if creditor == BANK else self.label(creditor)
        self.news.append(f"💀 {self.label(who)} is **bankrupt**! Everything they own goes to {gets}.")
        cash = player.cash + sum(
            self.built(i) * HOUSE_COSTS[SQUARES[i][3]] // 2 for i in self.owned(who) if self.built(i)
        )
        for i in self.owned(who):
            self.houses.pop(str(i), None)
            if creditor == BANK:
                self.owners.pop(str(i))
                if i in self.mortgaged:
                    self.mortgaged.remove(i)
            else:
                self.owners[str(i)] = creditor
        if creditor != BANK:
            self.players[creditor].cash += cash
            self.players[creditor].passes += player.passes
        player.cash, player.passes, player.jailed, player.out = 0, 0, 0, True
        if self.offer and who in (self.offer["from"], self.offer["to"]):
            self.offer = None
        if len(self.alive()) == 1:
            self.winner = self.turn = self.alive()[0]
            self.debts = []

    def leave_jail(self, use_card: bool) -> None:
        self._need("roll")
        player = self.current
        if not player.jailed:
            raise MonopolyError("You're not in jail. Yet.")
        if use_card:
            if not player.passes:
                raise MonopolyError("You don't have a card for that.")
            player.passes -= 1
            how = "used a card"
        else:
            if player.cash < FINE:
                raise MonopolyError(f"You don't have {money(FINE)}.")
            player.cash -= FINE
            how = f"paid {money(FINE)}"
        player.jailed = 0
        self.news.append(f"🔓 {self.label(self.turn)} {how} to get out of jail.")
        self._moved_on()

    # Buying

    def buy(self) -> None:
        self._need("buy")
        square, player = self.landed, self.current
        price = SQUARES[square][2]
        if player.cash < price:
            raise MonopolyError(
                f"You need {money(price)} and have {money(player.cash)}. "
                "Mortgage something, or let it go to auction."
            )
        player.cash -= price
        self._sold(self.turn, square, price)

    def _sold(self, who: int, square: int, price: int) -> None:
        self.owners[str(square)] = who
        self.landed = None
        text = f"🏷️ {self.label(who)} bought **{title(square)}** for {money(price)}."
        if self.has_set(who, square):
            text += " That's the whole set!"
        self.news.append(text)
        self._carry_on()

    def start_auction(self) -> None:
        self._need("buy")
        self.phase = "auction"
        self.auction = {
            "square": self.landed, "bid": 0, "bidder": None, "out": [],
            "ends": time.time() + AUCTION_SECONDS,
        }
        self.news.append(f"🔨 **{title(self.landed)}** goes to auction.")
        self._moved_on()
        self._bot_bids()

    def bid(self, who: int, amount: int) -> None:
        self._need("auction")
        auction = self.auction
        if who in auction["out"]:
            raise MonopolyError("You already passed on this one.")
        if who == auction["bidder"]:
            raise MonopolyError("You're already winning.")
        if amount <= auction["bid"]:
            raise MonopolyError(f"You have to beat {money(auction['bid'])}.")
        if amount > self.players[who].cash:
            raise MonopolyError(f"You only have {money(self.players[who].cash)}.")
        self._take_bid(who, amount)
        self._bot_bids()

    def _take_bid(self, who: int, amount: int) -> None:
        self.auction.update(bid=amount, bidder=who, ends=time.time() + AUCTION_SECONDS)

    def pass_auction(self, who: int) -> None:
        self._need("auction")
        if who in self.auction["out"]:
            raise MonopolyError("You already passed on this one.")
        if who == self.auction["bidder"]:
            raise MonopolyError("You're winning, so there's no backing out now.")
        self.auction["out"].append(who)
        self._bot_bids()

    def _bot_bids(self) -> None:
        """Let the computer players bid, and end the auction if it's over."""
        auction = self.auction
        while True:
            keen = [
                i for i in self.alive()
                if self.players[i].is_bot and i not in auction["out"] and i != auction["bidder"]
            ]
            if not keen:
                break
            who = random.choice(keen)
            limit = min(self._worth(who, auction["square"]), self.players[who].cash - 20)
            raise_by = 10 if auction["bid"] < 200 else 20
            if auction["bid"] + raise_by <= limit:
                self._take_bid(who, auction["bid"] + raise_by)
            else:
                auction["out"].append(who)
        if all(i in auction["out"] or i == auction["bidder"] for i in self.alive()):
            self.end_auction()

    def end_auction(self) -> None:
        auction, self.auction = self.auction, None
        if auction["bidder"] is None:
            self.news.append(f"🔨 Nobody wanted {title(auction['square'])}.")
            self.landed = None
            self._carry_on()
        else:
            self.players[auction["bidder"]].cash -= auction["bid"]
            self._sold(auction["bidder"], auction["square"], auction["bid"])

    # Managing property. These work on anyone's turn.

    def _mine(self, who: int, text: str) -> int:
        square = find_property(text)
        if self.owner(square) != who:
            raise MonopolyError(f"**{SQUARES[square][1]}** isn't yours.")
        return square

    def _calm(self) -> None:
        if self.phase == "auction":
            raise MonopolyError("Wait for the auction to finish.")

    def build(self, who: int, square: int, count: int) -> None:
        """Add houses across a color, keeping them even, starting with `square`."""
        self._calm()
        if self.phase == "debt" and self.waiting_on() == who:
            raise MonopolyError("You're in debt. Now isn't the time.")
        group = group_of(square)
        color = SQUARES[square][3]
        if not color:
            raise MonopolyError("You can only build on colored streets.")
        if not self.has_set(who, square):
            missing = [SQUARES[i][1] for i in group if self.owner(i) != who]
            raise MonopolyError(f"You need the whole color first. You're missing {listed(missing)}.")
        if any(i in self.mortgaged for i in group):
            raise MonopolyError("Part of that color is mortgaged. Pay it off first.")
        space = sum(HOTEL - self.built(i) for i in group)
        if not space:
            raise MonopolyError("It's hotels all the way down already.")
        if not 1 <= count <= space:
            raise MonopolyError(f"There's room for {space} more on that color.")
        cost = HOUSE_COSTS[color] * count
        if cost > self.players[who].cash:
            raise MonopolyError(
                f"That costs {money(cost)} at {money(HOUSE_COSTS[color])} each, and you have "
                f"{money(self.players[who].cash)}."
            )
        self.players[who].cash -= cost
        for _ in range(count):
            lowest = min(group, key=lambda i: (self.built(i), i != square))
            self.houses[str(lowest)] = self.built(lowest) + 1
        self.news.append(f"🏠 {self.label(who)} spent {money(cost)} on building: {self._buildings(group)}.")

    def _buildings(self, group: list[int]) -> str:
        def words(count: int) -> str:
            return "a hotel" if count == HOTEL else f"{count} house{'s' * (count != 1)}"
        return ", ".join(f"{SQUARES[i][1]} has {words(self.built(i))}" for i in group)

    def sell(self, who: int, square: int, count: int) -> None:
        """Sell houses for half price, taking them evenly from a color."""
        self._calm()
        group = group_of(square)
        total = sum(self.built(i) for i in group)
        if not total:
            raise MonopolyError("There are no houses to sell there. `?monopoly mortgage` or a trade might help.")
        if not 1 <= count <= total:
            raise MonopolyError(f"There are {total} to sell on that color, counting a hotel as 5.")
        gain = HOUSE_COSTS[SQUARES[square][3]] * count // 2
        for _ in range(count):
            highest = max(group, key=lambda i: (self.built(i), i == square))
            left = self.houses.pop(str(highest)) - 1
            if left:
                self.houses[str(highest)] = left
        self.players[who].cash += gain
        self.news.append(f"🏚️ {self.label(who)} sold {count} for {money(gain)}: {self._buildings(group)}.")
        self._paid_up(who)

    def mortgage(self, who: int, square: int) -> None:
        self._calm()
        if square in self.mortgaged:
            raise MonopolyError("That's already mortgaged.")
        if any(self.built(i) for i in group_of(square)):
            raise MonopolyError("Sell the houses on that color first.")
        gain = SQUARES[square][2] // 2
        self.mortgaged.append(square)
        self.players[who].cash += gain
        self.news.append(f"📄 {self.label(who)} mortgaged {title(square)} for {money(gain)}.")
        self._paid_up(who)

    def redeem(self, who: int, square: int) -> None:
        self._calm()
        if square not in self.mortgaged:
            raise MonopolyError("That isn't mortgaged.")
        cost = self.redeem_cost(square)
        if self.players[who].cash < cost:
            raise MonopolyError(f"Paying that off costs {money(cost)}, and you have {money(self.players[who].cash)}.")
        self.mortgaged.remove(square)
        self.players[who].cash -= cost
        self.news.append(f"📄 {self.label(who)} paid off {title(square)} for {money(cost)}.")

    @staticmethod
    def redeem_cost(square: int) -> int:
        return SQUARES[square][2] // 2 * 11 // 10

    def _paid_up(self, who: int) -> None:
        """Carry on if this player can now pay what they owe."""
        if self.phase == "debt" and self.waiting_on() == who and self.players[who].cash >= self.debts[0][2]:
            self.news.append(f"✅ {self.label(who)} paid the {money(self.debts[0][2])} they owed.")
            self._carry_on()

    def raise_cash(self, who: int) -> None:
        """Sell and mortgage whatever hurts least until a debt is paid."""
        self._need("debt")
        if self.waiting_on() != who:
            raise MonopolyError("You don't owe anything.")
        step = self.step
        while self.step == step:
            free = [
                i for i in self.owned(who)
                if i not in self.mortgaged and not any(self.built(j) for j in group_of(i))
            ]
            spare = [i for i in free if not self.has_set(who, i)]
            built = [i for i in self.owned(who) if self.built(i)]
            if spare:
                self.mortgage(who, min(spare, key=lambda i: SQUARES[i][2]))
            elif built:
                self.sell(who, min(built, key=lambda i: SQUARES[i][2]), 1)
            else:
                self.mortgage(who, min(free, key=lambda i: SQUARES[i][2]))

    def give_up(self, who: int) -> None:
        self._need("debt")
        if self.waiting_on() != who:
            raise MonopolyError("You don't owe anything. Use `?monopoly quit` to leave.")
        _, creditor, _ = self.debts.pop(0)
        self._bankrupt(who, creditor)
        if self.winner is None:
            self._carry_on()

    # Trading

    def propose(self, who: int, other: int, text: str) -> None:
        """Offer a trade, such as "maple grove, 50 for honey hill"."""
        self._calm()
        sides = re.split(r"\s+for\s+|^for\s+", f" {text.strip()} ", maxsplit=1, flags=re.IGNORECASE)
        if len(sides) != 2:
            raise MonopolyError(
                "Say what you're giving, then what for: `?monopoly trade @someone maple grove, 50 for honey hill`"
            )
        give, give_cash = parse_side(sides[0])
        get, get_cash = parse_side(sides[1])
        if not (give or give_cash) and not (get or get_cash):
            raise MonopolyError("That's a trade of nothing for nothing.")
        offer = {
            "from": who, "to": other, "give": give, "give_cash": give_cash,
            "get": get, "get_cash": get_cash, "message_id": 0,
        }
        self.check_offer(offer)
        self.offer = offer

    def check_offer(self, offer: dict) -> None:
        for who, squares, cash in (
            (offer["from"], offer["give"], offer["give_cash"]), (offer["to"], offer["get"], offer["get_cash"]),
        ):
            if self.players[who].out:
                raise MonopolyError(f"{self.label(who)} is out of the game.")
            for i in squares:
                if self.owner(i) != who:
                    raise MonopolyError(f"{self.label(who)} doesn't own **{SQUARES[i][1]}**.")
                if any(self.built(j) for j in group_of(i)):
                    raise MonopolyError(f"The houses on {SQUARES[i][1]}'s color have to be sold first.")
            if cash > self.players[who].cash:
                raise MonopolyError(f"{self.label(who)} only has {money(self.players[who].cash)}.")

    def offer_text(self) -> str:
        offer = self.offer
        def side(squares: list[int], cash: int) -> str:
            things = [title(i) + (" (mortgaged)" if i in self.mortgaged else "") for i in squares]
            return listed(things + ([money(cash)] if cash else []) or ["nothing"])
        return (
            f"🤝 {self.label(offer['from'])} offers {self.label(offer['to'])} a trade:\n"
            f"**Gives:** {side(offer['give'], offer['give_cash'])}\n"
            f"**Wants:** {side(offer['get'], offer['get_cash'])}"
        )

    def accept(self, who: int) -> None:
        self._calm()
        offer = self.offer
        if offer is None or offer["to"] != who:
            raise MonopolyError("Nobody's offered you a trade.")
        try:
            self.check_offer(offer)
        except MonopolyError as error:
            self.offer = None
            raise MonopolyError(f"That trade can't happen any more. {error}")
        self.offer = None
        a, b = offer["from"], offer["to"]
        for i in offer["give"]:
            self.owners[str(i)] = b
        for i in offer["get"]:
            self.owners[str(i)] = a
        self.players[a].cash += offer["get_cash"] - offer["give_cash"]
        self.players[b].cash += offer["give_cash"] - offer["get_cash"]
        self.news.append(f"🤝 {self.label(a)} and {self.label(b)} shook on it.")
        self._paid_up(a)
        self._paid_up(b)

    def refuse(self, who: int) -> None:
        if self.offer is None or who not in (self.offer["from"], self.offer["to"]):
            raise MonopolyError("There's no trade waiting for you.")
        word = "said no to the trade" if who == self.offer["to"] else "took the offer back"
        self.offer = None
        self.news.append(f"🙅 {self.label(who)} {word}.")

    # The computer players

    def _worth(self, who: int, square: int) -> int:
        """What a property is worth to someone, whoever owns it now."""
        price = SQUARES[square][2]
        group = group_of(square)
        others = [i for i in group if i != square]
        mine = sum(self.owner(i) == who for i in others)
        if SQUARES[square][0] == "street":
            if mine == len(others):
                return int(price * 2.2)  # completes a set
            rivals = {self.owner(i) for i in others} - {None, who}
            if len(rivals) == 1 and all(self.owner(i) is not None for i in others):
                return int(price * 1.5)  # stops somebody else's
        return int(price * (1 + 0.15 * mine))

    def good_deal(self, who: int, offer: dict) -> bool:
        """Whether a computer player should say yes."""
        other = offer["from"] if who == offer["to"] else offer["to"]
        gets, gives = (offer["give"], offer["get"]) if who == offer["to"] else (offer["get"], offer["give"])
        cash = offer["give_cash"] - offer["get_cash"]
        if who == offer["from"]:
            cash = -cash
        if self.players[who].cash + cash < 50:
            return False

        def sets(player: int, gained: list[int], lost: list[int]) -> int:
            """The value of the complete streets someone would have."""
            held = (set(self.owned(player)) | set(gained)) - set(lost)
            return sum(
                sum(SQUARES[i][2] for i in group) for group in GROUPS.values()
                if SQUARES[group[0]][3] and set(group) <= held
            )

        def value(squares: list[int]) -> float:
            return sum(SQUARES[i][2] * (0.6 if i in self.mortgaged else 1.15) for i in squares)

        mine = sets(who, gets, gives) - sets(who, [], [])
        theirs = sets(other, gives, gets) - sets(other, [], [])
        return value(gets) - value(gives) + cash + mine * 1.1 - theirs * 0.9 > 0

    def act_for(self, who: int) -> None:
        """Make one decision for someone, as a computer player would."""
        player = self.players[who]
        if self.phase == "debt":
            self.raise_cash(who)
        elif self.phase == "buy":
            keep = 100 if self.round > 3 else 0
            worth_it = self._worth(who, self.landed) > SQUARES[self.landed][2]
            if player.cash - SQUARES[self.landed][2] >= (0 if worth_it else keep):
                self.buy()
            else:
                self.start_auction()
        else:
            if player.jailed and player.passes:
                self.leave_jail(use_card=True)
            elif player.jailed and self.round <= 10 and player.cash > 300:
                self.leave_jail(use_card=False)
            self.roll()

    def manage_for(self, who: int) -> None:
        """Let a computer player pay off mortgages, build, and trade."""
        player = self.players[who]
        for i in sorted(self.owned(who), key=lambda i: not self.has_set(who, i)):
            if i in self.mortgaged and player.cash - self.redeem_cost(i) > 300:
                self.redeem(who, i)
        reserve = 150 + 10 * min(self.round, 15)
        for group in GROUPS.values():
            color = SQUARES[group[0]][3]
            if not color or not self.has_set(who, group[0]) or any(i in self.mortgaged for i in group):
                continue
            space = sum(HOTEL - self.built(i) for i in group)
            count = min(space, (player.cash - reserve) // HOUSE_COSTS[color])
            if count > 0:
                self.build(who, group[-1], count)
        self._seek_trade(who)

    def _seek_trade(self, who: int) -> None:
        """Look for the last piece of a set, and offer to buy or swap for it."""
        if self.offer is not None or random.random() > 0.35:
            return
        for group in GROUPS.values():
            missing = [i for i in group if self.owner(i) != who]
            if not SQUARES[group[0]][3] or len(missing) != 1:
                continue
            want, holder = missing[0], self.owner(missing[0])
            if holder is None or any(self.built(i) for i in group):
                continue
            if self.round - self.asked.get(f"{who} {want}", -9) < 6:
                continue  # don't pester people
            # Something that finishes a set for them is the best thing to swap.
            swaps = [
                i for i in self.owned(who)
                if i not in group and not any(self.built(j) for j in group_of(i))
                and SQUARES[i][3] and all(self.owner(j) == holder for j in group_of(i) if j != i)
            ]
            price = SQUARES[want][2]
            for give, cash in [([i], c) for i in swaps for c in (0, 50, 150)] + [([], price * n) for n in (2, 3)]:
                offer = {
                    "from": who, "to": holder, "give": give, "give_cash": cash,
                    "get": [want], "get_cash": 0, "message_id": 0,
                }
                if not self.good_deal(who, offer):
                    continue
                # People get the first idea. Other bots only hear ones they'd like.
                if self.players[holder].is_bot and not self.good_deal(holder, offer):
                    continue
                self.offer = offer
                self.asked[f"{who} {want}"] = self.round
                if self.players[holder].is_bot:
                    self.news.append(self.offer_text())
                    self.accept(holder)
                return

    def play_bots(self) -> None:
        """Let the computer players go until a person has to do something."""
        managed = None
        while self.winner is None and self.someone_left():
            who = self.waiting_on()
            if who is None or not self.players[who].is_bot:
                return
            if self.phase == "roll" and managed != (self.round, self.turn):
                managed = (self.round, self.turn)
                self.manage_for(who)
            self.act_for(who)

    def someone_left(self) -> bool:
        """Whether any people are still in the game."""
        return any(not p.is_bot and not p.out for p in self.players)

    # Describing the game

    def table(self) -> str:
        lines = []
        for who, player in enumerate(self.players):
            if player.out:
                lines.append(f"-# {COLORS[who][0]} ~~{player.name}~~ is bankrupt")
                continue
            owned = self.owned(who)
            sets = {SQUARES[i][3] for i in owned if SQUARES[i][3] and self.has_set(who, i)}
            lines.append(
                f"{self.label(who)}: {money(player.cash)}, {len(owned)} "
                f"propert{'y' if len(owned) == 1 else 'ies'}"
                + (f", has all of {' '.join(SPOTS[c] for c in SPOTS if c in sets)}" if sets else "")
                + (" 🔒" if player.jailed else "")
            )
        return "\n".join(lines)

    def my_assets(self, who: int) -> str:
        player = self.players[who]
        lines = [f"{self.label(who)}: **{money(player.cash)}** in cash, worth **{money(self.wealth(who))}** in all"]
        for name, group in GROUPS.items():
            for i in group:
                if self.owner(i) != who:
                    continue
                notes = []
                if i in self.mortgaged:
                    notes.append(f"mortgaged, {money(self.redeem_cost(i))} to pay off")
                elif SQUARES[i][0] != "utility":
                    notes.append(f"rent {money(self.rent(i, 0))}")
                if self.built(i):
                    notes.append("🏨" if self.built(i) == HOTEL else "🏠" * self.built(i))
                lines.append(f"{title(i)}{': ' + ', '.join(notes) if notes else ''}")
            missing = [SQUARES[i][1] for i in group if self.owner(i) != who]
            if missing and len(missing) < len(group) and name in SPOTS:
                lines.append(f"-# to finish {name}: {listed(missing)}")
        if player.passes:
            lines.append(f"🃏 {player.passes} get out of jail card{'s' * (player.passes != 1)}")
        return "\n".join(lines)

    def deed(self, square: int) -> str:
        kind, _, price, color = SQUARES[square]
        owner = self.owner(square)
        held = "nobody yet" if owner is None else self.label(owner)
        lines = [f"**{title(square)}** costs {money(price)}. Owner: {held}"]
        if kind == "street":
            base, *more = rents(square)
            lines.append(f"Rent {money(base)}, or {money(base * 2)} with the whole color")
            lines.append("🏠 " + " · ".join(f"{n}: {money(r)}" for n, r in enumerate(more[:4], 1)))
            lines.append(f"🏨 Hotel: {money(more[4])}. Houses cost {money(HOUSE_COSTS[color])} each")
        elif kind == "station":
            lines.append("Rent $25, $50, $100 or $200, depending on how many stations the owner has")
        else:
            lines.append("Rent is 4 times the dice, or 10 times if the owner has both")
        lines.append(f"Mortgages for {money(price // 2)}" + (", and is mortgaged now" if square in self.mortgaged else ""))
        return "\n".join(lines)

    def prompt(self) -> str:
        """What the game is waiting for."""
        if self.phase == "auction":
            auction = self.auction
            high = (
                f"**{money(auction['bid'])}** from {self.label(auction['bidder'])}"
                if auction["bidder"] is not None else "no bids yet"
            )
            left = [f"<@{self.players[i].id}>" for i in self.alive()
                    if not self.players[i].is_bot and i not in auction["out"] and i != auction["bidder"]]
            return (
                f"🔨 **Auction: {title(auction['square'])}** (worth {money(SQUARES[auction['square']][2])})\n"
                f"Highest: {high}. Closes <t:{int(auction['ends'])}:R>.\n"
                f"{' '.join(left)} bid with the buttons or `?monopoly bid 120`"
            )
        who = self.waiting_on()
        player = self.players[who]
        ping = f"<@{player.id}>"
        if self.phase == "debt":
            return (
                f"{ping}, you owe **{money(self.debts[0][2])}** and only have {money(player.cash)}. "
                "Mortgage, sell houses or trade, or press **Raise it for me**."
            )
        if self.phase == "buy":
            return (
                f"{ping}, buy **{title(self.landed)}** for **{money(SQUARES[self.landed][2])}**? "
                f"You have {money(player.cash)}. If you don't, it goes to auction."
            )
        if player.jailed:
            tries = f"{player.jailed} {'try' if player.jailed == 1 else 'tries'} left"
            return f"{ping}, you're in jail. Roll doubles ({tries}), pay {money(FINE)} or use a card."
        return f"{ping}, it's your turn{' again' if self.doubles else ''}. Roll!"

    def controls(self) -> list[str]:
        """Which buttons to show."""
        if self.phase == "auction":
            return ["bid10", "bid50", "bid100", "pass"]
        if self.phase == "debt":
            return ["raise", "giveup", "assets"]
        if self.phase == "buy":
            return ["buy", "auction", "deed", "assets"]
        jail = ["fine", *(["card"] if self.current.passes else [])] if self.current.jailed else []
        return ["roll", *jail, "assets", "rules"]


# The picture


@cache
def _board() -> bytes:
    return zlib.decompress(base64.b85decode(PIXELS))


def corner(square: int) -> tuple[int, int]:
    """The top left of a square, which run clockwise from the bottom right."""
    side, along = divmod(square, 10)
    column, row = [(10 - along, 10), (0, 10 - along), (along, 0), (10, along)][side]
    return column * SQUARE_WIDTH, row * SQUARE_HEIGHT


class Canvas:
    """The board, one byte per pixel, with room for a few more colors."""

    def __init__(self):
        self.pixels = bytearray(_board())
        self.table = bytearray(bytes.fromhex(PALETTE))
        self.colors: dict[tuple, int] = {}

    def color(self, color: tuple[int, int, int]) -> int:
        if color not in self.colors:
            self.colors[color] = len(self.table) // 3
            self.table += bytes(color)
        return self.colors[color]

    def box(self, x: int, y: int, width: int, height: int, color) -> None:
        fill = bytes([self.color(color)]) * width
        for row in range(y, y + height):
            self.pixels[row * WIDTH + x:row * WIDTH + x + width] = fill

    def framed(self, x: int, y: int, width: int, height: int, color) -> None:
        self.box(x, y, width, height, INK)
        self.box(x + 1, y + 1, width - 2, height - 2, color)

    def disc(self, x: int, y: int, radius: int, color) -> None:
        for size, shade in ((radius + 0.4, INK), (radius - 1.6, WHITE), (radius - 3.6, color)):
            for dy in range(-radius, radius + 1):
                half = int(max(0, size * size - dy * dy) ** 0.5)
                if abs(dy) <= size:
                    self.box(x - half, y + dy, half * 2 + 1, 1, shade)

    def write(self, x: int, y: int, text: str) -> None:
        shades = [
            self.color(tuple(round(b + (i - b) * n / 5) for b, i in zip(BACKGROUND, INK))) for n in range(1, 6)
        ]
        for letter in text:
            rows = GLYPHS[letter]
            for dy, row in enumerate(rows):
                for dx, solid in enumerate(row):
                    if solid != "0":
                        self.pixels[(y + dy) * WIDTH + x + dx] = shades[int(solid) - 1]
            x += len(rows[0])

    def png(self) -> bytes:
        def chunk(kind: bytes, body: bytes) -> bytes:
            return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

        rows = b"".join(b"\0" + self.pixels[y * WIDTH:(y + 1) * WIDTH] for y in range(HEIGHT))
        return b"".join([
            b"\x89PNG\r\n\x1a\n", chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 3, 0, 0, 0)),
            chunk(b"PLTE", bytes(self.table)), chunk(b"IDAT", zlib.compress(rows, 6)), chunk(b"IEND", b""),
        ])


INK, WHITE, GREY = (38, 34, 30), (255, 255, 255), (165, 162, 155)
CHIPS = {  # the same colors as on the board
    "Moss": (104, 128, 72), "Sky": (120, 190, 226), "Rose": (222, 120, 168), "Orange": (238, 150, 62),
    "Red": (208, 72, 64), "Gold": (240, 204, 72), "Green": (58, 146, 88), "Violet": (104, 82, 170),
    "station": (92, 92, 96), "utility": (170, 150, 120),
}


def picture(game: Game) -> bytes:
    """Draw the board as a PNG."""
    canvas = Canvas()
    for square in BUYABLE:
        x, y = corner(square)
        owner = game.owner(square)
        if owner is not None:  # a strip in the owner's color, grey in the middle if mortgaged
            canvas.framed(x + 2, y + SQUARE_HEIGHT - 11, SQUARE_WIDTH - 4, 9, COLORS[owner][1])
            if square in game.mortgaged:
                canvas.framed(x + 24, y + SQUARE_HEIGHT - 11, SQUARE_WIDTH - 48, 9, GREY)
        if game.built(square) == HOTEL:
            canvas.framed(x + 36, y + 2, 40, 11, WHITE)
            canvas.box(x + 39, y + 5, 34, 5, (200, 40, 40))
        else:
            for n in range(game.built(square)):
                canvas.framed(x + 23 + n * 17, y + 2, 14, 11, WHITE)
    for square in range(len(SQUARES)):
        here = [i for i in game.alive() if game.players[i].place == square]
        x, y = corner(square)
        for n, who in enumerate(here):
            left = x + SQUARE_WIDTH // 2 - (len(here) - 1) * 9 + n * 18
            canvas.disc(left, y + 57, 10, COLORS[who][1])
    for row, who in enumerate(game.alive()):
        y = 320 + row * 76
        if game.winner is None and who == game.waiting_on():
            canvas.box(150, y - 26, 6, 52, COLORS[who][1])
        canvas.disc(188, y, 17, COLORS[who][1])
        canvas.write(220, y - 10, money(game.players[who].cash))
        for n, square in enumerate(game.owned(who)):
            _, _, _, color = SQUARES[square]
            canvas.framed(350 + n * 26, y - 14, 22, 28, CHIPS[color or SQUARES[square][0]])
            if square in game.mortgaged:
                canvas.framed(355 + n * 26, y - 3, 12, 6, WHITE)
    return canvas.png()


# Running games in Discord

RULES = f"""🏘️ **How to play**
Roll, buy places, and charge everyone else rent until they're broke. The buttons cover each turn, and these work any time, even when it isn't your turn:
`?monopoly build maple 2`: add houses once you own a whole color. They're spread out evenly
`?monopoly sell maple 2`: sell houses for half price
`?monopoly mortgage maple` and `redeem maple`: borrow half its price, and pay it back plus 10%
`?monopoly trade @someone maple, 50 for honey hill`: offer a trade. Bots listen too: `trade redwood …`
`?monopoly assets`: what you own · `?monopoly look maple`: what it charges · `?monopoly`: the board

**The basics**
• Everyone starts with {money(START_CASH)} and gets {money(SALARY)} for passing Start
• If someone doesn't buy where they land, it goes to auction for everyone
• Rent doubles when you own a whole color, and climbs fast with houses. The fifth house is a hotel
• Doubles roll again, but three in a row is jail. You can still collect rent in there
• If you can't pay, you have to sell or mortgage. If that isn't enough, you're out

**If you need to:** `?monopoly skip` when someone's been gone {SKIP_MINUTES} minutes, `?monopoly quit` to let me play for you, `?monopoly stop` to end the game
-# A normal game lasts {ROUNDS} rounds, then the richest wins, counting property and houses."""

ACTIONS = {
    "": "map", "map": "map", "board": "map", "show": "map", "status": "map",
    "join": "join", "leave": "quit", "quit": "quit", "bot": "bot", "bots": "bot", "start": "start",
    "roll": "roll", "dice": "roll", "buy": "buy", "auction": "auction", "bid": "bid", "pass": "pass",
    "pay": "fine", "fine": "fine", "bail": "fine", "card": "card", "raise": "raise", "bankrupt": "giveup",
    "build": "build", "house": "build", "sell": "sell", "mortgage": "mortgage", "redeem": "redeem",
    "unmortgage": "redeem", "trade": "trade", "offer": "trade", "accept": "accept", "decline": "refuse",
    "refuse": "refuse", "assets": "assets", "land": "assets", "deeds": "assets", "me": "assets",
    "look": "look", "info": "look", "rules": "rules", "help": "rules", "skip": "skip", "stop": "stop",
    "cancel": "stop",
}
LOBBY_ACTIONS = ("map", "join", "quit", "bot", "start")


class Monopoly:
    """Every channel's game, and the ?monopoly command."""

    def __init__(self, bot, file: Path):
        self.bot = bot
        self.file = file
        self.games: dict[int, Game] = {}  # channel ID -> game
        self.timers: dict[int, asyncio.Task] = {}  # channel ID -> auction clock
        # Games need more commands than the usual limit on witty replies.
        self.limit = commands.CooldownMapping.from_cooldown(20, 30, commands.BucketType.user)
        self._load()

    def _load(self) -> None:
        try:
            saved = json.loads(self.file.read_text())
        except FileNotFoundError:
            return
        except (OSError, ValueError) as error:
            log.error("Could not read the saved games: %s", error)
            return
        for channel_id, data in saved.items():
            try:
                game = Game.from_dict(data)
            except (ValueError, TypeError, KeyError, AttributeError) as error:
                log.error("Could not load the game in channel %s: %s", channel_id, error)
                continue
            if time.time() - game.moved_at < KEEP_DAYS * 86400:
                if game.auction:  # give people a chance to come back
                    game.auction["ends"] = time.time() + 4 * AUCTION_SECONDS
                self.games[int(channel_id)] = game

    def _save(self) -> None:
        temporary = self.file.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps({str(k): g.to_dict() for k, g in self.games.items()}))
            temporary.replace(self.file)
        except OSError as error:
            log.error("Could not save the games: %s", error)

    def resume(self) -> None:
        """Restart the clock on auctions that a restart interrupted."""
        for channel_id, game in self.games.items():
            if game.auction:
                self._start_clock(self.bot.get_partial_messageable(channel_id), channel_id, game)

    async def command(self, message, text: str, raw: str) -> None:
        """Handle "?monopoly" and everything that can follow it. `raw` is the
        text with mentions still in it."""
        channel, author = message.channel, message.author
        allowed = channel.permissions_for(message.guild.me)
        if not allowed.send_messages:
            return
        game = self.games.get(channel.id)
        playing = game is not None and game.number(author.id) is not None
        if (self.limit if playing else self.bot.quip_limit).get_bucket(message).update_rate_limit():
            return
        if not allowed.attach_files:
            await self.bot.say(message, "I need the **Attach Files** permission here to show the board.")
            return
        # A slash command puts mentions before everything else.
        people = [int(i) for i in re.findall(r"<@!?(\d+)>", raw)]
        unmentioned = " ".join(re.sub(r"<@!?\d+>", " ", raw).split())
        word, _, rest = (unmentioned if people else text.strip()).partition(" ")
        action = ACTIONS.get(word.lower())
        try:
            if action is None:
                raise MonopolyError(f"I don't know **{clip(word)}**. `?monopoly rules` lists what you can do.")
            await self._act(message, game, action, rest.strip(), people[0] if people else None)
        except MonopolyError as error:
            await self.bot.say(message, str(error))

    async def _act(self, message, game: Game | None, action: str, rest: str, person: int | None) -> None:
        channel, user = message.channel, message.author
        if action == "rules":
            await self.bot.say(message, RULES)
            return
        if game is None:
            if action not in ("map", "join", "start"):
                raise MonopolyError("There's no game here. Type `?monopoly` to start one.")
            game = self.games[channel.id] = Game(new_player(user))
            await self._post_lobby(channel, game)
            return
        if action == "stop":
            if user.id != game.host_id and not channel.permissions_for(user).manage_messages:
                raise MonopolyError("Only whoever started the game, or a moderator, can stop it.")
            self._close(channel.id)
            await self.bot.say(message, "🏘️ Monopoly stopped. The bank keeps everything.")
        elif not game.started:
            if action not in LOBBY_ACTIONS:
                raise MonopolyError("The game hasn't started yet. Use `?monopoly start` once everyone's in.")
            if action == "start":
                self.start(game, user.id, rest.lower().startswith(("end", "full", "long")))
                await self.publish(channel, game)
                return
            if action != "map":
                self.change_lobby(game, user, action)
            await self._post_lobby(channel, game)
        elif action == "map":
            await self.publish(channel, game)
        elif action == "look":
            await self.bot.say(message, game.deed(find_property(rest)))
        elif action in LOBBY_ACTIONS and action != "quit":
            raise MonopolyError("The game's already going. Wait for the next one.")
        elif action == "assets" and (person or rest):
            await self.bot.say(message, game.my_assets(self._other(game, None, person, rest)[0])[:2000])
        else:
            who = self.playing(game, user.id)
            if action == "assets":
                await self.bot.say(message, game.my_assets(who)[:2000])
                return
            step, auction = game.step, game.auction
            self.do(game, who, action, rest, person)
            self._save()
            if action == "trade" and game.offer:
                await self._post_offer(channel, game)
            elif action == "bid" or (action == "pass" and game.step == step):
                await self._show_auction(channel, game, auction)
            else:
                await self._after(channel, game, step, lambda text: self.bot.say(message, text))

    @staticmethod
    def playing(game: Game, user_id: int) -> int:
        """Someone's player number, if they can still play."""
        who = game.number(user_id)
        if who is None or game.players[who].is_bot:
            raise MonopolyError("You're not in this game.")
        if game.players[who].out:
            raise MonopolyError("You're bankrupt. Go home.")
        return who

    def _other(self, game: Game, who: int | None, person: int | None, text: str) -> tuple[int, str]:
        """Find another player by mention, or by name at the start of `text`.
        Returns their number and the rest of the text."""
        if person is not None:
            found = game.number(person)
            if found is None and person == self.bot.user.id:
                # Mentioning Redwood means the first bot
                found = next((i for i, p in enumerate(game.players) if p.id < 0), None)
        else:
            found = None
            words = text.lstrip("@").lower()
            for i in sorted(range(len(game.players)), key=lambda i: -len(game.players[i].name)):
                name = game.players[i].name.replace("\\", "").lower()
                if words == name or words.startswith(f"{name} "):
                    found, text = i, text.lstrip("@")[len(name):].strip()
                    break
        if found is None:
            raise MonopolyError("Who with? Mention someone in the game, or type a bot's name.")
        if found == who:
            raise MonopolyError("You can't trade with yourself.")
        return found, text

    def do(self, game: Game, who: int, action: str, rest: str = "", person: int | None = None) -> None:
        """Carry out one player's move, then let the bots go."""
        if action in ("roll", "buy", "auction", "fine", "card"):
            if game.phase in ("roll", "buy") and who != game.turn:
                raise MonopolyError(f"It's {game.label(game.turn)}'s turn.")
            if action == "auction" and game.phase == "auction":
                raise MonopolyError("It's already on. Bid or pass.")
            {
                "roll": game.roll, "buy": game.buy, "auction": game.start_auction,
                "fine": lambda: game.leave_jail(False), "card": lambda: game.leave_jail(True),
            }[action]()
        elif action == "bid":
            game.bid(who, parse_amount(rest))
        elif action == "pass":
            if game.phase == "buy" and who == game.turn:
                game.start_auction()
            else:
                if game.phase != "auction":
                    raise MonopolyError("There's nothing to pass on.")
                game.pass_auction(who)
        elif action == "raise":
            game.raise_cash(who)
        elif action == "giveup":
            game.give_up(who)
        elif action in ("build", "sell"):
            name, count = split_count(rest)
            (game.build if action == "build" else game.sell)(who, game._mine(who, name), count)
        elif action == "mortgage":
            game.mortgage(who, game._mine(who, rest))
        elif action == "redeem":
            game.redeem(who, game._mine(who, rest))
        elif action == "trade":
            other, terms = self._other(game, who, person, rest)
            game.propose(who, other, terms)
            if game.players[other].is_bot:
                self._bot_answers(game)
        elif action == "accept":
            game.accept(who)
        elif action == "refuse":
            game.refuse(who)
        elif action == "skip":
            self._skip(game, who)
        elif action == "quit":
            game.players[who].is_bot = True
            game.news.append(f"🏳️ {game.label(who)} walked away, so I'm playing for them now.")
            if game.phase == "auction" and who != game.auction["bidder"]:
                game._bot_bids()
        game.play_bots()

    @staticmethod
    def _bot_answers(game: Game) -> None:
        game.news.append(game.offer_text())
        other = game.offer["to"]
        if game.good_deal(other, game.offer):
            game.accept(other)
        else:
            game.offer = None
            game.news.append(f"🙅 {game.label(other)}: Absolutely not. Make it worth my while.")

    @staticmethod
    def _skip(game: Game, who: int) -> None:
        late = game.waiting_on()
        if late is None:
            raise MonopolyError("There's an auction on, which ends by itself.")
        if late == who:
            raise MonopolyError("It's you we're waiting for.")
        if time.time() - game.moved_at < SKIP_MINUTES * 60:
            ready = int(game.moved_at + SKIP_MINUTES * 60)
            raise MonopolyError(f"Give {game.label(late)} a chance. You can skip them <t:{ready}:R>.")
        game.news.append(f"⏭️ Playing this turn for {game.label(late)}.")
        turn = game.round, game.turn
        while game.winner is None and (game.round, game.turn) == turn and game.waiting_on() == late:
            game.act_for(late)

    # Showing things

    async def _after(self, channel, game: Game, step: int, say) -> None:
        """Show what a move did: the board if the game moved on, or just text."""
        if game.step != step or game.winner is not None or not game.someone_left():
            await self.publish(channel, game)
        else:
            news, game.news = game.news, []
            await say("\n".join(news)[-2000:] or "Done.")
            self._save()

    async def _draw(self, game: Game) -> discord.File:
        frozen = Game.from_dict(json.loads(json.dumps(game.to_dict())))
        # In another thread, so the rest of the bot isn't held up.
        return discord.File(io.BytesIO(await asyncio.to_thread(picture, frozen)), "monopoly.png")

    async def publish(self, channel, game: Game) -> None:
        """Show the news, the board and what happens next."""
        over = game.winner is not None or not game.someone_left()
        length = f"Round {game.round}" + ("" if game.endless else f" of {ROUNDS}")
        ending = [f"🏘️ **MONOPOLY** · {length}", game.table()]
        if game.winner is not None:
            champion = game.players[game.winner]
            taunt = "Rent is due, peasants." if champion.is_bot else "Capitalism has a new face."
            ending.append(
                f"\n🏆 {game.label(game.winner)} **wins with {money(game.wealth(game.winner))}!** {taunt}"
            )
        elif over:
            ending.append("\n💀 No humans left. The bots own the forest now.")
        else:
            ending.append(f"\n{game.prompt()}")
        end = "\n".join(ending)
        news, game.news = game.news, []
        room = 1990 - len(end)
        shown: list[str] = []
        for line in reversed(news):  # the latest matters most
            if sum(map(len, shown)) + len(shown) + len(line) + 1 > room - 40:
                shown.append("-# …and more before that")
                break
            shown.append(line)
        text = "\n".join([*reversed(shown), "", end] if shown else [end])
        if over and self.games.get(channel.id) is game:
            self._close(channel.id)
        try:
            sent = await channel.send(
                text[:2000], file=await self._draw(game), allowed_mentions=PEOPLE_ONLY,
                **({} if over else {"view": Controls(game.controls())}),
            )
        except discord.HTTPException as error:
            log.warning("Could not show the board in #%s: %s", channel, error)
            return
        if over or self.games.get(channel.id) is not game:
            return
        game.message_id = sent.id
        self._save()
        self._stop_clock(channel.id)
        if game.auction:
            self._start_clock(channel, channel.id, game)
        if game.offer and not game.offer["message_id"] and not game.players[game.offer["to"]].is_bot:
            await self._post_offer(channel, game)  # one from a bot

    async def _post_offer(self, channel, game: Game) -> None:
        offer = game.offer
        them = game.players[offer["to"]]
        try:
            sent = await channel.send(
                f"{game.offer_text()}\n<@{them.id}>, deal? `?monopoly accept` and `?monopoly decline` work too.",
                view=Controls(["accept", "refuse"]), allowed_mentions=PEOPLE_ONLY,
            )
        except discord.HTTPException as error:
            log.warning("Could not post a trade in #%s: %s", channel, error)
            return
        offer["message_id"] = sent.id
        self._save()

    async def _show_auction(self, channel, game: Game, auction: dict) -> None:
        """Update the bids in `auction`, or move on if it's over."""
        if game.auction is not auction:
            await self.publish(channel, game)
            return
        try:
            await channel.get_partial_message(game.message_id).edit(
                content=f"🏘️ **MONOPOLY**\n{game.table()}\n\n{game.prompt()}"[:2000]
            )
        except discord.HTTPException as error:
            log.warning("Could not update the auction in #%s: %s", channel, error)

    def _start_clock(self, channel, channel_id: int, game: Game) -> None:
        self._stop_clock(channel_id)
        self.timers[channel_id] = asyncio.create_task(self._clock(channel, channel_id, game, game.auction))

    def _stop_clock(self, channel_id: int) -> None:
        timer = self.timers.pop(channel_id, None)
        if timer is not None and timer is not asyncio.current_task():
            timer.cancel()

    async def _clock(self, channel, channel_id: int, game: Game, auction: dict) -> None:
        """End an auction once nobody has bid for a while."""
        while (left := auction["ends"] - time.time()) > 0:
            await asyncio.sleep(left)
        if self.games.get(channel_id) is not game or game.auction is not auction:
            return
        try:
            game.end_auction()
            game.play_bots()
            self._save()
            self.timers.pop(channel_id, None)
            await self.publish(channel, game)
        except Exception:
            log.exception("Could not finish an auction in channel %s", channel_id)

    def _close(self, channel_id: int) -> None:
        self.games.pop(channel_id, None)
        self._stop_clock(channel_id)
        self._save()

    # The lobby

    def lobby_text(self, game: Game) -> str:
        people = "\n".join(f"• {p.name}" for p in game.players)
        return (
            f"🏘️ **MONOPOLY** Started by **{game.players[0].name}**\n{people}\n\n"
            f"Buy up the forest and bankrupt your friends. 2 to {MAX_PLAYERS} players, and bots count.\n"
            f"**Start** plays {ROUNDS} rounds, then the richest wins. **Endless** goes on until everyone "
            "else is bankrupt, which can take days.\n"
            "-# Prefer typing? `?monopoly join`, `?monopoly bot`, `?monopoly start` and `?monopoly start endless`"
        )

    async def _post_lobby(self, channel, game: Game) -> None:
        try:
            sent = await channel.send(
                self.lobby_text(game), view=Controls(LOBBY_BUTTONS),
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException as error:
            log.warning("Could not open a lobby in #%s: %s", channel, error)
            self._close(channel.id)
            return
        game.message_id = sent.id
        self._save()

    def change_lobby(self, game: Game, user, action: str) -> None:
        """Handle joining, leaving and adding bots."""
        who = game.number(user.id)
        if action in ("join", "bot") and len(game.players) >= MAX_PLAYERS:
            raise MonopolyError("The game is full.")
        if action == "join":
            if who is not None:
                raise MonopolyError("You're already in.")
            game.players.append(new_player(user))
        elif action == "quit":
            if who is None:
                raise MonopolyError("You're not in this game.")
            if user.id == game.host_id:
                raise MonopolyError("You started it. Use `?monopoly stop` to cancel the game.")
            game.players.pop(who)
        else:
            if user.id != game.host_id:
                raise MonopolyError("Only the person who started the game can do that.")
            used = {p.name for p in game.players if p.is_bot}
            i = next(i for i, name in enumerate(BOT_NAMES) if name not in used)
            game.players.append(Player(-1 - i, BOT_NAMES[i], is_bot=True))
        self._save()

    def start(self, game: Game, user_id: int, endless: bool) -> None:
        if user_id != game.host_id:
            raise MonopolyError("Only the person who started the game can do that.")
        game.endless = endless
        game.begin()
        game.play_bots()

    # Buttons

    async def press(self, interaction: discord.Interaction, name: str) -> None:
        """Handle a button."""
        channel, user = interaction.channel, interaction.user
        game = self.games.get(interaction.channel_id)
        newest = [game.message_id, game.offer and game.offer["message_id"]] if game else []
        try:
            if name == "rules":
                await whisper(interaction, RULES)
                return
            if interaction.message.id not in newest:
                raise MonopolyError("That one's out of date. Type `?monopoly` for the latest.")
            if not game.started:
                await self._press_lobby(interaction, game, name)
                return
            who = self.playing(game, user.id)
            if name == "assets":
                await whisper(interaction, game.my_assets(who))
                return
            if name == "deed":
                game._need("buy")
                await whisper(interaction, game.deed(game.landed))
                return
            step, auction = game.step, game.auction
            if name.startswith("bid"):
                game._need("auction")
                self.do(game, who, "bid", str(auction["bid"] + int(name[3:])))
            else:
                self.do(game, who, name)
            self._save()
        except MonopolyError as error:
            await whisper(interaction, str(error))
            return
        await interaction.response.defer()
        if name in ("accept", "refuse"):
            try:  # the offer's been answered, so take its buttons away
                await interaction.message.edit(view=None)
            except discord.HTTPException:
                pass
        if auction and name != "quit":
            await self._show_auction(channel, game, auction)
        else:
            async def say(text: str) -> None:
                try:
                    await channel.send(text, allowed_mentions=discord.AllowedMentions.none())
                except discord.HTTPException as error:
                    log.warning("Could not post in #%s: %s", channel, error)
            await self._after(channel, game, step, say)

    async def _press_lobby(self, interaction: discord.Interaction, game: Game, name: str) -> None:
        if name in ("begin", "endless"):
            self.start(game, interaction.user.id, name == "endless")
            await interaction.response.edit_message(view=None)
            await self.publish(interaction.channel, game)
        else:
            self.change_lobby(game, interaction.user, {"leave": "quit", "addbot": "bot"}.get(name, name))
            await interaction.response.edit_message(content=self.lobby_text(game))


PEOPLE_ONLY = discord.AllowedMentions(everyone=False, roles=False, users=True)


def new_player(user) -> Player:
    return Player(user.id, discord.utils.escape_markdown(user.display_name))


async def whisper(interaction: discord.Interaction, text: str) -> None:
    """Answer a button press so that only that person sees it."""
    await interaction.response.send_message(text[:2000], ephemeral=True)


_GREEN, _BLUE = discord.ButtonStyle.success, discord.ButtonStyle.primary
_GREY, _RED = discord.ButtonStyle.secondary, discord.ButtonStyle.danger
BUTTONS = {  # name -> (label, emoji, style)
    "join": ("Join", None, _GREEN), "leave": ("Leave", None, _GREY),
    "addbot": ("Add a bot", "🌲", _GREY), "begin": ("Start", None, _BLUE),
    "endless": ("Endless", None, _BLUE),
    "roll": ("Roll", "🎲", _GREEN), "fine": (f"Pay ${FINE}", None, _BLUE), "card": ("Use card", "🃏", _BLUE),
    "buy": ("Buy it", None, _GREEN), "auction": ("Auction", "🔨", _BLUE), "deed": ("Details", None, _GREY),
    "bid10": ("+$10", None, _BLUE), "bid50": ("+$50", None, _BLUE), "bid100": ("+$100", None, _BLUE),
    "pass": ("Pass", None, _GREY), "raise": ("Raise it for me", None, _GREEN),
    "giveup": ("Go bankrupt", "💀", _RED), "accept": ("Accept", None, _GREEN),
    "refuse": ("Decline", None, _RED), "assets": ("My assets", None, _GREY), "rules": ("How to play", "❔", _GREY),
}
LOBBY_BUTTONS = ["join", "leave", "addbot", "begin", "endless"]


class Controls(discord.ui.View):
    """Some of the buttons above. Their custom_ids let them work after a
    restart, once the bot has registered a view with all of them."""

    def __init__(self, names=tuple(BUTTONS)):
        super().__init__(timeout=None)
        for name in names:
            label, emoji, style = BUTTONS[name]
            button = discord.ui.Button(
                label=label, emoji=emoji, style=style, custom_id=f"redwood:monopoly:{name}"
            )
            button.callback = self._presser(name)
            self.add_item(button)

    @staticmethod
    def _presser(name: str):
        async def pressed(interaction: discord.Interaction) -> None:
            await interaction.client.monopoly.press(interaction, name)

        return pressed
