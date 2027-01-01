# SPDX-License-Identifier: BSD-2-Clause
"""World conquest for ?risk, played with buttons or by typing. The map is in risk_board.py.

Game holds the rules and knows nothing about Discord. Risk runs one game per
channel, and saves them after every move so they survive a restart.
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

import limits
from risk_board import CONTINENTS, DIGITS, HEIGHT, PIXELS, SHADES, TERRITORIES, WIDTH

log = logging.getLogger("redwood.risk")

# Emoji, and the matching color on the map
COLORS = [
    ("🔴", (226, 99, 94)), ("🔵", (94, 151, 220)), ("🟢", (99, 181, 111)),
    ("🟡", (239, 206, 93)), ("🟣", (165, 120, 200)), ("🟠", (243, 156, 81)),
]
SEA, INK, ROUTE = (168, 194, 212), (20, 30, 40), (255, 255, 255)
BOT_NAMES = ["Redwood", "Evil Redwood", "Captain Redwood", "Tiny Redwood", "Redwood the Third"]
MAX_PLAYERS = len(COLORS)
CARDS = {"sword": "🗡️", "horse": "🐎", "bomb": "💣"}
SET_VALUES = [4, 6, 8, 10, 12, 15]  # then 5 more each time
MUST_TRADE = 5  # this many cards are traded in for you
# Players -> armies each at the start, and territories needed to win a normal game
START_ARMIES = {2: 34, 3: 30, 4: 25, 5: 21, 6: 18}
HEAD_START = 6  # with 2 players, extra armies for whoever goes second
TARGETS = {2: 24, 3: 20, 4: 18, 5: 16, 6: 15}
SKIP_MINUTES = 10  # how long before others can skip someone
KEEP_DAYS = 14  # forget games nobody has touched for this long
# Other things people might call a territory
NICKNAMES = {
    "uk": "British Isles", "britain": "British Isles", "england": "British Isles",
    "ireland": "British Isles", "ukraine": "Eastern Europe", "france": "Western Europe", "spain": "Western Europe",
    "germany": "Central Europe", "poland": "Central Europe", "italy": "Southern Europe",
    "greece": "Southern Europe", "norway": "Scandinavia", "sweden": "Scandinavia",
    "mexico": "Central America", "peru": "Andes", "argentina": "Patagonia",
    "chile": "Patagonia", "sudan": "Egypt", "nigeria": "West Africa",
    "ethiopia": "East Africa", "kenya": "East Africa", "south africa": "Southern Africa",
    "kazakhstan": "Central Asia", "korea": "Japan", "thailand": "Southeast Asia",
    "vietnam": "Southeast Asia", "south east asia": "Southeast Asia",
    "philippines": "Indonesia", "new zealand": "Eastern Australia", "png": "New Guinea",
}


class RiskError(Exception):
    """Something that isn't allowed. The text is safe to show in chat."""


class Player:
    def __init__(self, id: int, name: str, is_bot: bool = False, cards=(), out: bool = False):
        self.id = id
        self.name = name
        self.is_bot = is_bot
        self.cards: list[str] = list(cards)
        self.out = out


# Understanding what people type


def plain(text: str) -> str:
    return " ".join(re.sub(r"[^a-z ]", " ", text.lower()).split())


def find_territory(text: str) -> str:
    """Work out which territory someone means, allowing for shortcuts and typos."""
    wanted = plain(text)
    wanted = re.sub(r"^the ", "", wanted)
    if not wanted:
        raise RiskError("Which territory?")
    names = {plain(name): name for name in TERRITORIES}
    if wanted in names:
        return names[wanted]
    if wanted in NICKNAMES:
        return NICKNAMES[wanted]
    # "w canada", "east aus" and "scand" all match by how each word starts.
    words = wanted.split()
    found = [
        name for key, name in names.items()
        if len(key.split()) >= len(words)
        and all(have.startswith(word) for word, have in zip(words, key.split()))
    ] or [name for key, name in names.items() if any(w.startswith(wanted) for w in key.split())]
    if len(found) == 1:
        return found[0]
    if found:
        raise RiskError(f"Which one: {listed(found, 'or')}?")
    close = difflib.get_close_matches(wanted, [*names, *NICKNAMES], n=1, cutoff=0.75)
    if close:
        return names.get(close[0]) or NICKNAMES[close[0]]
    raise RiskError(f"There's no **{clip(text)}** on the map. `?risk map` shows the names.")


def clip(text: str) -> str:
    return discord.utils.escape_markdown(text.strip()[:40])


def shorten(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:max(limit - 1, 0)] + "…"


def listed(names: list[str], word: str = "and") -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} {word} {names[-1]}"


def parse_order(text: str) -> tuple[str, str, int | None]:
    """Split "india from china 5" or "5 from china to india" into (from, to,
    how many). Anything that wasn't given is "" or None."""
    number = re.search(r"(?:\bwith\s+)?\b(\d{1,4})\b", text)
    if number:
        text = f"{text[:number.start()]} {text[number.end():]}"
    text = " ".join(re.sub(r"\b(?:with|all|everyone|armies|army)\b", " ", text.lower()).split())
    text = re.sub(r"^(?:from|to|on|in|into)\s+", "", text)
    count = int(number[1]) if number else None
    if match := re.fullmatch(r"(.+?)\s+from\s+(.+)", text):
        return match[2], match[1], count
    if match := re.fullmatch(r"(.+?)\s*(?:\s(?:to|into|against)\s|->|→|>)\s*(.+)", text):
        return match[1], match[2], count
    return "", text, count


# The rules


class Game:
    def __init__(self, host: Player):
        self.players = [host]
        self.host_id = host.id
        self.started = False
        self.conquest = False  # play until one player is left
        self.land: dict[str, list[int]] = {}  # territory -> [player number, armies]
        self.turn = 0  # player number
        self.round = 1
        self.reserve = 0  # armies still to place
        self.conquered = False  # took something this turn, so earns a card
        self.sets = 0  # sets of cards traded in so far
        self.winner: int | None = None
        self.moved_at = time.time()
        self.message_id = 0  # the newest board, whose buttons work
        self.changes = 0  # goes up with every move, so old buttons can be told apart
        self.news = ""  # what happened just before this turn
        self.last = ""  # the latest thing done this turn
        self.taken: list[str] = []  # territories taken this turn
        self.wiped_out: list[str] = []  # and players knocked out

    # Saving

    def to_dict(self) -> dict:
        return {**vars(self), "players": [vars(player) for player in self.players]}

    @classmethod
    def from_dict(cls, data: dict) -> "Game":
        game = cls(Player(0, ""))
        # Games saved before the board had buttons don't have these.
        for new in ("changes", "news", "last", "taken", "wiped_out"):
            data.setdefault(new, getattr(game, new))
        if set(data) != set(vars(game)):
            raise ValueError("not a saved game")
        vars(game).update(data)
        game.players = [Player(**player) for player in data["players"]]
        if game.started and set(game.land) != set(TERRITORIES):
            raise ValueError("saved with a different map")
        return game

    # Looking things up

    @property
    def current(self) -> Player:
        return self.players[self.turn]

    @property
    def target(self) -> int:
        return len(TERRITORIES) if self.conquest else TARGETS[len(self.players)]

    def number(self, user_id: int) -> int | None:
        return next((i for i, p in enumerate(self.players) if p.id == user_id), None)

    def owned(self, who: int) -> list[str]:
        return [name for name, (owner, _) in self.land.items() if owner == who]

    def armies(self, who: int) -> int:
        return sum(armies for owner, armies in self.land.values() if owner == who)

    def continents(self, who: int) -> list[str]:
        """The continents this player holds all of."""
        return [
            continent for continent in CONTINENTS
            if all(self.land[t][0] == who for t in TERRITORIES if TERRITORIES[t][0] == continent)
        ]

    def income(self, who: int) -> int:
        bonus = sum(CONTINENTS[c] for c in self.continents(who))
        return max(3, len(self.owned(who)) // 3) + bonus

    def enemies_near(self, territory: str) -> list[str]:
        owner = self.land[territory][0]
        return [t for t in TERRITORIES[territory][2] if self.land[t][0] != owner]

    def label(self, who: int) -> str:
        return f"{COLORS[who][0]} **{self.players[who].name}**"

    # Playing

    def begin(self) -> None:
        if len(self.players) < 2:
            raise RiskError("You need someone to fight. Get a friend to join, or add a bot.")
        random.shuffle(self.players)
        self.started = True
        deck = random.sample(list(TERRITORIES), len(TERRITORIES))
        for i, name in enumerate(deck):
            self.land[name] = [i % len(self.players), 1]
        for who in range(len(self.players)):
            mine = self.owned(who)
            extra = HEAD_START if who == 1 and len(self.players) == 2 else 0
            for _ in range(START_ARMIES[len(self.players)] + extra - len(mine)):
                # Mostly to the borders, and not all in one place
                name = min(random.sample(mine, 3), key=lambda t: (not self.enemies_near(t), self.land[t][1]))
                self.land[name][1] += 1
        self._start_turn()

    def _start_turn(self) -> str:
        """Work out new armies. Returns a note if cards were traded in."""
        self.moved_at = time.time()
        self.conquered = False
        self.last, self.taken, self.wiped_out = "", [], []
        if len(self.owned(self.turn)) >= self.target:
            self.winner = self.turn
            self.reserve = 0
            return ""
        self.reserve = self.income(self.turn)
        notes = []
        while len(self.current.cards) >= MUST_TRADE:
            notes.append(self.trade())
        return "\n".join(notes)

    def need_placed(self) -> None:
        if self.reserve:
            raise RiskError(f"Place your armies first: you have **{self.reserve}** left.")

    def place(self, text: str) -> str:
        _, name, count = parse_order(text)
        if not name:
            raise RiskError("Place them where? Try `?risk place brazil 3`.")
        name = find_territory(name)
        if self.land[name][0] != self.turn:
            raise RiskError(f"**{name}** isn't yours.")
        if not self.reserve:
            raise RiskError("You've placed them all. Attack, move or end your turn.")
        count = self.reserve if count is None else count
        if not 1 <= count <= self.reserve:
            raise RiskError(f"You have **{self.reserve}** to place.")
        self.land[name][1] += count
        self.reserve -= count
        text = f"🪖 +{count} in **{name}**, which now has {self.land[name][1]}."
        if self.reserve:
            return f"{text} **{self.reserve}** left to place."
        return f"{text} All placed, so go and attack someone."

    def attack(self, text: str) -> tuple[str, bool]:
        """Returns what happened, and whether the territory was taken."""
        self.need_placed()
        source, target, count = parse_order(text)
        if not target:
            raise RiskError("Attack where? Try `?risk attack india from china`.")
        target = find_territory(target)
        if self.land[target][0] == self.turn:
            raise RiskError(f"**{target}** is already yours. Use `?risk move` to send armies there.")
        nearby = [t for t in TERRITORIES[target][2] if self.land[t][0] == self.turn]
        if source:
            source = find_territory(source)
            if self.land[source][0] != self.turn:
                raise RiskError(f"**{source}** isn't yours.")
            if source not in nearby:
                raise RiskError(f"**{source}** isn't next to **{target}**.")
        elif not nearby:
            raise RiskError(f"You have nothing next to **{target}**.")
        else:
            source = max(nearby, key=lambda t: self.land[t][1])
        spare = self.land[source][1] - 1
        defending = self.land[target][1]
        if not spare:
            raise RiskError(f"**{source}** only has 1 army, and it has to stay.")
        careful = count is None  # so retreat once outnumbered
        if careful:
            count = spare
            if count < defending:
                raise RiskError(
                    f"You're outnumbered: **{count}** from {source} against **{defending}**. "
                    f"To do it anyway, add a number: `?risk attack {target.lower()} from {source.lower()} {count}`"
                )
        if not 1 <= count <= spare:
            raise RiskError(f"You can send up to **{spare}** from {source}, as 1 has to stay.")
        return self._fight(source, target, count, careful)

    def _fight(self, source: str, target: str, count: int, careful: bool) -> tuple[str, bool]:
        victim = self.land[target][0]
        left, defending = count, self.land[target][1]
        head = (
            f"⚔️ {COLORS[self.turn][0]} **{source}** ({count}) attacks "
            f"{COLORS[victim][0]} **{target}** ({defending})"
        )
        rolls = []
        while left and defending and not (careful and left < defending):
            mine = sorted((random.randint(1, 6) for _ in range(min(3, left))), reverse=True)
            theirs = sorted((random.randint(1, 6) for _ in range(min(2, defending))), reverse=True)
            for a, d in zip(mine, theirs):
                if a > d:
                    defending -= 1
                else:
                    left -= 1
            rolls.append(f"{' '.join(map(str, mine))} v {' '.join(map(str, theirs))}")
        lost, killed = count - left, self.land[target][1] - defending
        shown = " · ".join(rolls[:4]) + (f" · and {len(rolls) - 4} more" if len(rolls) > 4 else "")
        lines = [head, f"-# 🎲 {shown}"]
        self.land[source][1] -= lost
        self.land[target][1] = defending
        if defending:
            end = "retreated" if left else "were wiped out"
            lines.append(
                f"🛡️ It held. Your attackers {end}: you lost {lost} and killed {killed}. "
                f"{source} has {self.land[source][1]}, {target} has {defending}."
            )
            return "\n".join(lines), False

        self.land[source][1] -= left
        self.land[target] = [self.turn, left]
        self.conquered = True
        self.taken.append(target)
        lines.append(f"🚩 **{target} is yours!** You lost {lost}, and {left} moved in.")
        continent = TERRITORIES[target][0]
        if continent in self.continents(self.turn):
            lines.append(f"🌍 You hold all of **{continent}**: +{CONTINENTS[continent]} armies a turn.")
        if not self.owned(victim):
            loser = self.players[victim]
            loser.out = True
            lines.append(f"💀 {self.label(victim)} is out of the game!")
            self.wiped_out.append(self.label(victim))
            if loser.cards:
                lines.append(f"You take their cards ({len(loser.cards)}).")
                self.current.cards += loser.cards
                loser.cards = []
            if all(p.out for i, p in enumerate(self.players) if i != self.turn):
                self.winner = self.turn
        return "\n".join(lines), True

    def move(self, text: str) -> str:
        """Move armies between your own territories, which ends the turn."""
        self.need_placed()
        source, target, count = parse_order(text)
        if not source or not target:
            raise RiskError("Move from where to where? Try `?risk move china to india 4`.")
        source, target = find_territory(source), find_territory(target)
        for name in (source, target):
            if self.land[name][0] != self.turn:
                raise RiskError(f"**{name}** isn't yours.")
        if source == target:
            raise RiskError("They're already there.")
        if target not in self.reachable(source):
            raise RiskError(f"There's no way from **{source}** to **{target}** through your own land.")
        spare = self.land[source][1] - 1
        if not spare:
            raise RiskError(f"**{source}** only has 1 army, and it has to stay.")
        count = spare if count is None else count
        if not 1 <= count <= spare:
            raise RiskError(f"You can move up to **{spare}** from {source}, as 1 has to stay.")
        self.land[source][1] -= count
        self.land[target][1] += count
        return f"🚚 {count} moved from **{source}** to **{target}**, which now has {self.land[target][1]}."

    def reachable(self, source: str) -> set[str]:
        owner, seen, queue = self.land[source][0], {source}, [source]
        while queue:
            for name in TERRITORIES[queue.pop()][2]:
                if name not in seen and self.land[name][0] == owner:
                    seen.add(name)
                    queue.append(name)
        return seen - {source}

    def card_set(self) -> list[str] | None:
        """Three of the current player's cards that match, or one of each."""
        cards = self.current.cards
        chosen = next(([kind] * 3 for kind in CARDS if cards.count(kind) >= 3), None)
        if chosen is None and all(kind in cards for kind in CARDS):
            chosen = list(CARDS)
        return chosen

    def trade(self) -> str:
        cards, chosen = self.current.cards, self.card_set()
        if chosen is None:
            raise RiskError("You need three cards the same, or one of each.")
        for kind in chosen:
            cards.remove(kind)
        extra = self.set_value()
        self.sets += 1
        self.reserve += extra
        return f"🎴 Traded {' '.join(CARDS[c] for c in chosen)} for **{extra}** extra armies."

    def set_value(self) -> int:
        beyond = self.sets - len(SET_VALUES) + 1
        return SET_VALUES[self.sets] if beyond <= 0 else SET_VALUES[-1] + 5 * beyond

    def end_turn(self) -> str:
        """Finish the turn and start the next player's. Returns any news."""
        self.need_placed()
        notes = []
        if self.conquered:
            card = random.choice(list(CARDS))
            self.current.cards.append(card)
            notes.append(f"{self.label(self.turn)} earned a card {CARDS[card]}")
        while True:
            self.turn += 1
            if self.turn == len(self.players):
                self.turn, self.round = 0, self.round + 1
            if not self.current.out:
                break
        if note := self._start_turn():
            notes.append(f"{self.label(self.turn)}: {note}")
        return "\n".join(notes)

    # The computer players

    def place_for(self) -> None:
        """Place the current player's armies somewhere sensible."""
        while len(self.current.cards) >= 3 and self.reserve:
            try:
                self.trade()
            except RiskError:
                break
        borders = [t for t in self.owned(self.turn) if self.enemies_near(t)]
        while self.reserve:
            best = max(borders, key=lambda t: self._promise(t, self.reserve))
            # Mostly on the best attack, and some on whatever needs defending
            count = self.reserve if self.reserve <= 4 else -(-self.reserve * 2 // 3)
            self.land[best][1] += count
            self.reserve -= count
            borders = [t for t in borders if t != best] or borders

    def _promise(self, source: str, extra: int = 0) -> float:
        """How good the best attack from here looks."""
        return max(self._worth(source, t, extra) for t in self.enemies_near(source))

    def _worth(self, source: str, target: str, extra: int = 0) -> float:
        owner, defending = self.land[target]
        ratio = (self.land[source][1] - 1 + extra) / defending
        continent = TERRITORIES[target][0]
        places = [t for t in TERRITORIES if TERRITORIES[t][0] == continent]
        share = sum(self.land[t][0] == self.turn for t in places) / len(places)
        value = 1 + 2 * share * share
        if share * len(places) == len(places) - 1:
            value += 2  # this one finishes the continent
        if continent in self.continents(owner):
            value += 2  # this one breaks up somebody's bonus
        if len(self.owned(owner)) <= 2:
            value += 2  # and this one might knock them out
        return value * min(ratio, 3)

    def play_bot(self) -> str:
        """Play the current player's whole turn. Returns a summary."""
        who = self.turn
        name = self.label(who)
        self.place_for()
        taken, news = [], []
        for _ in range(len(TERRITORIES)):
            options = [
                (self._worth(source, target), source, target)
                for source in self.owned(who) for target in self.enemies_near(source)
                if self.land[source][1] - 1 >= max(2, self.land[target][1] * (1.5 if taken else 1.2))
            ]
            if not options:
                break
            _, source, target = max(options)
            text, won = self._fight(source, target, self.land[source][1] - 1, careful=True)
            if won:
                taken.append(target)
            news += [line for line in text.split("\n") if line.startswith("💀")]
            if self.winner is not None:
                break
        text = f"{name} took {listed(taken)}." if taken else f"{name} dug in and took nothing."
        if self.winner is None:
            self._regroup()
            if note := self.end_turn():
                news.append(note)
        return "\n".join([text, *news])

    def _regroup(self) -> None:
        """Send the biggest idle army toward the nearest border."""
        idle = [t for t in self.owned(self.turn) if not self.enemies_near(t) and self.land[t][1] > 1]
        if not idle:
            return
        source = max(idle, key=lambda t: self.land[t][1])
        seen, queue = {source}, [source]
        while queue:
            place = queue.pop(0)
            if self.enemies_near(place):
                self.land[place][1] += self.land[source][1] - 1
                self.land[source][1] = 1
                return
            for name in TERRITORIES[place][2]:
                if name not in seen:
                    seen.add(name)
                    queue.append(name)

    # Describing the game

    def table(self) -> str:
        lines = []
        for who, player in enumerate(self.players):
            if player.out:
                lines.append(f"-# {COLORS[who][0]} ~~{player.name}~~ is out")
                continue
            lines.append(
                f"{'▶️ ' if who == self.turn and self.winner is None else ''}{self.label(who)}: "
                f"{len(self.owned(who))} territories, {self.armies(who)} armies, "
                f"{len(player.cards)} card{'s' * (len(player.cards) != 1)}, +{self.income(who)} a turn"
            )
        return "\n".join(lines)

    def attackers(self, target: str) -> list[str]:
        """The current player's territories that could attack this one, biggest first."""
        near = [t for t in TERRITORIES[target][2] if self.land[t][0] == self.turn and self.land[t][1] > 1]
        return sorted(near, key=lambda t: -self.land[t][1])

    def targets(self) -> list[str]:
        """Everything the current player could attack, best odds first."""
        found = [t for t in TERRITORIES if self.land[t][0] != self.turn and self.attackers(t)]
        return sorted(found, key=lambda t: self.land[t][1] / (self.land[self.attackers(t)[0]][1] - 1))

    def movable(self) -> list[str]:
        """The current player's territories with armies that can go somewhere, biggest first."""
        found = [t for t in self.owned(self.turn) if self.land[t][1] > 1 and self.reachable(t)]
        return sorted(found, key=lambda t: -self.land[t][1])

    def borders_first(self, names) -> list[str]:
        return sorted(names, key=lambda t: (not self.enemies_near(t), t))

    def recap(self) -> str:
        """The current player's turn in a few lines, left behind when it's over."""
        lines = [f"🌍 **RISK** · Round {self.round}"]
        if self.news:
            lines.append(shorten(self.news, 1000))
        took = f"took {listed(self.taken)}" if self.taken else "took nothing"
        lines.append(f"{self.label(self.turn)} {took}.")
        lines += [f"💀 {name} was knocked out." for name in self.wiped_out]
        return "\n".join(lines)[:2000]

    def goal(self) -> str:
        if self.conquest:
            return "Last one standing wins."
        return f"Start your turn with {self.target} of the {len(TERRITORIES)} territories to win."

    def my_land(self, who: int) -> str:
        """Someone's territories, with the enemies next to each."""
        lines = []
        for name in sorted(self.owned(who), key=lambda t: (not self.enemies_near(t), -self.land[t][1])):
            near = ", ".join(
                f"{COLORS[self.land[t][0]][0]} {t} {self.land[t][1]}" for t in self.enemies_near(name)
            )
            lines.append(f"**{name} {self.land[name][1]}** → {near}" if near else f"**{name} {self.land[name][1]}** (safe)")
        text = f"{self.label(who)}, your armies and the enemies next to them:\n"
        for line in lines:
            if len(text) + len(line) > 1900:
                return text + "…and more. `?risk map` shows the rest."
            text += line + "\n"
        return text

    def my_cards(self, who: int) -> str:
        cards = self.players[who].cards
        shown = " ".join(CARDS[card] for card in cards) or "none yet"
        return (
            f"🎴 Your cards: {shown}\nThree the same, or one of each, gets **{self.set_value()}** extra "
            "armies right now. Use `?risk trade` during your turn, before you finish placing.\n"
            "-# You earn a card on any turn where you take a territory."
        )


# The picture


@cache
def _board() -> bytes:
    return zlib.decompress(base64.b85decode(PIXELS))


def _mix(color, other, amount: float) -> bytes:
    return bytes(round(a + (b - a) * amount) for a, b in zip(color, other))


def picture(land: dict[str, list[int]]) -> bytes:
    """Draw the board as a PNG. Each region has its own entries in the color
    table, so changing hands only means changing the table."""
    colors = [SEA] + [COLORS[land[name][0]][1] for name in TERRITORIES]
    table = b"".join(_mix(c, INK, s / (SHADES - 1)) for c in colors for s in range(SHADES))
    table += b"".join(_mix(SEA, ROUTE, s / 3) for s in (1, 2, 3))
    first_digit = len(table) // 3
    table += b"".join(_mix(INK, (255, 255, 255), s / 5) for s in range(1, 6))

    pixels = bytearray(_board())
    for name, (_, (x, y), _) in TERRITORIES.items():
        text = str(min(land[name][1], 999))
        step = 7 if len(text) == 3 else 8
        left = x - (step * len(text)) // 2
        for i, digit in enumerate(text):
            for dy, row in enumerate(DIGITS[int(digit)]):
                start = (y - 5 + dy) * WIDTH + left + i * step
                for dx, solid in enumerate(row):
                    if solid != "0":
                        pixels[start + dx] = first_digit + int(solid) - 1

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    rows = b"".join(b"\0" + pixels[y * WIDTH:(y + 1) * WIDTH] for y in range(HEIGHT))
    return b"".join([
        b"\x89PNG\r\n\x1a\n",
        chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 3, 0, 0, 0)),
        chunk(b"PLTE", table), chunk(b"IDAT", zlib.compress(rows, 6)), chunk(b"IEND", b""),
    ])


# Running games in Discord

RULES = f"""🌍 **How to play**
Take turns to conquer the world. On your turn, use the buttons and menus under the map, or type:
1. **Place** your new armies: `?risk place brazil 3`, or leave out the number to place them all
2. **Attack** as often as you like: `?risk attack india from china`, or add a number to choose how many go
3. **Move** armies once between your own territories: `?risk move china to india 4`. This ends your turn
4. Or just finish with `?risk end`

Attackers roll up to 3 dice and defenders up to 2. The highest dice are compared, and defenders win ties. An attack keeps going until it wins or you're outnumbered, but if you gave a number, they fight to the death. Whoever survives moves in.

You get an army for every 3 territories (at least 3), plus a bonus for holding a whole continent. Taking a territory earns a card, and sets of cards buy more armies.

**Anytime:** `?risk` or `?risk map` shows the board, `?risk land` lists your armies and who's next to them, and `?risk cards` shows your cards
**If you need to:** `?risk skip` when someone's been gone {SKIP_MINUTES} minutes, `?risk quit` to let me take over your side, `?risk stop` to end the game
-# Short names work, like `w canada` or `scand`. White dashed lines on the map are sea routes."""

# What people might type -> the command it means
ACTIONS = {
    "": "map", "map": "map", "board": "map", "show": "map", "status": "map",
    "join": "join", "leave": "quit", "quit": "quit", "bot": "bot", "bots": "bot", "start": "start",
    "place": "place", "deploy": "place", "reinforce": "place", "add": "place", "put": "place",
    "attack": "attack", "invade": "attack", "hit": "attack",
    "move": "move", "fortify": "move", "end": "end", "done": "end", "pass": "end",
    "land": "land", "armies": "land", "me": "land", "cards": "cards", "trade": "trade",
    "rules": "rules", "help": "rules", "skip": "skip", "stop": "stop", "cancel": "stop",
}
ON_YOUR_TURN = {"place", "attack", "move", "trade", "end"}


class Risk:
    """Every channel's game, and the ?risk command."""

    def __init__(self, bot, file: Path):
        self.bot = bot
        self.file = file
        self.games: dict[int, Game] = {}  # channel ID -> game
        self.posting: dict[int, asyncio.Lock] = {}  # channel ID -> held while posting a map
        # Games need more commands than the usual limit on witty replies.
        self.limit = limits.Cooldowns.from_cooldown(20, 30, commands.BucketType.user)
        self._load()
        bot.add_dynamic_items(Pick, Do)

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
                self.games[int(channel_id)] = game

    def _save(self) -> None:
        temporary = self.file.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps({str(k): g.to_dict() for k, g in self.games.items()}))
            temporary.replace(self.file)
        except OSError as error:
            log.error("Could not save the games: %s", error)

    async def command(self, message, text: str) -> None:
        """Handle "?risk" and everything that can follow it."""
        channel, author = message.channel, message.author
        allowed = channel.permissions_for(message.guild.me)
        if not allowed.send_messages:
            return
        game = self.games.get(channel.id)
        playing = game is not None and game.number(author.id) is not None
        if (self.limit if playing else self.bot.quip_limit).get_bucket(message).update_rate_limit():
            return
        if not allowed.attach_files:
            await self.bot.say(message, "I need the **Attach Files** permission here to show the map.")
            return
        word, _, rest = text.strip().partition(" ")
        action = ACTIONS.get(word.lower())
        try:
            if action is None:
                raise RiskError(f"I don't know **{clip(word)}**. `?risk rules` lists what you can do.")
            await self._act(message, game, action, rest.strip())
        except RiskError as error:
            await self.bot.say(message, str(error))

    async def _act(self, message, game: Game | None, action: str, rest: str) -> None:
        channel, user = message.channel, message.author
        if action == "rules":
            await self.bot.say(message, RULES)
            return
        if game is None:
            if action not in ("map", "join", "start"):
                raise RiskError("There's no game here. Type `?risk` to start one.")
            game = self.games[channel.id] = Game(new_player(user))
            await self._post_lobby(channel, game)
            return
        who = game.number(user.id)
        if action == "stop":
            if user.id != game.host_id and not channel.permissions_for(user).manage_messages:
                raise RiskError("Only whoever started the game, or a moderator, can stop it.")
            self._close(channel.id)
            await self.bot.say(message, "🌍 Risk stopped. The world stays a mess.")
        elif not game.started:
            await self._lobby_action(message, game, who, action, rest)
        elif action == "map":
            await self.show(channel, game)
        elif action in ("join", "bot", "start"):
            raise RiskError("The game's already going. Wait for the next one.")
        elif who is None or game.players[who].is_bot:
            raise RiskError("You're not in this game.")
        elif action == "land" and not game.players[who].out:
            await self.bot.say(message, game.my_land(who))
        elif action == "cards":
            await self.bot.say(message, game.my_cards(who))
        elif action == "quit":
            await self._quit(message, game, who)
        elif game.players[who].out:
            raise RiskError("You've been wiped out. Ghosts don't get armies.")
        elif action == "skip":
            await self._skip(message, game)
        elif action in ON_YOUR_TURN:
            if who != game.turn:
                raise RiskError(f"It's {game.label(game.turn)}'s turn.")
            await self._take_turn(message, game, action, rest)

    async def _take_turn(self, message, game: Game, action: str, rest: str) -> None:
        recap = self.act(game, action, rest)
        await self.show(message.channel, game, recap)

    def act(self, game: Game, action: str, rest: str = "") -> str | None:
        """Do something on the current player's turn. If that ends the turn,
        returns a recap of it, and the next person is up."""
        ended = False
        if action == "place":
            game.last = game.place(rest)
        elif action == "attack":
            game.last, _ = game.attack(rest)
        elif action == "trade":
            if not game.reserve:
                raise RiskError("You can only trade cards before you finish placing. Next turn, then.")
            game.last = game.trade()
        else:
            moved = game.move(rest) if action == "move" else ""
            game.need_placed()
            recap = "\n".join(filter(None, [game.recap(), moved]))
            note = game.end_turn()
            ended = True
        game.moved_at = time.time()
        if ended:
            self._play_bots(game, note)
            return recap
        game.changes += 1
        self._save()
        return game.recap() if game.winner is not None else None

    def _play_bots(self, game: Game, *news: str) -> None:
        """Let the computer players go until it's somebody's turn, then save.
        What they did goes on the board, after any other news."""
        told = [note for note in news if note]
        while game.winner is None and game.current.is_bot:
            if not any(not p.is_bot and not p.out for p in game.players):
                break  # nobody left to play against
            told.append(game.play_bot())
        game.news = "\n".join(told)
        game.changes += 1
        self._save()

    def _lock(self, channel_id: int) -> asyncio.Lock:
        """Keeps maps in order when moves come in quickly."""
        return self.posting.setdefault(channel_id, asyncio.Lock())

    async def show(self, channel, game: Game, recap: str | None = None, press=None, step: tuple = ()) -> None:
        """Show the map after a change. There's only ever one, so:
        - a button press updates it where it is
        - a typed command moves it to the bottom of the chat
        - the end of a turn (when there's a recap) starts a new one, and the
          recap is what's left of the old one"""
        async with self._lock(channel.id):
            if press is not None and recap is None and game.message_id == press.message.id:
                try:
                    await press.edit_original_response(
                        content=self.board_text(game), attachments=[await self._draw(game)],
                        view=TurnButtons(game, step),
                    )
                    return
                except discord.HTTPException as error:
                    log.warning("Could not update the board in #%s: %s", channel, error)
            await self._send_board(channel, game, recap)

    async def _draw(self, game: Game) -> discord.File:
        land = {name: list(held) for name, held in game.land.items()}
        # In another thread, so the rest of the bot isn't held up.
        return discord.File(io.BytesIO(await asyncio.to_thread(picture, land)), "risk.png")

    def is_over(self, game: Game) -> bool:
        return game.winner is not None or not any(not p.is_bot and not p.out for p in game.players)

    def board_text(self, game: Game) -> str:
        """Whose turn it is and what they can do, or how the game ended."""
        top = f"🌍 **RISK** · Round {game.round}\n{game.table()}\n"
        lines = []
        if game.winner is not None:
            champion = game.players[game.winner]
            taunt = "I'd say good game, but it wasn't." if champion.is_bot else "Bow before your new ruler."
            lines.append(f"🏆 {game.label(game.winner)} **rules the world!** {taunt}")
        elif self.is_over(game):
            lines.append("💀 No humans left. The machines will take it from here.")
        else:
            if game.reserve:
                todo = f"place your **{game.reserve}** armies. Pick a territory below, or type `?risk place {self._example(game)}`"
            elif game.targets():
                todo = "attack, move armies once, or end your turn"
            else:
                todo = "you have nothing left to attack with, so move armies once or end your turn"
            lines.append(f"<@{game.current.id}>, it's your turn: {todo}.")
            if game.reserve and game.card_set():
                lines.append(f"🎴 You can trade a set of cards for **{game.set_value()}** more armies.")
            lines.append(f"-# {game.goal()} `?risk rules` explains everything.")
        bottom = "\n".join(lines)
        happened = shorten(game.last or game.news, 1990 - len(top) - len(bottom))
        return "\n".join(filter(None, [top, happened and f"{happened}\n", bottom]))[:2000]

    async def _send_board(self, channel, game: Game, recap: str | None) -> None:
        """Post a new board, and clear up the old one."""
        over = self.is_over(game)
        if over and self.games.get(channel.id) is game:
            self._close(channel.id)
        # Only ping at the start of a turn
        ping = recap is not None and not over
        try:
            sent = await channel.send(
                self.board_text(game), file=await self._draw(game),
                allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=ping),
                **({} if over else {"view": TurnButtons(game)}),
            )
        except discord.HTTPException as error:
            log.warning("Could not show the board in #%s: %s", channel, error)
            return
        old, game.message_id = game.message_id, sent.id
        self._save()
        if not old:
            return
        message = channel.get_partial_message(old)
        try:
            if recap is None:
                await message.delete()
            else:
                await message.edit(attachments=[], view=None, **({"content": recap} if recap else {}))
        except discord.HTTPException as error:
            log.warning("Could not clear the old map in #%s: %s", channel, error)

    @staticmethod
    def _example(game: Game) -> str:
        borders = [t for t in game.owned(game.turn) if game.enemies_near(t)]
        return max(borders, key=lambda t: game.land[t][1]).lower()

    def _close(self, channel_id: int) -> None:
        self.games.pop(channel_id, None)
        self._save()

    async def _quit(self, message, game: Game, who: int) -> None:
        player = game.players[who]
        if player.out:
            raise RiskError("You're already out. There's nothing left to quit.")
        recap = game.recap() if game.turn == who else None
        player.is_bot = True
        text = f"🏳️ {game.label(who)} surrendered, so I'm in charge of their armies now."
        if recap:
            self._play_bots(game, text)
            await self.show(message.channel, game, recap)
            return
        self._save()
        await self.bot.say(message, text)
        if self.is_over(game):
            await self.show(message.channel, game)

    async def _skip(self, message, game: Game) -> None:
        if game.number(message.author.id) == game.turn:
            raise RiskError("It's your own turn. Use `?risk end`.")
        waited = time.time() - game.moved_at
        if waited < SKIP_MINUTES * 60:
            ready = int(game.moved_at + SKIP_MINUTES * 60)
            raise RiskError(f"Give {game.label(game.turn)} a chance. You can skip them <t:{ready}:R>.")
        text = f"⏭️ Skipped {game.label(game.turn)}. I placed their armies for them."
        recap = game.recap()
        game.place_for()
        self._play_bots(game, text, game.end_turn())
        await self.show(message.channel, game, recap)

    # The lobby

    def lobby_text(self, game: Game) -> str:
        people = "\n".join(f"• {p.name}" for p in game.players)
        return (
            f"🌍 **RISK** Started by **{game.players[0].name}**\n{people}\n\n"
            f"Conquer the world with buttons or `?risk` commands. 2 to {MAX_PLAYERS} players, and bots count.\n"
            "**Start** plays until someone holds enough of the map. **Conquest** goes on until one "
            "player is left, which takes a lot longer.\n"
            "-# Prefer typing? `?risk join`, `?risk bot`, `?risk start` and `?risk start conquest`"
        )

    async def _post_lobby(self, channel, game: Game) -> None:
        try:
            sent = await channel.send(
                self.lobby_text(game), view=LobbyButtons(),
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException as error:
            log.warning("Could not open a lobby in #%s: %s", channel, error)
            self._close(channel.id)
            return
        game.message_id = sent.id
        self._save()

    async def _lobby_action(self, message, game: Game, who: int | None, action: str, rest: str) -> None:
        if action not in ("map", "join", "quit", "bot", "start"):
            raise RiskError("The game hasn't started yet. Use `?risk start` once everyone's in.")
        if action == "start":
            self.start(game, message.author.id, rest.lower().startswith(("conq", "long", "full")))
            await self._begin(message.channel, game)
            return
        if action != "map":
            self.change_lobby(game, message.author, action)
        await self._post_lobby(message.channel, game)

    def change_lobby(self, game: Game, user, action: str) -> None:
        """Handle joining, leaving and adding bots, from commands and buttons."""
        who = game.number(user.id)
        if action in ("join", "bot") and len(game.players) >= MAX_PLAYERS:
            raise RiskError("The game is full.")
        if action == "join":
            if who is not None:
                raise RiskError("You're already in.")
            game.players.append(new_player(user))
        elif action == "quit":
            if who is None:
                raise RiskError("You're not in this game.")
            if user.id == game.host_id:
                raise RiskError("You started it. Use `?risk stop` to cancel the game.")
            game.players.pop(who)
        else:
            if user.id != game.host_id:
                raise RiskError("Only the person who started the game can do that.")
            used = {p.name for p in game.players if p.is_bot}
            i = next(i for i, name in enumerate(BOT_NAMES) if name not in used)
            game.players.append(Player(-1 - i, BOT_NAMES[i], is_bot=True))
        self._save()

    def start(self, game: Game, user_id: int, conquest: bool) -> None:
        if user_id != game.host_id:
            raise RiskError("Only the person who started the game can do that.")
        game.conquest = conquest
        game.begin()

    async def _begin(self, channel, game: Game) -> None:
        self._play_bots(game)
        await self.show(channel, game, "")


def new_player(user) -> Player:
    return Player(user.id, discord.utils.escape_markdown(user.display_name))


# Buttons. Their custom_ids let them keep working after a restart.


async def whisper(interaction: discord.Interaction, text: str) -> None:
    """Answer a button press so that only that person sees it."""
    await interaction.response.send_message(text[:2000], ephemeral=True)


class Buttons(discord.ui.View):
    """Finds the channel's game, and turns away buttons from old messages."""

    def __init__(self):
        super().__init__(timeout=None)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        game = interaction.client.risk.games.get(interaction.channel_id)
        if game is None or game.message_id != interaction.message.id:
            await whisper(interaction, "That one's out of date. Type `?risk` for the latest.")
            return False
        return True

    async def on_error(self, interaction: discord.Interaction, error: Exception, item) -> None:
        if isinstance(error, RiskError):
            await whisper(interaction, str(error))
        else:
            await super().on_error(interaction, error, item)


def game_of(interaction: discord.Interaction) -> Game:
    return interaction.client.risk.games[interaction.channel_id]


class LobbyButtons(Buttons):
    async def _change(self, interaction: discord.Interaction, action: str) -> None:
        risk, game = interaction.client.risk, game_of(interaction)
        risk.change_lobby(game, interaction.user, action)
        await interaction.response.edit_message(content=risk.lobby_text(game))

    async def _start(self, interaction: discord.Interaction, conquest: bool) -> None:
        risk, game = interaction.client.risk, game_of(interaction)
        risk.start(game, interaction.user.id, conquest)
        game.message_id = 0  # these buttons are finished with
        await interaction.response.edit_message(view=None)
        await risk._begin(interaction.channel, game)

    @discord.ui.button(label="Join", style=discord.ButtonStyle.success, custom_id="redwood:risk:join")
    async def join(self, interaction: discord.Interaction, _) -> None:
        await self._change(interaction, "join")

    @discord.ui.button(label="Leave", style=discord.ButtonStyle.secondary, custom_id="redwood:risk:leave")
    async def leave(self, interaction: discord.Interaction, _) -> None:
        await self._change(interaction, "quit")

    @discord.ui.button(label="Add a bot", emoji="🌲", style=discord.ButtonStyle.secondary, custom_id="redwood:risk:bot")
    async def add_bot(self, interaction: discord.Interaction, _) -> None:
        await self._change(interaction, "bot")

    @discord.ui.button(label="Start", style=discord.ButtonStyle.primary, custom_id="redwood:risk:start")
    async def begin(self, interaction: discord.Interaction, _) -> None:
        await self._start(interaction, False)

    @discord.ui.button(label="Conquest", style=discord.ButtonStyle.primary, custom_id="redwood:risk:conquest")
    async def conquest(self, interaction: discord.Interaction, _) -> None:
        await self._start(interaction, True)


PICKS = 25  # the most a Discord menu can hold
PLACES = list(TERRITORIES)  # buttons know territories by their number here


def spot(name: str) -> int:
    return PLACES.index(name)


async def press(interaction: discord.Interaction, version: int, action: str = "", rest: str = "",
                step: tuple = (), then=None) -> None:
    """Handle a press of the buttons on the board. Does `action` if there is
    one, then shows `step`, or whatever then(game) returns."""
    risk = interaction.client.risk
    # Discord allows 3 seconds, and the map might be waiting for another one.
    await interaction.response.defer()
    try:
        game = risk.games.get(interaction.channel_id)
        if game is None or game.message_id != interaction.message.id:
            raise RiskError("That one's out of date. Type `?risk` for the latest.")
        if interaction.user.id != game.current.id:
            raise RiskError(f"It's {game.label(game.turn)}'s turn.")
        if game.changes != version:  # pressed twice, or before the board caught up
            return
        if action:
            recap = risk.act(game, action, rest)
            await risk.show(interaction.channel, game, recap, interaction, then(game) if then and recap is None else ())
            return
        async with risk._lock(interaction.channel_id):
            if game.changes == version and game.message_id == interaction.message.id:
                await interaction.edit_original_response(view=TurnButtons(game, step))
    except RiskError as error:
        await interaction.followup.send(str(error)[:2000], ephemeral=True)
    except discord.HTTPException as error:
        log.warning("Could not answer a button in #%s: %s", interaction.channel, error)


class Pick(discord.ui.DynamicItem[discord.ui.Select],
           template=r"redwood:risk:pick:(?P<version>\d+):(?P<kind>place|attack|from|to)(?P<extra>\d*)"):
    """A menu of territories. Choosing one shows the buttons for it."""

    def __init__(self, version: int, kind: str, extra: str = "", hint: str = "", options=None, row: int = 0):
        self.version, self.kind, self.extra = version, kind, extra
        super().__init__(discord.ui.Select(
            custom_id=f"redwood:risk:pick:{version}:{kind}{extra}", placeholder=hint or None,
            options=options or [discord.SelectOption(label="-")], row=row,
        ))

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["version"]), match["kind"], match["extra"])

    async def callback(self, interaction: discord.Interaction) -> None:
        chosen = int(interaction.data["values"][0])
        step = (self.kind, int(self.extra), chosen) if self.extra else (self.kind, chosen)
        await press(interaction, self.version, step=step)


class Do(discord.ui.DynamicItem[discord.ui.Button],
         template=r"redwood:risk:do:(?P<version>\d+):(?P<action>[a-z]+):(?P<numbers>[\d-]*)"):
    """A button that does something on your turn."""

    def __init__(self, version: int, action: str, *numbers: int, label: str = "-", emoji=None,
                 style=discord.ButtonStyle.secondary, row: int | None = None):
        self.version, self.action, self.numbers = version, action, numbers
        super().__init__(discord.ui.Button(
            label=label, emoji=emoji, style=style, row=row,
            custom_id=f"redwood:risk:do:{version}:{action}:{'-'.join(map(str, numbers))}",
        ))

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["version"]), match["action"], *map(int, filter(None, match["numbers"].split("-"))))

    async def callback(self, interaction: discord.Interaction) -> None:
        rest, then, numbers = "", None, self.numbers
        if self.action in ("moving", "back"):
            await press(interaction, self.version, step=("moving",) if self.action == "moving" else ())
            return
        if self.action == "place":
            where, count = numbers
            rest = f"{PLACES[where]} {count}"
            then = lambda game: ("place", where) if game.reserve else ()
        elif self.action == "attack":
            source, target, count = numbers
            # No number means retreat once outnumbered
            rest = f"{PLACES[target]} from {PLACES[source]}" + (f" {count}" if count else "")
            then = lambda game: ("attack", target) if game.land[PLACES[target]][0] != game.turn else ()
        elif self.action == "move":
            source, target, count = numbers
            rest = f"{PLACES[source]} to {PLACES[target]} {count}"
        await press(interaction, self.version, self.action, rest, then=then)


def amounts(most: int) -> list[int]:
    return sorted({1, max(1, most // 2), most})


class TurnButtons(Buttons):
    """Everything under the map. `step` is what the player has picked so far:
    ("place", where), ("attack", target), ("moving",), ("from", source) or
    ("to", source, target)."""

    def __init__(self, game: Game | None = None, step: tuple = ()):
        super().__init__()
        if game is None:  # only used to keep the bottom row working after a restart
            return
        kind, picked = (step[0], step[1:]) if step else ("", ())
        if game.reserve:
            self._placing(game, *(picked if kind == "place" else ()))
        elif kind in ("moving", "from", "to"):
            self._moving(game, *picked)
        else:
            self._attacking(game, *(picked if kind == "attack" else ()))

    def _menu(self, game: Game, kind: str, hint: str, names: list[str], about, chosen=None, extra="", row=0) -> None:
        if len(names) > PICKS:
            hint += " (type for the rest)"
            if chosen is not None and PLACES[chosen] not in names[:PICKS]:
                names = [PLACES[chosen], *names]
        self.add_item(Pick(game.changes, kind, extra, hint, [
            discord.SelectOption(
                label=f"{name} ({game.land[name][1]})", value=str(spot(name)),
                description=shorten(about(name), 100), default=spot(name) == chosen,
            ) for name in names[:PICKS]
        ], row))

    def _placing(self, game: Game, where: int | None = None) -> None:
        def about(name: str) -> str:
            near = game.enemies_near(name)
            return "Next to " + ", ".join(f"{t} ({game.land[t][1]})" for t in near) if near else "Safe"

        self._menu(game, "place", "Place armies in…", game.borders_first(game.owned(game.turn)), about, where)
        if where is not None:
            for count in amounts(game.reserve):
                label = f"Place all {count}" if count == game.reserve else f"Place {count}"
                self.add_item(Do(game.changes, "place", where, count, label=label,
                                 style=discord.ButtonStyle.success, row=1))
        if game.card_set():
            self.add_item(Do(game.changes, "trade", label=f"Trade cards for {game.set_value()} armies",
                             emoji="🎴", style=discord.ButtonStyle.primary, row=3))

    def _attacking(self, game: Game, target: int | None = None) -> None:
        def about(name: str) -> str:
            return f"{game.players[game.land[name][0]].name}. From " + ", ".join(
                f"{t} ({game.land[t][1]})" for t in game.attackers(name))

        if targets := game.targets():
            if target is not None and PLACES[target] not in targets:
                target = None
            self._menu(game, "attack", "Attack…", targets, about, target)
        if target is not None:
            defending = game.land[PLACES[target]][1]
            for source in game.attackers(PLACES[target])[:5]:
                spare = game.land[source][1] - 1
                risky = spare < defending
                self.add_item(Do(
                    game.changes, "attack", spot(source), target, spare if risky else 0,
                    label=f"{source}: {spare} v {defending}" + (" (outnumbered)" if risky else ""),
                    emoji="⚔️", style=discord.ButtonStyle.secondary if risky else discord.ButtonStyle.danger, row=1,
                ))
        if game.movable():
            self.add_item(Do(game.changes, "moving", label="Move armies", emoji="🚚", row=3))
        self.add_item(Do(game.changes, "end", label="End turn", emoji="✅", style=discord.ButtonStyle.primary, row=3))

    def _moving(self, game: Game, source: int | None = None, target: int | None = None) -> None:
        self._menu(game, "from", "Move armies from…", game.movable(), lambda t: "On the border" if game.enemies_near(t) else "Safe", source)
        if source is not None:
            def about(name: str) -> str:
                near = game.enemies_near(name)
                return "Next to " + ", ".join(f"{t} ({game.land[t][1]})" for t in near) if near else "Safe"

            self._menu(game, "to", "…to (this ends your turn)", game.borders_first(game.reachable(PLACES[source])),
                       about, target, extra=str(source), row=1)
        if target is not None:
            for count in amounts(game.land[PLACES[source]][1] - 1):
                self.add_item(Do(game.changes, "move", source, target, count, label=f"Move {count} and end turn",
                                 style=discord.ButtonStyle.success, row=2))
        self.add_item(Do(game.changes, "back", label="Back", row=3))

    @discord.ui.button(label="My land", emoji="🪖", style=discord.ButtonStyle.secondary, custom_id="redwood:risk:land", row=4)
    async def land(self, interaction: discord.Interaction, _) -> None:
        game = game_of(interaction)
        who = game.number(interaction.user.id)
        if who is None or not game.owned(who):
            raise RiskError("You don't have any land in this game.")
        await whisper(interaction, game.my_land(who))

    @discord.ui.button(label="My cards", emoji="🎴", style=discord.ButtonStyle.secondary, custom_id="redwood:risk:cards", row=4)
    async def cards(self, interaction: discord.Interaction, _) -> None:
        game = game_of(interaction)
        who = game.number(interaction.user.id)
        if who is None:
            raise RiskError("You're not in this game.")
        await whisper(interaction, game.my_cards(who))

    @discord.ui.button(label="How to play", emoji="❔", style=discord.ButtonStyle.secondary, custom_id="redwood:risk:rules", row=4)
    async def rules(self, interaction: discord.Interaction, _) -> None:
        await whisper(interaction, RULES)
