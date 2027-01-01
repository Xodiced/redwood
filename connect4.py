# SPDX-License-Identifier: BSD-2-Clause
"""Connect 4 for ?connect4. Board holds the rules; Match runs it in Discord.

tictactoe.py builds on Match, so changes to turns or timeouts affect both.

Games live in memory, so restarting the bot ends them.
"""

import asyncio
import logging
import random

import discord

log = logging.getLogger("redwood.connect4")

COLUMNS, ROWS = 7, 6
TURN_SECONDS = 5 * 60  # then the player forfeits
BOT_SECONDS = 1.5  # pause before Redwood moves
LOOK_AHEAD = 4  # moves Redwood thinks ahead: higher is harder, and slower

EMPTY, WINNING = "⚫", "🟢"
DISCS = ["🔴", "🟡"]
NUMBERS = "1️⃣2️⃣3️⃣4️⃣5️⃣6️⃣7️⃣"
BOT_WINS = [
    "Four in a row. I can count that high, unlike some of us. 🌲",
    "I saw that coming before you were born.",
    "Gravity is just another word for skill.",
]
BOT_LOSES = [
    "I was playing Connect 5.",
    "Fine. Well played. I hate it here. 😤",
    "The sun was in my leaves.",
]

# Every possible line of four, as lists of (column, row), with row 0 at the bottom.
LINES = [
    [(c + dc * i, r + dr * i) for i in range(4)]
    for c in range(COLUMNS)
    for r in range(ROWS)
    for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1))
    if c + dc * 3 < COLUMNS and 0 <= r + dr * 3 < ROWS
]


class Board:
    """The rules. Players are 0 and 1."""

    def __init__(self):
        self.columns: list[list[int]] = [[] for _ in range(COLUMNS)]

    def copy(self) -> "Board":
        board = Board()
        board.columns = [list(column) for column in self.columns]
        return board

    def at(self, column: int, row: int) -> int | None:
        stack = self.columns[column]
        return stack[row] if row < len(stack) else None

    def open_moves(self) -> list[int]:
        """Columns with room, from the middle out, which are usually best."""
        order = sorted(range(COLUMNS), key=lambda c: abs(c - COLUMNS // 2))
        return [c for c in order if len(self.columns[c]) < ROWS]

    def drop(self, column: int, player: int) -> None:
        if len(self.columns[column]) >= ROWS:
            raise ValueError("that column is full")
        self.columns[column].append(player)

    def winning_line(self, player: int) -> list[tuple[int, int]] | None:
        for line in LINES:
            if all(self.at(c, r) == player for c, r in line):
                return line
        return None

    def wins_at(self, column: int, player: int) -> bool:
        """Whether the top disc in `column` completes a line for `player`."""
        row = len(self.columns[column]) - 1
        for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)):
            count = 1
            for way in (1, -1):
                c, r = column + dc * way, row + dr * way
                while 0 <= c < COLUMNS and 0 <= r < ROWS and self.at(c, r) == player:
                    count += 1
                    c, r = c + dc * way, r + dr * way
            if count >= 4:
                return True
        return False

    def best_move(self, player: int, depth: int = LOOK_AHEAD) -> int:
        """Choose a column for Redwood, picking at random between equals."""
        scores = {}
        for column in self.open_moves():
            self.columns[column].append(player)
            if self.wins_at(column, player):
                scores[column] = 10_000
            else:
                scores[column] = -self._search(1 - player, depth - 1, -10**9, 10**9)
            self.columns[column].pop()
        best = max(scores.values())
        return random.choice([c for c, score in scores.items() if score == best])

    def _search(self, player: int, depth: int, low: int, high: int) -> int:
        """Score the position for `player`, who moves next."""
        moves = self.open_moves()
        if not moves:
            return 0
        if depth == 0:
            return self._judge(player)
        for column in moves:
            self.columns[column].append(player)
            if self.wins_at(column, player):
                score = 1_000 + depth  # sooner wins are better
            else:
                score = -self._search(1 - player, depth - 1, -high, -low)
            self.columns[column].pop()
            low = max(low, score)
            if low >= high:
                break
        return low

    def _judge(self, player: int) -> int:
        """Guess who's ahead by counting lines that could still be finished."""
        total = 0
        for line in LINES:
            discs = [self.at(c, r) for c, r in line]
            mine, theirs = discs.count(player), discs.count(1 - player)
            if mine and not theirs:
                total += (0, 1, 4, 12)[mine]
            elif theirs and not mine:
                total -= (0, 1, 4, 12)[theirs]
        return total


class Player:
    def __init__(self, id: int, name: str, is_bot: bool = False):
        self.id = id
        self.name = name
        self.is_bot = is_bot


class Match:
    """One channel's game between two players."""

    COMMAND = "connect4"
    NAME = "Connect 4"
    BOARD = Board
    BOT_WINS = BOT_WINS
    BOT_LOSES = BOT_LOSES
    TAKEN = "That column is full."

    def __init__(self, channel, players: list[Player], on_close):
        self.channel = channel
        self.players = players
        self.board = self.BOARD()
        self.turn = random.randrange(2)
        self.moves = 0  # also tells old timers that the turn has passed
        self.last: int | None = None
        self.result = ""
        self.on_close = on_close
        self.closed = False
        self.message: discord.Message | None = None
        self._posting = asyncio.Lock()
        self._tasks: set[asyncio.Task] = set()

    @property
    def current(self) -> Player:
        return self.players[self.turn]

    # Playing

    def move(self, column: int) -> None:
        """Drop a disc for the current player and work out what happens."""
        player = self.turn
        self.board.drop(column, player)
        self.moves += 1
        self.last = column
        if self.board.wins_at(column, player):
            self._win(self.current)
        elif not self.board.open_moves():
            self.result = "🤝 The board is full. It's a draw!"
            self.close()
        else:
            self.turn = 1 - player

    def _win(self, winner: Player, reason: str = "") -> None:
        self.result = f"{reason}🏆 **{winner.name}** wins!"
        if any(p.is_bot for p in self.players):
            self.result += " " + random.choice(
                self.BOT_WINS if winner.is_bot else self.BOT_LOSES
            )
        self.close()

    def start_turn(self) -> None:
        """Wait for the next move in the background."""
        if not self.closed:
            task = asyncio.create_task(self._wait_for_turn(self.moves))
            self._tasks.add(task)  # keeps the task from being thrown away early
            task.add_done_callback(self._tasks.discard)

    async def _wait_for_turn(self, moves: int) -> None:
        try:
            if self.current.is_bot:
                await asyncio.sleep(BOT_SECONDS)
                # Think in another thread, so the rest of the bot isn't held up.
                # Use a copy, because he tries moves out on the board he's given.
                column = await asyncio.to_thread(self.board.copy().best_move, self.turn)
                if self.closed or self.moves != moves:
                    return
                self.move(column)
            else:
                await asyncio.sleep(TURN_SECONDS)
                if self.closed or self.moves != moves:
                    return  # they moved in time
                sleeper = self.current
                self._win(
                    self.players[1 - self.turn], f"💤 **{sleeper.name}** took too long. "
                )
            # Start the next turn before waiting on Discord: a quick player can
            # move while the board is still updating.
            self.start_turn()
            await self.update()
        except Exception:
            log.exception("%s failed in #%s", self.NAME, self.channel)
            self.close()

    async def pressed(self, interaction: discord.Interaction, move: int) -> None:
        """Handle someone pressing a button on the board."""
        problem = None
        if self.closed:
            problem = f"This game is over. Type `?{self.COMMAND}` for a new one."
        elif interaction.user.id not in [p.id for p in self.players]:
            problem = "You're not in this game."
        elif interaction.user.id != self.current.id:
            problem = "It's not your turn."
        elif move not in self.board.open_moves():
            problem = self.TAKEN
        if problem:
            await interaction.response.send_message(problem, ephemeral=True)
            return
        # Move before waiting on Discord, so a double click can't move twice.
        self.move(move)
        self.start_turn()
        await interaction.response.defer()
        await self.update()

    async def stop(self, name: str) -> None:
        self.result = f"🛑 **{name}** stopped the game."
        self.close()
        await self.update()

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.on_close()

    # Showing the board

    def text(self) -> str:
        line = []
        for player in (0, 1):
            line += self.board.winning_line(player) or []
        rows = [
            "".join(
                WINNING if (c, r) in line
                else EMPTY if self.board.at(c, r) is None
                else DISCS[self.board.at(c, r)]
                for c in range(COLUMNS)
            )
            for r in reversed(range(ROWS))
        ]
        one, two = self.players
        lines = [f"{DISCS[0]} **{one.name}** vs {DISCS[1]} **{two.name}**", *rows, NUMBERS]
        if self.last is not None and not self.closed:
            lines.append(f"-# Last move: column {self.last + 1}")
        if self.result:
            lines.append(self.result)
        elif self.current.is_bot:
            lines.append(f"{DISCS[self.turn]} Redwood is thinking… 🌲")
        else:
            lines.append(f"{DISCS[self.turn]} <@{self.current.id}>, pick a column.")
        return "\n".join(lines)

    def _view(self) -> discord.ui.View | None:
        return None if self.closed else ColumnView(self)

    async def show(self) -> None:
        """Put the board at the bottom of the channel."""
        async with self._posting:
            await self._send()

    async def update(self) -> None:
        """Update the board where it is, or repost it if it was deleted."""
        async with self._posting:
            try:
                await self.message.edit(content=self.text(), view=self._view())
            except discord.NotFound:
                self.message = None
                await self._send()
            except discord.HTTPException as error:
                log.warning(
                    "Could not update %s in #%s: %s", self.NAME, self.channel, error
                )

    async def _send(self) -> None:
        old, view = self.message, self._view()
        try:
            self.message = await self.channel.send(
                self.text(),
                allowed_mentions=discord.AllowedMentions(
                    everyone=False, roles=False, users=True
                ),
                **({"view": view} if view else {}),
            )
        except discord.HTTPException as error:
            log.warning("Could not post %s in #%s: %s", self.NAME, self.channel, error)
            self.close()
            return
        if old is not None:
            try:
                await old.delete()
            except discord.HTTPException:
                pass  # someone already deleted it


class ColumnView(discord.ui.View):
    """One button per column."""

    def __init__(self, match: Match):
        super().__init__(timeout=None)
        self.match = match
        for column in range(COLUMNS):
            button = discord.ui.Button(
                label=str(column + 1),
                style=discord.ButtonStyle.primary,
                disabled=len(match.board.columns[column]) >= ROWS,
                row=0 if column < 4 else 1,
            )
            button.callback = self._dropper(column)
            self.add_item(button)

    def _dropper(self, column: int):
        async def drop(interaction: discord.Interaction) -> None:
            await self.match.pressed(interaction, column)

        return drop
