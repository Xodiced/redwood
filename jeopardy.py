# SPDX-License-Identifier: BSD-2-Clause
"""A Jeopardy-style quiz for ?jeopardy, using questions from trivia.py.

Show runs one channel's game from a single task, run(), which shows something,
waits for a button press or a timeout, and moves on. Games live in memory, so
restarting the bot ends them.
"""

import asyncio
import logging
import random
import re
import time

import discord

from trivia import CATEGORIES, CREDIT, LETTERS, Question, Trivia, TriviaError, names, plain

log = logging.getLogger("redwood.jeopardy")

MAX_PLAYERS = 10
VALUES = [200, 400, 600, 800, 1000]
ROWS = 5  # categories on the board; Discord fits 5 rows of 5 buttons
PICK_SECONDS = 30  # to choose a clue, then one is picked at random
BUZZ_SECONDS = 20  # for someone to buzz in
ANSWER_SECONDS = 15  # to answer after buzzing
REVEAL_SECONDS = 6  # to read the answer before the board comes back
LOBBY_SECONDS = 600
IDLE_CLUES = 4  # end the game after this many clues in a row with no buzz

EMOJI = {
    "general": "🧠", "books": "📚", "film": "🎬", "music": "🎵", "musicals": "🎭",
    "tv": "📺", "video games": "🎮", "board games": "🎲", "science": "🔬",
    "computers": "💻", "math": "➗", "mythology": "🐉", "sports": "🏅",
    "geography": "🌍", "history": "📜", "politics": "🏛️", "art": "🎨",
    "celebrities": "🌟", "animals": "🐾", "vehicles": "🚗", "comics": "💥",
    "gadgets": "🔧", "anime": "🌸", "cartoons": "🖍️",
}
LEVELS = {"easy": 0, "medium": 1, "hard": 2}


def money(amount: int) -> str:
    return f"-${-amount:,}" if amount < 0 else f"${amount:,}"


def suits(question: Question) -> bool:
    """Whether a question makes sense before its answers are shown."""
    return len(question.answers) == 4 and not re.search(
        r"\b(following|(of|are|is) these|(of|are|is) those|(is|are|was|were) not)\b",
        question.text, re.IGNORECASE,
    )


class Player:
    def __init__(self, id: int, name: str):
        self.id = id
        self.name = name
        self.score = 0


class Clue:
    def __init__(self, category: str, value: int, question: Question):
        self.category = category
        self.value = value
        self.question = question
        self.double = False
        self.used = False

    @property
    def emoji(self) -> str:
        return EMOJI.get(self.category, "❓")


async def build_board(trivia: Trivia) -> list[list[Clue]]:
    """Fetch a board: five categories, each with clues from easy to hard."""
    board: list[list[Clue]] = []
    failures = 0
    for category in random.sample(list(CATEGORIES), len(CATEGORIES)):
        try:
            questions = await trivia.take(CATEGORIES[category][0], len(VALUES), suits)
        except TriviaError:
            failures += 1
            if failures == 3:
                raise
            continue
        questions.sort(key=lambda q: LEVELS.get(q.difficulty, 1))
        board.append([Clue(category, v, q) for v, q in zip(VALUES, questions)])
        if len(board) == ROWS:
            break
    random.choice([clue for row in board for clue in row[2:]]).double = True
    return board


class Show:
    """One channel's game."""

    def __init__(self, channel, host: Player, trivia: Trivia, on_close):
        self.channel = channel
        self.host_id = host.id
        self.players = [host]
        self.on_close = on_close
        self.closed = False
        self.started = False
        self.message: discord.Message | None = None
        self.picker = host
        self.board: list[list[Clue]] = []
        self.clue: Clue | None = None
        self.phase = ""  # "pick", "buzz" or "answer" while waiting for a press
        self.buzzer: Player | None = None
        self.wrong: dict[int, int | None] = {}  # player ID -> their wrong answer
        self._press: asyncio.Future | None = None
        self._task: asyncio.Task | None = None
        # Fetching takes a while, so do it while people join.
        self._loading = asyncio.create_task(build_board(trivia))
        self._loading.add_done_callback(lambda t: t.cancelled() or t.exception())

    def find(self, user_id: int) -> Player | None:
        return next((p for p in self.players if p.id == user_id), None)

    # Lobby

    def lobby_text(self) -> str:
        people = "\n".join(f"• {p.name}" for p in self.players)
        return (
            f"🟦 **JEOPARDY!** Started by **{self.players[0].name}**\n{people}\n\n"
            "Pick a clue, then be first to **Buzz**. Whoever buzzes sees four answers and "
            "picks one: right wins the money and the next pick, wrong loses the money and "
            "lets someone else buzz. One clue hides a **Daily Double**."
        )

    async def open(self) -> None:
        try:
            self.message = await self.channel.send(self.lobby_text(), view=LobbyView(self))
        except discord.HTTPException as error:
            log.warning("Could not open Jeopardy in #%s: %s", self.channel, error)
            self.close()

    def begin(self) -> None:
        self.started = True
        self._task = asyncio.create_task(self._run_safely())

    # The game

    async def _run_safely(self) -> None:
        try:
            await self.run()
        except TriviaError as error:
            self.close()
            await self.edit(f"🟦 {error}")
        except discord.HTTPException as error:
            log.warning("Jeopardy stopped in #%s: %s", self.channel, error)
            self.close()
        except Exception:
            log.exception("Jeopardy failed in #%s", self.channel)
            self.close()

    async def run(self) -> None:
        if not self._loading.done():
            await self.edit("🟦 Building the board. This can take half a minute…")
        self.board = await self._loading
        self.picker = random.choice(self.players)
        idle = 0
        while self.clues_left() and idle < IDLE_CLUES:
            await self.repost()
            clue = await self.wait("pick", PICK_SECONDS)
            self.clue = clue or random.choice(self.clues_left())
            self.clue.used = True
            played = await self.play(self.clue)
            idle = 0 if played else idle + 1
            await asyncio.sleep(REVEAL_SECONDS)
        await self.finish("Nobody's playing, so I ended it." if idle >= IDLE_CLUES else "")

    def clues_left(self) -> list[Clue]:
        return [clue for row in self.board for clue in row if not clue.used]

    async def play(self, clue: Clue) -> bool:
        """Play one clue. Returns whether anyone tried to answer."""
        self.wrong = {}
        self.buzzer = None
        value = clue.value * 2 if clue.double else clue.value
        while True:
            if clue.double:
                self.buzzer = self.picker
            else:
                self.buzzer = None
                ends = self.deadline(BUZZ_SECONDS)
                await self.edit(self.clue_text(f"Know it? Hit **Buzz**! Closes {ends}."), BuzzView(self))
                self.buzzer = await self.wait("buzz", BUZZ_SECONDS)
                if self.buzzer is None:
                    break
            player = self.buzzer
            ends = self.deadline(ANSWER_SECONDS)
            prompt = (
                f"💎 **DAILY DOUBLE!** Worth {money(value)}, and only **{player.name}** can answer"
                if clue.double else f"🔔 **{player.name}** buzzed! Pick your answer"
            )
            await self.edit(self.clue_text(f"{prompt}. Time's up {ends}.", answers=True), AnswerView(self))
            choice = await self.wait("answer", ANSWER_SECONDS)
            if player not in self.players:  # they quit
                self.wrong[player.id] = None
            elif choice == clue.question.correct:
                player.score += value
                self.picker = player
                await self.edit(self.result_text(f"✅ **{player.name}** wins {money(value)}!"))
                return True
            else:
                player.score -= value
                self.wrong[player.id] = choice
            tried = {c for c in self.wrong.values() if c is not None}
            someone_left = any(p.id not in self.wrong for p in self.players)
            # Stop once there's only one answer left, since that gives it away.
            if clue.double or not someone_left or len(tried) >= len(clue.question.answers) - 1:
                break
        missed = "Nobody got it." if self.wrong else "Nobody buzzed."
        await self.edit(self.result_text(f"⌛ {missed}"))
        return bool(self.wrong)

    async def wait(self, phase: str, seconds: float):
        """Wait for a valid button press and return it, or None if time runs out."""
        self.phase = phase
        self._press = asyncio.get_running_loop().create_future()
        try:
            return await asyncio.wait_for(self._press, seconds)
        except TimeoutError:
            return None
        finally:
            self.phase = ""

    def press(self, value) -> bool:
        """Deliver a button press. Returns False if someone was quicker."""
        if self._press is None or self._press.done():
            return False
        self._press.set_result(value)
        self.phase = ""
        return True

    def quit(self, player: Player) -> None:
        self.players.remove(player)
        if not self.players:
            return
        if self.picker is player:
            self.picker = random.choice(self.players)
            if self.phase == "pick":
                self.press(None)  # move on with a random clue
        if self.buzzer is player and self.phase == "answer":
            self.press(None)

    async def finish(self, note: str = "") -> None:
        self.close()
        ranked = sorted(self.players, key=lambda p: -p.score)
        lines = ["🟦 **JEOPARDY! Final scores**"]
        if note:
            lines.append(note)
        lines += [f"{i}. **{p.name}**: {money(p.score)}" for i, p in enumerate(ranked, 1)]
        if ranked:
            best = ranked[0].score
            if best <= 0:
                lines.append("\n🌲 Nobody made a cent. I'm ashamed to host this.")
            else:
                lines.append(f"\n🏆 {names([p.name for p in ranked if p.score == best])} wins!")
        await self.edit("\n".join(lines))

    async def stop(self, note: str) -> None:
        """End the game early."""
        if self._task is not None and self._task is not asyncio.current_task():
            self._task.cancel()
        if self.started and self.board:
            await self.finish(note)
        else:
            self.close()
            await self.edit(f"🟦 {note}")

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self._loading.cancel()
            self.on_close()

    # Showing the game

    @staticmethod
    def deadline(seconds: float) -> str:
        return f"<t:{int(time.time() + seconds)}:R>"

    def scores(self) -> str:
        ranked = sorted(self.players, key=lambda p: -p.score)
        return " · ".join(f"{p.name} **{money(p.score)}**" for p in ranked)

    def board_text(self) -> str:
        lines = ["🟦 **JEOPARDY!**", self.scores(), ""]
        lines += [f"{row[0].emoji} {row[0].category.title()}" for row in self.board]
        lines.append(
            f"\n<@{self.picker.id}>, pick a clue. I'll choose {self.deadline(PICK_SECONDS)}."
        )
        return "\n".join(lines)

    def _clue_lines(self) -> list[str]:
        clue = self.clue
        return [
            f"{clue.emoji} **{clue.category.title()} for {money(clue.value)}**",
            f"### {plain(clue.question.text)}",
        ]

    def clue_text(self, prompt: str, answers: bool = False) -> str:
        lines = self._clue_lines()
        if answers:
            for i, answer in enumerate(self.clue.question.answers):
                text = f"**{LETTERS[i]}.** {plain(answer)}"
                lines.append(f"~~{text}~~" if i in self.wrong.values() else text)
        out = [p.name for p in self.players if p.id in self.wrong]
        if out:
            lines.append(f"❌ {names(out)}")
        return "\n".join([*lines, "", prompt])

    def result_text(self, outcome: str) -> str:
        question = self.clue.question
        out = [p.name for p in self.players if p.id in self.wrong]
        lines = [*self._clue_lines(), f"**Answer:** {plain(question.answers[question.correct])}", outcome]
        if out:
            lines.append(f"❌ {names(out)}")
        return "\n".join([*lines, "", self.scores(), CREDIT])

    async def edit(self, text: str, view: discord.ui.View | None = None) -> None:
        try:
            await self.message.edit(content=text[:2000], view=view)
        except discord.NotFound:  # someone deleted it
            self.message = await self._send(text, view)

    async def repost(self) -> None:
        """Put the board at the bottom of the channel, replacing the old message."""
        old = self.message
        self.message = await self._send(self.board_text(), BoardView(self))
        try:
            await old.delete()
        except discord.HTTPException:
            pass  # someone already deleted it

    async def _send(self, text: str, view: discord.ui.View | None) -> discord.Message:
        return await self.channel.send(
            text[:2000],
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=True),
            **({"view": view} if view else {}),
        )


async def whisper(interaction: discord.Interaction, text: str) -> None:
    """Answer a button press so that only that person sees it."""
    await interaction.response.send_message(text, ephemeral=True)


class GameView(discord.ui.View):
    """Buttons that only players can use, and only while they matter."""

    def __init__(self, show: Show):
        super().__init__(timeout=None)
        self.show = show

    def add(self, label: str, value, check, **looks) -> None:
        """Add a button. `check` returns a complaint, or None if it's allowed."""
        button = discord.ui.Button(label=label, **looks)

        async def pressed(interaction: discord.Interaction) -> None:
            player = self.show.find(interaction.user.id)
            if self.show.closed:
                problem = "This game is over. Type `?jeopardy` for a new one."
            elif player is None:
                problem = "You're not in this game."
            else:
                problem = check(player)
            if problem is None and not self.show.press(value(player)):
                problem = "Too slow!"
            if problem:
                await whisper(interaction, problem)
            else:
                await interaction.response.defer()

        button.callback = pressed
        self.add_item(button)


class BoardView(GameView):
    def __init__(self, show: Show):
        super().__init__(show)

        def check(player: Player) -> str | None:
            if player is not show.picker:
                return f"It's {show.picker.name}'s pick."
            return None if show.phase == "pick" else "Too slow!"

        for row, clues in enumerate(show.board):
            for clue in clues:
                self.add(
                    "—" if clue.used else money(clue.value),
                    lambda player, clue=clue: clue,
                    check,
                    emoji=clue.emoji,
                    row=row,
                    disabled=clue.used,
                    style=discord.ButtonStyle.secondary if clue.used else discord.ButtonStyle.primary,
                )


class BuzzView(GameView):
    def __init__(self, show: Show):
        super().__init__(show)

        def check(player: Player) -> str | None:
            if player.id in show.wrong:
                return "You already had your shot at this one."
            return None if show.phase == "buzz" else "Too slow!"

        self.add("Buzz!", lambda player: player, check, emoji="🔔", style=discord.ButtonStyle.danger)


class AnswerView(GameView):
    def __init__(self, show: Show):
        super().__init__(show)

        def check(player: Player) -> str | None:
            if player is not show.buzzer:
                return f"{show.buzzer.name} is answering."
            return None if show.phase == "answer" else "Too slow!"

        for i in range(len(show.clue.question.answers)):
            self.add(
                LETTERS[i], lambda player, i=i: i, check,
                disabled=i in show.wrong.values(), style=discord.ButtonStyle.primary,
            )


class LobbyView(discord.ui.View):
    def __init__(self, show: Show):
        super().__init__(timeout=LOBBY_SECONDS)
        self.show = show

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.show.closed or self.show.started:
            await whisper(interaction, "This lobby is closed.")
            return False
        return True

    async def _host_only(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.show.host_id:
            return True
        await whisper(interaction, "Only the person who started the game can do that.")
        return False

    @discord.ui.button(label="Join", style=discord.ButtonStyle.success)
    async def join(self, interaction: discord.Interaction, _) -> None:
        if self.show.find(interaction.user.id):
            await whisper(interaction, "You're already in.")
        elif len(self.show.players) >= MAX_PLAYERS:
            await whisper(interaction, "The game is full.")
        else:
            name = discord.utils.escape_markdown(interaction.user.display_name)
            self.show.players.append(Player(interaction.user.id, name))
            await interaction.response.edit_message(content=self.show.lobby_text())

    @discord.ui.button(label="Leave", style=discord.ButtonStyle.secondary)
    async def leave(self, interaction: discord.Interaction, _) -> None:
        player = self.show.find(interaction.user.id)
        if player is None:
            await whisper(interaction, "You're not in this game.")
        elif player.id == self.show.host_id:
            await whisper(interaction, "You started it. Use **Cancel** instead.")
        else:
            self.show.players.remove(player)
            await interaction.response.edit_message(content=self.show.lobby_text())

    @discord.ui.button(label="Start", style=discord.ButtonStyle.primary)
    async def start(self, interaction: discord.Interaction, _) -> None:
        if await self._host_only(interaction):
            self.stop()
            self.show.begin()
            await interaction.response.defer()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.danger)
    async def cancel(self, interaction: discord.Interaction, _) -> None:
        if await self._host_only(interaction):
            self.stop()
            self.show.close()
            await interaction.response.edit_message(content="🟦 Jeopardy canceled.", view=None)

    async def on_timeout(self) -> None:
        if not self.show.started and not self.show.closed:
            self.show.close()
            try:
                await self.show.edit("🟦 Nobody started this game, so I turned the lights off.")
            except discord.HTTPException:
                pass
