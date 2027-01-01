# SPDX-License-Identifier: BSD-2-Clause
"""Hidden fleets for ?battleship. The empty boards are in battleship_board.py.

Game holds the rules and knows nothing about Discord. Battleship runs one game
per channel, and saves them after every move so they survive a restart. Only
picture(game, viewer) decides who sees which ships.
"""

import asyncio
import base64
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
from battleship_board import CELL, CORNERS, HEIGHT, PALETTE, PIXELS, WATER, WIDTH

log = logging.getLogger("redwood.battleship")

SIZE = 10
ROWS = "ABCDEFGHIJ"
SHIPS = {"Carrier": 5, "Battleship": 4, "Cruiser": 3, "Submarine": 3, "Destroyer": 2}
COLORS = ["🔴", "🔵"]
SKIP_MINUTES = 10  # how long before the other player can hurry things along
KEEP_DAYS = 14  # forget games nobody has touched for this long


class BattleshipError(Exception):
    """Something that isn't allowed. The text is safe to show in chat."""


class Player:
    def __init__(
        self, id: int, name: str, is_bot: bool = False, ready: bool = False,
        fleet: dict[str, list[int]] | None = None, shots: list[int] | None = None,
        aim: list[int | None] | None = None, moving: str = "Carrier",
    ):
        self.id = id
        self.name = name
        self.is_bot = is_bot
        self.ready = ready or is_bot
        self.fleet = fleet or random_fleet()  # ship -> its squares, 0 to 99
        self.shots = shots or []  # squares the other player has fired at
        self.aim = aim or [None, None]  # the row and column picked in the menus
        self.moving = moving  # the ship picked in the placing menu

    def sunk(self, ship: str) -> bool:
        return all(square in self.shots for square in self.fleet[ship])

    def ship_at(self, square: int) -> str | None:
        return next((ship for ship, squares in self.fleet.items() if square in squares), None)

    def beaten(self) -> bool:
        return all(self.sunk(ship) for ship in self.fleet)


# Squares and ships


def name_of(square: int) -> str:
    return f"{ROWS[square // SIZE]}{square % SIZE + 1}"


def parse_square(text: str) -> int:
    """Read "b7", "B-7" or "7b"."""
    tidy = re.sub(r"[\s,\-]", "", text.lower())
    match = re.fullmatch(r"([a-z])(\d{1,2})", tidy) or re.fullmatch(r"(\d{1,2})([a-z])", tidy)
    if match:
        letter, number = sorted(match.groups(), key=str.isdigit)
        if letter.upper() in ROWS and 1 <= int(number) <= SIZE:
            return ROWS.index(letter.upper()) * SIZE + int(number) - 1
    raise BattleshipError("Give me a square from **A1** to **J10**, like `b7`.")


def squares_from(start: int, length: int, down: bool) -> list[int] | None:
    """The squares a ship would cover, or None if it hangs off the edge."""
    along = start // SIZE if down else start % SIZE
    if along + length > SIZE:
        return None
    return [start + i * (SIZE if down else 1) for i in range(length)]


# Every way each length of ship can lie, for the computer player
@cache
def layouts(length: int) -> list[list[int]]:
    ways = (squares_from(start, length, down) for start in range(SIZE * SIZE) for down in (False, True))
    return [squares for squares in ways if squares]


def random_fleet() -> dict[str, list[int]]:
    fleet: dict[str, list[int]] = {}
    for ship, length in SHIPS.items():
        taken = {square for squares in fleet.values() for square in squares}
        fleet[ship] = random.choice([way for way in layouts(length) if not taken.intersection(way)])
    return fleet


def parse_fleet(orders: dict[str, str]) -> dict[str, list[int]]:
    """Read where someone wants their ships: "b3 across" or "b3 down"."""
    fleet: dict[str, list[int]] = {}
    for ship, order in orders.items():
        match = re.fullmatch(r"\s*(.+?)\s*\b(across|right|a|r|down|d)\s*", order.lower())
        if not match:
            raise BattleshipError(f"**{ship}**: say where it starts and which way it goes, like `b3 across` or `b3 down`.")
        try:
            start = parse_square(match[1])
        except BattleshipError as error:
            raise BattleshipError(f"**{ship}**: {error}")
        squares = squares_from(start, SHIPS[ship], match[2].startswith("d"))
        if squares is None:
            raise BattleshipError(f"**{ship}**: it's {SHIPS[ship]} long, so it doesn't fit there.")
        for other, taken in fleet.items():
            if set(taken) & set(squares):
                raise BattleshipError(f"**{ship}**: that runs into your {other}.")
        fleet[ship] = squares
    return fleet


WAYS = {"left": (0, -1), "up": (-1, 0), "down": (1, 0), "right": (0, 1)}  # rows and columns


def lie(squares: list[int]) -> tuple[int, bool]:
    """Where a ship starts, and whether it points down."""
    return squares[0], squares[1] - squares[0] == SIZE


def describe(squares: list[int]) -> str:
    """The opposite of parse_fleet, for one ship."""
    start, down = lie(squares)
    return f"{name_of(start)} {'down' if down else 'across'}"


# The rules


class Game:
    def __init__(self, players: list[Player]):
        self.id = random.getrandbits(32)  # so "are you sure?" can't end a later game
        self.players = players
        self.fighting = False  # False while people place their ships
        self.turn = 0  # player number
        self.winner: int | None = None
        self.moved_at = time.time()
        self.message_id = 0  # the newest board, whose buttons work
        self.news: list[str] = []  # what's happened since it was last shown

    # Saving

    def to_dict(self) -> dict:
        return {**vars(self), "players": [vars(player) for player in self.players]}

    @classmethod
    def from_dict(cls, data: dict) -> "Game":
        game = cls([])
        data = {"id": game.id, **data}  # games saved before there were ids
        if set(data) != set(vars(game)):
            raise ValueError("not a saved game")
        vars(game).update(data)
        game.players = [Player(**player) for player in data["players"]]
        return game

    def number(self, user_id: int) -> int | None:
        return next((i for i, p in enumerate(self.players) if p.id == user_id), None)

    def label(self, who: int) -> str:
        return f"{COLORS[who]} **{self.players[who].name}**"

    # Playing

    def _placing(self, who: int) -> Player:
        if self.fighting:
            raise BattleshipError("The battle's started, so your ships are staying where they are.")
        if self.players[who].ready:
            raise BattleshipError("You said you were ready, so your fleet is locked in.")
        return self.players[who]

    def shuffle(self, who: int) -> None:
        self._placing(who).fleet = random_fleet()

    def arrange(self, who: int, orders: dict[str, str]) -> None:
        self._placing(who).fleet = parse_fleet(orders)

    def spot_for(self, who: int, start: int, down: bool) -> list[int] | None:
        """Where the ship being moved would lie, or None if it doesn't fit."""
        player = self.players[who]
        squares = squares_from(start, SHIPS[player.moving], down)
        others = {square for ship, taken in player.fleet.items() if ship != player.moving for square in taken}
        return None if squares is None or others.intersection(squares) else squares

    def nudged(self, who: int, way: str) -> list[int] | None:
        """The next place the ship fits in that direction, hopping over others."""
        start, down = lie(self.players[who].fleet[self.players[who].moving])
        row, column = divmod(start, SIZE)
        rows, columns = WAYS[way]
        while 0 <= (row := row + rows) < SIZE and 0 <= (column := column + columns) < SIZE:
            if squares := self.spot_for(who, row * SIZE + column, down):
                return squares
        return None

    def turned(self, who: int) -> list[int] | None:
        """The ship facing the other way, as near as it fits."""
        start, down = lie(self.players[who].fleet[self.players[who].moving])
        return self._nearest(who, start, not down, range(SIZE * SIZE))

    def in_row(self, who: int, row: int) -> list[int] | None:
        """The ship starting in that row, as near its column as it fits."""
        start, down = lie(self.players[who].fleet[self.players[who].moving])
        return self._nearest(who, start, down, range(row * SIZE, (row + 1) * SIZE))

    def in_column(self, who: int, column: int) -> list[int] | None:
        """The ship starting in that column, in the row it's in now."""
        start, down = lie(self.players[who].fleet[self.players[who].moving])
        return self.spot_for(who, start // SIZE * SIZE + column, down)

    def _nearest(self, who: int, start: int, down: bool, choices) -> list[int] | None:
        def distance(squares: list[int]) -> int:
            return abs(squares[0] // SIZE - start // SIZE) + abs(squares[0] % SIZE - start % SIZE)

        return min(filter(None, (self.spot_for(who, i, down) for i in choices)), key=distance, default=None)

    def move_ship(self, who: int, how: str, number: int = 0) -> None:
        """Move the chosen ship, from the buttons and menus."""
        player = self._placing(who)
        if how == "turn":
            squares = self.turned(who)
        elif how in WAYS:
            squares = self.nudged(who, how)
        else:
            squares = self.in_row(who, number) if how == "torow" else self.in_column(who, number)
        if squares is None:
            raise BattleshipError(f"Your {player.moving} doesn't fit there.")
        player.fleet[player.moving] = squares

    def set_ready(self, who: int) -> None:
        self._placing(who).ready = True
        self.moved_at = time.time()
        if all(player.ready for player in self.players):
            self.fighting = True
            self.turn = random.randrange(2)
            self.news.append(f"⚓ Both fleets are ready. {self.label(self.turn)} fires first.")

    def fire(self, who: int, square: int) -> None:
        if not self.fighting:
            raise BattleshipError("The battle hasn't started. Press **My fleet** to get ready.")
        if who != self.turn:
            raise BattleshipError(f"It's {self.label(self.turn)}'s turn.")
        foe = self.players[1 - who]
        if square in foe.shots:
            raise BattleshipError(f"You already fired at **{name_of(square)}**.")
        foe.shots.append(square)
        self.moved_at = time.time()
        ship = foe.ship_at(square)
        if not self.players[who].is_bot:  # a bot's reply goes with the shot before it
            self.news = []
        shot = f"{self.label(who)} fires at **{name_of(square)}**"
        if ship is None:
            self.news.append(f"🌊 {shot}: miss.")
        elif not foe.sunk(ship):
            self.news.append(f"💥 {shot}: **hit!**")
        else:
            self.news.append(f"☠️ {shot}: hit, and the **{ship}** is sunk!")
            if foe.beaten():
                self.winner = who
                return
        self.turn = 1 - who

    def open_columns(self, who: int, row: int) -> list[int]:
        """The columns in that row this player hasn't fired at."""
        shots = self.players[1 - who].shots
        return [column for column in range(SIZE) if row * SIZE + column not in shots]

    def aimed(self, who: int) -> int | None:
        """The square picked in the menus, if both are picked and it's a new one."""
        row, column = self.players[who].aim
        if row is None or column not in self.open_columns(who, row):
            return None
        return row * SIZE + column

    def surrender(self, who: int) -> None:
        self.fighting = True
        self.winner = 1 - who
        self.news = [f"🏳️ {self.label(who)} surrendered."]

    def play_bot(self) -> None:
        """Take the computer player's turn, if it's up."""
        if self.fighting and self.winner is None and self.players[self.turn].is_bot:
            self.fire(self.turn, self.good_shot(self.turn))

    def good_shot(self, who: int) -> int:
        """Pick a square to fire at, using only what that player can see."""
        foe = self.players[1 - who]
        sunk = {ship for ship in foe.fleet if foe.sunk(ship)}
        wrecks = {square for ship in sunk for square in foe.fleet[ship]}
        hits = {square for square in foe.shots if foe.ship_at(square)} - wrecks
        blocked = set(foe.shots) - hits
        # Count the ways each square could hold a ship that's still afloat.
        chances = dict.fromkeys(set(range(SIZE * SIZE)) - set(foe.shots), 0)
        for ship, length in SHIPS.items():
            if ship in sunk:
                continue
            for way in layouts(length):
                if blocked.intersection(way):
                    continue
                known = len(hits.intersection(way))
                for square in way:
                    if square in chances:
                        chances[square] += 50 ** known
        best = max(chances.values())
        # Finish off wounded ships, but be less than perfect at finding new ones.
        enough = best if hits else best * 0.6
        return random.choice([square for square, chance in chances.items() if chance >= enough])

    # Describing the game

    def ships_left(self, who: int) -> str:
        player = self.players[who]
        ships = [f"~~{ship}~~" if player.sunk(ship) else ship for ship in SHIPS]
        return f"{self.label(who)}: {', '.join(ships)}"

    def text(self) -> str:
        lines = ["🚢 **BATTLESHIP**"]
        if not self.fighting:
            for who, player in enumerate(self.players):
                state = "ready ✅" if player.ready else "placing ships…"
                lines.append(f"{self.label(who)}: {state}")
            waiting = [f"<@{p.id}>" for p in self.players if not p.ready]
            lines += [
                "",
                f"{' '.join(waiting)} press **My fleet** to see your ships and move them around, then "
                "**I'm ready**. Only you can see them.",
            ]
            return "\n".join(lines)
        lines += [self.ships_left(0), self.ships_left(1), "", *self.news]
        if self.winner is not None:
            shots = len(self.players[1 - self.winner].shots)
            champion = self.players[self.winner]
            taunt = "The sea is mine." if champion.is_bot else "The rest is at the bottom of the sea."
            lines.append(f"\n🏆 {self.label(self.winner)} **wins** with {shots} shots! {taunt}")
        else:
            lines.append(
                f"\n<@{self.players[self.turn].id}>, your shot at {COLORS[1 - self.turn]} waters: "
                "pick a row and a column below, then **Fire**, or type `?battleship b7`"
            )
        return "\n".join(lines)


# The picture

HULL, HULL_EDGE = (120, 128, 138), (58, 64, 74)
CHOSEN, CHOSEN_EDGE = (242, 190, 66), (128, 84, 16)  # the ship being moved
WRECK, WRECK_EDGE = (66, 58, 60), (34, 28, 30)
FLAME, CORE, SPLASH = (220, 52, 40), (255, 204, 72), (246, 250, 252)


@cache
def _board() -> bytes:
    return zlib.decompress(base64.b85decode(PIXELS))


@cache
def tile(part: str, state: str, mark: str) -> tuple[tuple[int, int, int], ...]:
    """One square's pixels. `part` is which bit of a ship is in it, if any:
    "left", "middle" or "right", or "top", "center" or "bottom" when it's
    pointing down. `state` is "", "sunk" or "chosen". `mark` is "", "hit" or "miss"."""
    size = CELL - 1
    middle = size / 2

    def in_hull(x: float, y: float, half: float) -> bool:
        # Turn every part to face left, so only one shape needs describing
        if part in ("top", "center", "bottom"):
            x, y = y, x
        if part in ("right", "bottom"):
            x = size - x
        across = abs(y - middle)
        if part in ("middle", "center") or x >= middle:
            return across <= half
        return ((x - middle) / (half + 3)) ** 2 + (across / half) ** 2 <= 1

    def in_disc(x: float, y: float, radius: float) -> bool:
        return (x - middle) ** 2 + (y - middle) ** 2 <= radius * radius

    layers = []
    fill, edge = {"sunk": (WRECK, WRECK_EDGE), "chosen": (CHOSEN, CHOSEN_EDGE)}.get(state, (HULL, HULL_EDGE))
    if part:
        layers += [
            (lambda x, y: in_hull(x, y, 15), edge),
            (lambda x, y: in_hull(x, y, 12.5), fill),
        ]
        if not mark:
            layers.append((lambda x, y: in_disc(x, y, 5), edge))
    if mark == "hit":
        layers += [(lambda x, y: in_disc(x, y, 11), FLAME), (lambda x, y: in_disc(x, y, 5), CORE)]
    elif mark == "miss":
        layers.append((lambda x, y: in_disc(x, y, 6), SPLASH))

    # Smooth the edges by checking each pixel in 9 places
    points = [(i + 0.5) / 3 for i in range(3)]
    pixels = []
    for y in range(size):
        for x in range(size):
            color = WATER
            for shape, paint in layers:
                cover = sum(shape(x + dx, y + dy) for dx in points for dy in points)
                if cover:
                    amount = round(cover / 3) / 3
                    color = tuple(round(a + (b - a) * amount) for a, b in zip(color, paint))
            pixels.append(color)
    return tuple(pixels)


def picture(game: Game, viewer: int | None = None, placing: bool = False) -> bytes:
    """Draw both boards as a PNG. Ships only show if they're sunk, if they're
    the viewer's own, or once the game is over. `placing` draws only the
    viewer's half, with the ship they're moving picked out."""
    pixels = bytearray(_board())
    table = bytearray(bytes.fromhex(PALETTE))
    known: dict[tuple, int] = {}
    size = CELL - 1
    for who, player in enumerate(game.players):
        left, top = CORNERS[who]
        squares = {square: ("", "", "miss") for square in player.shots}
        for ship, spots in player.fleet.items():
            sunk = player.sunk(ship)
            visible = sunk or viewer == who or game.winner is not None
            down = spots[1] - spots[0] == SIZE
            for i, square in enumerate(spots):
                mark = "hit" if square in player.shots else ""
                if visible:
                    end = 0 if i == 0 else 2 if i == len(spots) - 1 else 1
                    part = (("top", "center", "bottom") if down else ("left", "middle", "right"))[end]
                    chosen = placing and viewer == who and ship == player.moving
                    squares[square] = (part, "sunk" if sunk else "chosen" if chosen else "", mark)
                elif mark:
                    squares[square] = ("", "", mark)
        for square, look in squares.items():
            row, column = divmod(square, SIZE)
            start = (top + row * CELL + 1) * WIDTH + left + column * CELL + 1
            shades = bytearray()
            for color in tile(*look):
                if color not in known:
                    known[color] = len(table) // 3
                    table += bytes(color)
                shades.append(known[color])
            for y in range(size):
                pixels[start + y * WIDTH:start + y * WIDTH + size] = shades[y * size:(y + 1) * size]

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    width = WIDTH // 2 if placing else WIDTH
    edge = width if placing and viewer == 1 else 0
    rows = b"".join(b"\0" + pixels[y * WIDTH + edge:y * WIDTH + edge + width] for y in range(HEIGHT))
    return b"".join([
        b"\x89PNG\r\n\x1a\n", chunk(b"IHDR", struct.pack(">IIBBBBB", width, HEIGHT, 8, 3, 0, 0, 0)),
        chunk(b"PLTE", bytes(table)), chunk(b"IDAT", zlib.compress(rows, 6)), chunk(b"IEND", b""),
    ])


async def draw(game: Game, viewer: int | None = None, placing: bool = False) -> discord.File:
    frozen = Game.from_dict(json.loads(json.dumps(game.to_dict())))
    # In another thread, so the rest of the bot isn't held up.
    return discord.File(io.BytesIO(await asyncio.to_thread(picture, frozen, viewer, placing)), "battleship.png")


# Running games in Discord

RULES = f"""🚢 **How to play**
Sink the other fleet before they sink yours. Everyone has five ships: {', '.join(f'{ship} ({n})' for ship, n in SHIPS.items())}.

1. Press **My fleet** to see your ships. Keep them, shuffle them, or pick a ship and move it with the menus and arrows, then press **I'm ready**
2. Take turns to fire one shot. Pick a row and a column and press **Fire**, press **Random shot**, or type `?battleship b7`
3. 💥 is a hit and 🌊 is a miss. I'll say when a ship is sunk

`?battleship @someone` challenges a person, and `?battleship` on its own plays me, or brings back the board
**Skip them** or `?battleship skip`: when they've been gone {SKIP_MINUTES} minutes, I'll take their turn
**Surrender** or `?battleship quit`: give up · `?battleship stop`: call it off, and nobody wins
-# Your ships only ever show in messages that you alone can see, until the game is over."""

PEOPLE_ONLY = discord.AllowedMentions(everyone=False, roles=False, users=True)


class Battleship:
    """Every channel's game, and the ?battleship command."""

    def __init__(self, bot, file: Path):
        self.bot = bot
        self.file = file
        self.games: dict[int, Game] = {}  # channel ID -> game
        self.posting: dict[int, asyncio.Lock] = {}  # channel ID -> held while showing something
        # Games need more commands than the usual limit on witty replies.
        self.limit = limits.Cooldowns.from_cooldown(20, 30, commands.BucketType.user)
        self._load()
        bot.add_dynamic_items(Press)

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

    async def command(self, message, text: str, target) -> None:
        """Handle "?battleship" and everything that can follow it. `target` is
        whoever was mentioned, if anyone."""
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
        try:
            await self._act(message, game, text.strip(), target)
        except BattleshipError as error:
            await self.bot.say(message, str(error))

    async def _act(self, message, game: Game | None, text: str, target) -> None:
        channel, user = message.channel, message.author
        word = text.lower()
        if word in ("rules", "help"):
            await self.bot.say(message, RULES)
            return
        if game is None:
            if text and target is None:
                raise BattleshipError(
                    "There's no game here. Type `?battleship` to play me, or `?battleship @someone`."
                )
            await self._start(message, target)
            return
        if target is not None:
            raise BattleshipError("There's already a game here. Finish it or `?battleship stop`.")
        if not text:
            await self.show(channel, game)
            return
        who = game.number(user.id)
        if word in ("stop", "cancel"):
            if who is None and not channel.permissions_for(user).manage_messages:
                raise BattleshipError("Only the players, or a moderator, can stop it.")
            await self._call_off(channel, game, user)
            return
        if who is None:
            raise BattleshipError("You're not in this battle.")
        if word in ("quit", "surrender"):
            game.surrender(who)
        elif word == "skip":
            self._skip(game, who)
        elif word == "ready":
            game.set_ready(who)
        elif word in ("place", "fleet", "ships", "shuffle"):
            raise BattleshipError("Use the **My fleet** button under the board, so nobody else sees.")
        else:
            game.fire(who, parse_square(re.sub(r"^(?:fire|shoot|hit|attack)\s+(?:at\s+)?", "", word)))
        game.play_bot()
        await self.show(channel, game)

    async def _start(self, message, target) -> None:
        await self._begin(message.channel, message.author, target or self.bot.user)

    async def _begin(self, channel, user, target) -> None:
        """Start a game between two people, or one person and the bot."""
        opponent = self._opponent(user, target)
        captain = Player(user.id, discord.utils.escape_markdown(user.display_name))
        game = self.games[channel.id] = Game([captain, opponent])
        await self.show(channel, game)

    def _opponent(self, user, target) -> Player:
        if target.id == user.id:
            raise BattleshipError("You can't fight yourself. Type `?battleship` to play me.")
        if target.id == self.bot.user.id:
            return Player(target.id, "Redwood", is_bot=True)
        if target.bot:
            raise BattleshipError("That bot gets seasick. I don't, though: `?battleship`")
        return Player(target.id, discord.utils.escape_markdown(target.display_name))

    @staticmethod
    def _skip(game: Game, who: int) -> None:
        late = game.turn if game.fighting else 1 - who
        if late == who or game.players[late].ready and not game.fighting:
            raise BattleshipError("It's you we're waiting for.")
        if time.time() - game.moved_at < SKIP_MINUTES * 60:
            ready = int(game.moved_at + SKIP_MINUTES * 60)
            raise BattleshipError(f"Give {game.label(late)} a chance. You can skip them <t:{ready}:R>.")
        if game.fighting:
            game.fire(late, game.good_shot(late))
        else:
            game.set_ready(late)
        game.news.insert(0, f"⏭️ I took over for {game.label(late)} this once.")

    def _lock(self, channel_id: int) -> asyncio.Lock:
        """Keeps updates in order when buttons are pressed quickly."""
        return self.posting.setdefault(channel_id, asyncio.Lock())

    async def show(self, channel, game: Game, in_place: bool = False) -> None:
        """Show the board. This updates the one that's there if `in_place`, and
        otherwise posts it again and clears up the old one."""
        async with self._lock(channel.id):
            if self.games.get(channel.id) is not game:
                return  # it ended while this was waiting
            over = game.winner is not None
            if over:
                self.games.pop(channel.id)
            self._save()
            content, old = game.text()[:2000], game.message_id
            file = await draw(game)
            if in_place and old:
                try:
                    await channel.get_partial_message(old).edit(
                        content=content, attachments=[file], view=board_controls(game), allowed_mentions=PEOPLE_ONLY
                    )
                    return
                except discord.HTTPException as error:
                    log.warning("Could not update the board in #%s: %s", channel, error)
                    file = await draw(game)  # the first one's been read
            try:
                sent = await channel.send(
                    content, file=file, allowed_mentions=PEOPLE_ONLY, view=board_controls(game)
                )
            except discord.HTTPException as error:
                log.warning("Could not show the board in #%s: %s", channel, error)
                return
            game.message_id = sent.id
            if not over:
                self._save()
            if old:
                try:
                    await channel.get_partial_message(old).delete()
                except discord.HTTPException:
                    pass  # somebody beat us to it

    async def _call_off(self, channel, game: Game, user) -> None:
        """End the game with no winner, and say so in place of the board."""
        async with self._lock(channel.id):
            if self.games.get(channel.id) is not game:
                raise BattleshipError("That battle's already over.")
            self._close(channel.id)
            name = discord.utils.escape_markdown(user.display_name)
            text = f"🚢 **{name}** called off the battle. Everyone go home."
            try:
                await channel.send(text, allowed_mentions=discord.AllowedMentions.none())
                await channel.get_partial_message(game.message_id).delete()
            except discord.HTTPException as error:
                log.warning("Could not clear the board in #%s: %s", channel, error)

    def _close(self, channel_id: int) -> None:
        self.games.pop(channel_id, None)
        self._save()

    # Buttons

    async def press(self, interaction: discord.Interaction, name: str, extra: str, values: list) -> None:
        """Handle any button or menu. `extra` is what came after its name in
        its custom_id, and `values` is what was picked, if it's a menu."""
        try:
            await self._pressed(interaction, name, extra, values)
        except BattleshipError as error:
            if interaction.response.is_done():
                await interaction.followup.send(str(error), ephemeral=True)
            else:
                await interaction.response.send_message(str(error), ephemeral=True)

    def _game(self, interaction: discord.Interaction) -> Game:
        """The game a button belongs to."""
        game = self.games.get(interaction.channel_id)
        message = interaction.message
        if game is None or not (message.flags.ephemeral or message.id == game.message_id):
            raise BattleshipError("That one's out of date. Type `?battleship` for the latest.")
        return game

    def _find(self, interaction: discord.Interaction) -> tuple[Game, int]:
        """The game a button belongs to, and who pressed it."""
        game = self._game(interaction)
        who = game.number(interaction.user.id)
        if who is None:
            raise BattleshipError("You're not in this battle.")
        return game, who

    async def _pressed(self, interaction: discord.Interaction, name: str, extra: str, values: list) -> None:
        response, channel = interaction.response, interaction.channel
        if name == "rules":
            await response.send_message(RULES, ephemeral=True)
            return
        if name == "again":
            await self._rematch(interaction, [int(player) for player in extra.split(":")])
            return
        if name == "stay":
            await response.edit_message(content="⚓ The battle goes on.", view=None)
            return
        if name in ("quit", "stop"):  # moderators can call off other people's games
            game = self._game(interaction)
            who = game.number(interaction.user.id)
            if who is None and not interaction.permissions.manage_messages:
                raise BattleshipError("Only the players, or a moderator, can stop it.")
            if name == "quit":
                await response.send_message(ephemeral=True, **are_you_sure(game, who))
                return
            self._same_game(game, extra)
            await response.edit_message(content="🚢 Called off.", view=None)
            await self._call_off(channel, game, interaction.user)
            return

        game, who = self._find(interaction)
        against_bot = game.players[1 - who].is_bot
        if name == "fleet":
            await response.send_message(ephemeral=True, **await self._private(game, who))
        elif name == "place":
            await response.send_modal(PlaceShips(game._placing(who).fleet))
        elif name == "shuffle":
            game.shuffle(who)
            await self._update_private(interaction, game, who)
        elif name == "ship":
            game._placing(who).moving = values[0]
            await self._update_private(interaction, game, who)
        elif name in MOVES:
            game.move_ship(who, name, int(values[0]) if values else 0)
            await self._update_private(interaction, game, who)
        elif name == "ready":
            game.set_ready(who)
            game.play_bot()
            await self._update_private(interaction, game, who)
            await self.show(channel, game, in_place=against_bot)
        elif name == "person":
            if not against_bot or game.fighting:
                raise BattleshipError("It's too late to change who you're fighting.")
            game.players[1 - who] = self._opponent(interaction.user, values[0])
            game.moved_at = time.time()
            await response.defer()
            await self.show(channel, game)  # a new message, so they get a ping
        elif name == "skip":
            self._skip(game, who)
            await response.defer()
            await self.show(channel, game)
        elif name == "surrender":
            self._same_game(game, extra)
            game.surrender(who)
            await response.edit_message(content="🏳️ You surrendered.", view=None)
            await self.show(channel, game, in_place=against_bot)
        elif name in ("row", "column", "fire", "random"):
            await self._aim(interaction, game, who, name, extra, values)

    @staticmethod
    def _same_game(game: Game, extra: str) -> None:
        if str(game.id) != extra:
            raise BattleshipError("That was for an earlier battle.")

    async def _aim(
        self, interaction: discord.Interaction, game: Game, who: int, name: str, extra: str, values: list,
    ) -> None:
        """Handle the menus and buttons for firing."""
        if game.fighting and who != game.turn:
            raise BattleshipError(f"It's {game.label(game.turn)}'s turn.")
        player = game.players[who]
        square = game.aimed(who)
        if name == "random":
            if extra != str(len(game.players[1 - who].shots)):
                await interaction.response.defer()  # pressed twice, or before the board caught up
                return
            square = random.choice([i for i in range(SIZE * SIZE) if i not in game.players[1 - who].shots])
        elif name in ("row", "column"):
            player.aim[name == "column"] = int(values[0])
        if name in ("row", "column") or square is None:
            # A board from before there were menus also gets them this way.
            await interaction.response.defer()
            async with self._lock(interaction.channel_id):
                if game.message_id == interaction.message.id and self.games.get(interaction.channel_id) is game:
                    try:
                        await interaction.edit_original_response(view=board_controls(game))
                    except discord.HTTPException as error:
                        log.warning("Could not update the menus in #%s: %s", interaction.channel, error)
            return
        game.fire(who, square)
        game.play_bot()
        await interaction.response.defer()
        # Another person needs a new message, or they wouldn't get a ping.
        await self.show(interaction.channel, game, in_place=game.players[1 - who].is_bot)

    async def _rematch(self, interaction: discord.Interaction, players: list[int]) -> None:
        user, channel = interaction.user, interaction.channel
        if user.id not in players:
            raise BattleshipError("That's for the two who played. Type `?battleship` to start your own.")
        if channel.id in self.games:
            raise BattleshipError("There's already a game here. Finish it or `?battleship stop`.")
        foe = next(player for player in players if player != user.id)
        await interaction.response.defer()
        if foe == self.bot.user.id:
            target = self.bot.user
        else:
            try:
                target = interaction.guild.get_member(foe) or await interaction.guild.fetch_member(foe)
            except discord.HTTPException:
                raise BattleshipError("I can't find them in this server any more.")
            if channel.id in self.games:  # someone was quicker
                raise BattleshipError("There's already a game here. Finish it or `?battleship stop`.")
        await self._begin(channel, user, target)
        try:
            await interaction.edit_original_response(view=None)
        except discord.HTTPException as error:
            log.warning("Could not clear the rematch button in #%s: %s", channel, error)

    async def _private(self, game: Game, who: int) -> dict:
        """One player's own view, for a message that only they can see."""
        player = game.players[who]
        if game.fighting or player.ready:
            text = f"{COLORS[who]} Your fleet. Keep it to yourself."
            return {"content": text, "file": await draw(game, viewer=who)}
        text = (
            f"{COLORS[who]} **Your fleet.** Shuffle until you like it, or pick a ship and move it. "
            f"You're moving your **{player.moving}**, in gold, at **{describe(player.fleet[player.moving])}**."
        )
        file = await draw(game, viewer=who, placing=True)
        return {"content": text, "file": file, "view": fleet_controls(game, who)}

    async def _update_private(self, interaction: discord.Interaction, game: Game, who: int) -> None:
        self._save()
        await interaction.response.defer()
        async with self._lock(interaction.channel_id):
            look = await self._private(game, who)
            try:
                await interaction.edit_original_response(
                    content=look["content"], attachments=[look["file"]], view=look.get("view")
                )
            except discord.HTTPException as error:
                log.warning("Could not update a fleet in #%s: %s", interaction.channel, error)

    async def placed(self, interaction: discord.Interaction, orders: dict[str, str]) -> None:
        """Handle the form for placing ships by hand."""
        try:
            game, who = self._find(interaction)
            game.arrange(who, orders)
        except BattleshipError as error:
            await interaction.response.send_message(f"{error} Nothing was moved.", ephemeral=True)
            return
        await self._update_private(interaction, game, who)


MOVES = (*WAYS, "turn", "torow", "tocolumn")
GRAY, BLUE = discord.ButtonStyle.secondary, discord.ButtonStyle.primary
GREEN, RED = discord.ButtonStyle.success, discord.ButtonStyle.danger


class Press(discord.ui.DynamicItem[discord.ui.Item],
            template=r"redwood:battleship:(?P<name>[a-z]+):?(?P<extra>[\d:]*)"):
    """Any button or menu in the game. Discord sends back its custom_id, which
    says what to do, so they all keep working after a restart."""

    def __init__(self, item: discord.ui.Item):
        super().__init__(item)

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(item)

    async def callback(self, interaction: discord.Interaction) -> None:
        match = self.template.fullmatch(self.custom_id)
        values = getattr(self.item, "values", [])
        await interaction.client.battleship.press(interaction, match["name"], match["extra"], values)


class Controls(discord.ui.View):
    """The buttons and menus under a message. bot.py makes an empty one when
    it starts, which does nothing: Press handles them all."""

    def __init__(self):
        super().__init__(timeout=None)

    def button(self, row: int, name: str, label: str | None, emoji: str, style=GRAY, disabled=False) -> None:
        self.add_item(Press(discord.ui.Button(
            label=label, emoji=emoji, style=style, row=row, disabled=disabled, custom_id=f"redwood:battleship:{name}",
        )))

    def menu(self, row: int, name: str, hint: str, options: list[tuple], chosen=None) -> None:
        """`options` are (value, label) or (value, label, description)."""
        self.add_item(Press(discord.ui.Select(
            custom_id=f"redwood:battleship:{name}", placeholder=hint, row=row,
            options=[
                discord.SelectOption(
                    value=str(value), label=label, description=about[0] if about else None, default=value == chosen
                )
                for value, label, *about in options
            ],
        )))


def board_controls(game: Game) -> Controls:
    """What goes under the board that everyone sees."""
    view = Controls()
    if game.winner is not None:
        view.button(0, "again:" + ":".join(str(p.id) for p in game.players), "Rematch", "🔁", GREEN)
        view.button(0, "rules", "How to play", "❔")
        return view
    against_bot = any(player.is_bot for player in game.players)
    if not game.fighting:
        view.button(0, "fleet", "My fleet", "🚢", BLUE)
        if not against_bot and any(player.ready for player in game.players):
            view.button(0, "skip", "Skip them", "⏭️")
        view.button(0, "quit", "Call it off", "✖️")
        view.button(0, "rules", "How to play", "❔")
        if against_bot:
            view.add_item(Press(discord.ui.UserSelect(
                custom_id="redwood:battleship:person", placeholder="Fight a person instead of Redwood", row=1
            )))
        return view
    who = game.turn
    rows = [row for row in range(SIZE) if game.open_columns(who, row)]
    row, column = game.players[who].aim
    row = row if row in rows else None
    columns = list(range(SIZE)) if row is None else game.open_columns(who, row)
    view.menu(0, "row", "Pick a row", [(i, f"Row {ROWS[i]}") for i in rows], row)
    view.menu(
        1, "column", "Pick a column" + ("" if row is None else f" in row {ROWS[row]}"),
        [(i, f"Column {i + 1}") for i in columns], column,
    )
    square = game.aimed(who)
    view.button(
        2, "fire", "Fire" if square is None else f"Fire at {name_of(square)}", "🎯", RED, disabled=square is None
    )
    view.button(2, f"random:{len(game.players[1 - who].shots)}", "Random shot", "🎲")
    view.button(2, "fleet", "My fleet", "🚢", BLUE)
    if not against_bot:
        view.button(3, "skip", "Skip them", "⏭️")
    view.button(3, "quit", "Surrender", "🏳️")
    view.button(3, "rules", "How to play", "❔")
    return view


def fleet_controls(game: Game, who: int) -> Controls:
    """What goes under your own fleet while you place it."""
    view, player = Controls(), game.players[who]
    start, _ = lie(player.fleet[player.moving])
    view.menu(
        0, "ship", "Pick a ship to move",
        [(ship, ship, f"{n} long, at {describe(player.fleet[ship])}") for ship, n in SHIPS.items()], player.moving,
    )
    rows = [(i, f"Starts in row {ROWS[i]}") for i in range(SIZE) if game.in_row(who, i)]
    view.menu(1, "torow", "Move it to a row", rows, start // SIZE)
    columns = [(i, f"Starts in column {i + 1}") for i in range(SIZE) if game.in_column(who, i)]
    view.menu(2, "tocolumn", "Move it to a column", columns, start % SIZE)
    for way, emoji in zip(WAYS, ("⬅️", "⬆️", "⬇️", "➡️")):
        view.button(3, way, None, emoji, disabled=game.nudged(who, way) is None)
    view.button(3, "turn", "Turn", "🔄", disabled=game.turned(who) is None)
    view.button(4, "shuffle", "Shuffle", "🔀")
    view.button(4, "place", "Type them in", "✏️")
    view.button(4, "ready", "I'm ready", "⚓", GREEN)
    return view


def are_you_sure(game: Game, who: int | None) -> dict:
    """The question before a game ends early. `who` is None for a moderator."""
    view = Controls()
    can_surrender = game.fighting and who is not None
    if can_surrender:
        view.button(0, f"surrender:{game.id}", "Yes, surrender", "🏳️", RED)
    view.button(0, f"stop:{game.id}", "Call it off, nobody wins", "✖️", GRAY if can_surrender else RED)
    view.button(0, "stay", "Keep playing", "⚓", GREEN)
    text = f"Are you sure? If you surrender, {game.label(1 - who)} wins." if can_surrender else "Call off this battle?"
    return {"content": text, "view": view}


class PlaceShips(discord.ui.Modal, title="Place your ships"):
    def __init__(self, fleet: dict[str, list[int]]):
        super().__init__()
        self.boxes = {}
        for ship, length in SHIPS.items():
            self.boxes[ship] = discord.ui.TextInput(
                label=f"{ship} ({length} long)", placeholder="b3 across, or b3 down",
                default=describe(fleet[ship]), max_length=20,
            )
            self.add_item(self.boxes[ship])

    async def on_submit(self, interaction: discord.Interaction) -> None:
        orders = {ship: box.value for ship, box in self.boxes.items()}
        await interaction.client.battleship.placed(interaction, orders)
