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
    ):
        self.id = id
        self.name = name
        self.is_bot = is_bot
        self.ready = ready or is_bot
        self.fleet = fleet or random_fleet()  # ship -> its squares, 0 to 99
        self.shots = shots or []  # squares the other player has fired at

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


def describe(squares: list[int]) -> str:
    """The opposite of parse_fleet, for one ship."""
    return f"{name_of(squares[0])} {'down' if squares[1] - squares[0] == SIZE else 'across'}"


# The rules


class Game:
    def __init__(self, players: list[Player]):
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
                "press **Fire** or type `?battleship b7`"
            )
        return "\n".join(lines)


# The picture

HULL, HULL_EDGE = (120, 128, 138), (58, 64, 74)
WRECK, WRECK_EDGE = (66, 58, 60), (34, 28, 30)
FLAME, CORE, SPLASH = (220, 52, 40), (255, 204, 72), (246, 250, 252)


@cache
def _board() -> bytes:
    return zlib.decompress(base64.b85decode(PIXELS))


@cache
def tile(part: str, sunk: bool, mark: str) -> tuple[tuple[int, int, int], ...]:
    """One square's pixels. `part` is which bit of a ship is in it, if any:
    "left", "middle" or "right", or "top", "center" or "bottom" when it's
    pointing down. `mark` is "", "hit" or "miss"."""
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
    if part:
        layers += [
            (lambda x, y: in_hull(x, y, 15), WRECK_EDGE if sunk else HULL_EDGE),
            (lambda x, y: in_hull(x, y, 12.5), WRECK if sunk else HULL),
        ]
        if not mark:
            layers.append((lambda x, y: in_disc(x, y, 5), HULL_EDGE))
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


def picture(game: Game, viewer: int | None = None) -> bytes:
    """Draw both boards as a PNG. Ships only show if they're sunk, if they're
    the viewer's own, or once the game is over."""
    pixels = bytearray(_board())
    table = bytearray(bytes.fromhex(PALETTE))
    known: dict[tuple, int] = {}
    size = CELL - 1
    for who, player in enumerate(game.players):
        left, top = CORNERS[who]
        squares = {square: ("", False, "miss") for square in player.shots}
        for ship, spots in player.fleet.items():
            sunk = player.sunk(ship)
            visible = sunk or viewer == who or game.winner is not None
            down = spots[1] - spots[0] == SIZE
            for i, square in enumerate(spots):
                mark = "hit" if square in player.shots else ""
                if visible:
                    end = 0 if i == 0 else 2 if i == len(spots) - 1 else 1
                    part = (("top", "center", "bottom") if down else ("left", "middle", "right"))[end]
                    squares[square] = (part, sunk, mark)
                elif mark:
                    squares[square] = ("", False, mark)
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

    rows = b"".join(b"\0" + pixels[y * WIDTH:(y + 1) * WIDTH] for y in range(HEIGHT))
    return b"".join([
        b"\x89PNG\r\n\x1a\n", chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 3, 0, 0, 0)),
        chunk(b"PLTE", bytes(table)), chunk(b"IDAT", zlib.compress(rows, 6)), chunk(b"IEND", b""),
    ])


async def draw(game: Game, viewer: int | None = None) -> discord.File:
    frozen = Game.from_dict(json.loads(json.dumps(game.to_dict())))
    # In another thread, so the rest of the bot isn't held up.
    return discord.File(io.BytesIO(await asyncio.to_thread(picture, frozen, viewer)), "battleship.png")


# Running games in Discord

RULES = f"""🚢 **How to play**
Sink the other fleet before they sink yours. Everyone has five ships: {', '.join(f'{ship} ({n})' for ship, n in SHIPS.items())}.

1. Press **My fleet** to see your ships. Shuffle them, place them yourself, or keep them as they are, then press **I'm ready**
2. Take turns to fire one shot, with the **Fire** button or `?battleship b7`
3. 💥 is a hit and 🌊 is a miss. I'll say when a ship is sunk

`?battleship @someone` challenges a person, and `?battleship` on its own plays me, or brings back the board
`?battleship skip`: when they've been gone {SKIP_MINUTES} minutes, I'll take their turn
`?battleship quit`: surrender · `?battleship stop`: call it off
-# Your ships only ever show in messages that you alone can see, until the game is over."""

PEOPLE_ONLY = discord.AllowedMentions(everyone=False, roles=False, users=True)


class Battleship:
    """Every channel's game, and the ?battleship command."""

    def __init__(self, bot, file: Path):
        self.bot = bot
        self.file = file
        self.games: dict[int, Game] = {}  # channel ID -> game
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
            self._close(channel.id)
            await self.bot.say(message, "🚢 Battle called off. Everyone go home.")
            return
        if who is None:
            raise BattleshipError("You're not in this battle.")
        if word in ("quit", "surrender"):
            game.fighting = True
            game.winner = 1 - who
            game.news = [f"🏳️ {game.label(who)} surrendered."]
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
        user, me = message.author, self.bot.user
        if target is not None and target.id == user.id:
            raise BattleshipError("You can't fight yourself. Type `?battleship` to play me.")
        if target is not None and target.bot and target.id != me.id:
            raise BattleshipError("That bot gets seasick. I don't, though: `?battleship`")
        if target is None or target.id == me.id:
            opponent = Player(me.id, "Redwood", is_bot=True)
        else:
            opponent = Player(target.id, discord.utils.escape_markdown(target.display_name))
        captain = Player(user.id, discord.utils.escape_markdown(user.display_name))
        game = self.games[message.channel.id] = Game([captain, opponent])
        await self.show(message.channel, game)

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

    async def show(self, channel, game: Game, interaction: discord.Interaction | None = None) -> None:
        """Show the board. This updates it in place if `interaction` came from
        its own button, and otherwise posts it again and clears up the old one."""
        over = game.winner is not None
        if over and self.games.get(channel.id) is game:
            self.games.pop(channel.id)
        self._save()
        content, old = game.text()[:2000], game.message_id
        view = None if over else Controls(["fleet", "fire", "rules"] if game.fighting else ["fleet", "rules"])
        file = await draw(game)
        if interaction is not None:
            await interaction.edit_original_response(
                content=content, attachments=[file], view=view, allowed_mentions=PEOPLE_ONLY
            )
            return
        try:
            sent = await channel.send(
                content, file=file, allowed_mentions=PEOPLE_ONLY, **({"view": view} if view else {})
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

    def _close(self, channel_id: int) -> None:
        self.games.pop(channel_id, None)
        self._save()

    # Buttons

    async def press(self, interaction: discord.Interaction, name: str) -> None:
        try:
            await self._pressed(interaction, name)
        except BattleshipError as error:
            await interaction.response.send_message(str(error), ephemeral=True)

    def _find(self, interaction: discord.Interaction) -> tuple[Game, int]:
        """The game a button belongs to, and who pressed it."""
        game = self.games.get(interaction.channel_id)
        message = interaction.message
        if game is None or not (message.flags.ephemeral or message.id == game.message_id):
            raise BattleshipError("That one's out of date. Type `?battleship` for the latest.")
        who = game.number(interaction.user.id)
        if who is None:
            raise BattleshipError("You're not in this battle.")
        return game, who

    async def _pressed(self, interaction: discord.Interaction, name: str) -> None:
        response = interaction.response
        if name == "rules":
            await response.send_message(RULES, ephemeral=True)
            return
        game, who = self._find(interaction)
        if name == "fleet":
            await response.send_message(ephemeral=True, **await self._private(game, who))
        elif name == "shuffle":
            game.shuffle(who)
            self._save()
            await self._update_private(interaction, game, who)
        elif name == "place":
            await response.send_modal(PlaceShips(game._placing(who).fleet))
        elif name == "ready":
            game.set_ready(who)
            game.play_bot()
            self._save()
            await self._update_private(interaction, game, who)
            await self.show(interaction.channel, game)
        elif name == "fire":
            if who != game.turn:
                raise BattleshipError(f"It's {game.label(game.turn)}'s turn.")
            await response.send_modal(FireShot())

    async def _private(self, game: Game, who: int) -> dict:
        """One player's own view, for a message that only they can see."""
        player = game.players[who]
        if game.fighting or player.ready:
            text, names = f"{COLORS[who]} Your fleet. Keep it to yourself.", []
        else:
            text = (
                f"{COLORS[who]} **Your fleet**, on the {'left' if who == 0 else 'right'}. Shuffle until you "
                "like it, or place the ships yourself."
            )
            names = ["shuffle", "place", "ready"]
        extras = {"view": Controls(names)} if names else {}
        return {"content": text, "file": await draw(game, viewer=who), **extras}

    async def _update_private(self, interaction: discord.Interaction, game: Game, who: int) -> None:
        look = await self._private(game, who)
        await interaction.response.edit_message(
            content=look["content"], attachments=[look["file"]], view=look.get("view")
        )

    async def placed(self, interaction: discord.Interaction, orders: dict[str, str]) -> None:
        """Handle the form for placing ships by hand."""
        try:
            game, who = self._find(interaction)
            game.arrange(who, orders)
        except BattleshipError as error:
            await interaction.response.send_message(f"{error} Nothing was moved.", ephemeral=True)
            return
        self._save()
        await self._update_private(interaction, game, who)

    async def fired(self, interaction: discord.Interaction, text: str) -> None:
        """Handle the form for firing."""
        try:
            game, who = self._find(interaction)
            game.fire(who, parse_square(text))
        except BattleshipError as error:
            await interaction.response.send_message(str(error), ephemeral=True)
            return
        game.play_bot()
        # Another person needs a new message, or they wouldn't get a ping.
        quiet = game.players[1 - who].is_bot
        await interaction.response.defer()
        await self.show(interaction.channel, game, interaction if quiet else None)


BUTTONS = {  # name -> (label, emoji, style)
    "fleet": ("My fleet", "🚢", discord.ButtonStyle.primary),
    "fire": ("Fire", "🎯", discord.ButtonStyle.danger),
    "rules": ("How to play", "❔", discord.ButtonStyle.secondary),
    "shuffle": ("Shuffle", "🔀", discord.ButtonStyle.secondary),
    "place": ("Place them myself", "✏️", discord.ButtonStyle.secondary),
    "ready": ("I'm ready", "⚓", discord.ButtonStyle.success),
}


class Controls(discord.ui.View):
    """Some of the buttons above. Their custom_ids let them work after a
    restart, once the bot has registered a view with all of them."""

    def __init__(self, names=tuple(BUTTONS)):
        super().__init__(timeout=None)
        for name in names:
            label, emoji, style = BUTTONS[name]
            button = discord.ui.Button(
                label=label, emoji=emoji, style=style, custom_id=f"redwood:battleship:{name}"
            )
            button.callback = self._presser(name)
            self.add_item(button)

    @staticmethod
    def _presser(name: str):
        async def pressed(interaction: discord.Interaction) -> None:
            await interaction.client.battleship.press(interaction, name)

        return pressed


class FireShot(discord.ui.Modal, title="Fire!"):
    square = discord.ui.TextInput(label="Which square?", placeholder="b7", min_length=2, max_length=5)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.client.battleship.fired(interaction, self.square.value)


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
