# SPDX-License-Identifier: BSD-2-Clause
"""Hangman for ?hangman, except wrong guesses chop down Redwood.

Everyone in the channel plays together by typing letters. Games live in
memory, so restarting the bot ends them.
"""

import asyncio
import logging
import random
import re
import time
from collections import deque

import discord

log = logging.getLogger("redwood.hangman")

IDLE_SECONDS = 5 * 60  # a game ends after this long without a guess

# Add your own words, or whole categories. Use plain A-Z letters; spaces,
# hyphens and apostrophes are shown for free.
WORDS = {
    "Animals": [
        "platypus", "armadillo", "chinchilla", "hedgehog", "jellyfish", "porcupine",
        "wolverine", "chameleon", "flamingo", "orangutan", "axolotl", "capybara",
        "mongoose", "narwhal", "praying mantis", "honey badger", "pufferfish", "walrus",
    ],
    "Food and drink": [
        "lasagna", "guacamole", "croissant", "quesadilla", "marshmallow", "pretzel",
        "zucchini", "cinnamon roll", "grilled cheese", "espresso", "jambalaya",
        "pineapple pizza", "gingerbread", "horseradish", "milkshake", "wasabi",
    ],
    "Around the house": [
        "toothbrush", "dishwasher", "extension cord", "lampshade", "doorknob",
        "junk drawer", "vacuum cleaner", "bookshelf", "fire extinguisher", "bathtub",
        "microwave", "coat hanger", "smoke detector", "washing machine", "corkscrew",
    ],
    "Computers": [
        "firewall", "keyboard", "kernel panic", "motherboard", "backup", "bandwidth",
        "segmentation fault", "password", "algorithm", "daemon", "encryption",
        "blue screen", "syntax error", "database", "recursion", "router",
    ],
    "Fantasy": [
        "necromancer", "dragon", "mimic", "gelatinous cube", "wizard", "dungeon master",
        "goblin", "enchanted sword", "beholder", "healing potion", "tavern", "paladin",
        "natural twenty", "treasure chest", "werewolf", "alchemist", "basilisk",
    ],
    "Nature": [
        "avalanche", "thunderstorm", "redwood", "volcano", "waterfall", "quicksand",
        "glacier", "northern lights", "photosynthesis", "earthquake", "mushroom",
        "rainforest", "pinecone", "tumbleweed", "whirlpool", "stalactite",
    ],
    "Jobs": [
        "lumberjack", "astronaut", "locksmith", "beekeeper", "archaeologist", "plumber",
        "lifeguard", "ventriloquist", "accountant", "taxidermist", "stunt double",
        "electrician", "zookeeper", "blacksmith", "park ranger", "librarian",
    ],
}

# The tree loses its top line with each wrong guess, so this also sets how
# many wrong guesses you get.
TREE = [
    "      *",
    "     /^\\",
    "    /^^^\\",
    "   /^^^^^\\",
    "  /^^^^^^^\\",
    "     |||",
]
STUMP = "    _|||_"

WIN_LINES = [
    "I live another 800 years. 🌲",
    "Put the axe down. It's over.",
    "My branches are shaking. In relief.",
]
LOSE_LINES = [
    "I'm a coffee table now. I hope you're happy.",
    "TIMBERRRR. 🪓",
    "Centuries of growth, ended by bad spelling.",
]


def letters_only(text: str) -> str:
    return re.sub(r"[^A-Z]", "", text.upper())


class Game:
    """The rules."""

    def __init__(self, category: str, answer: str):
        self.category = category
        self.answer = answer.upper()
        self.guessed: set[str] = set()
        self.wrong: list[str] = []
        self.event = ""
        self.solved = False

    @property
    def lives(self) -> int:
        return len(TREE) - len(self.wrong)

    @property
    def over(self) -> bool:
        return self.solved or self.lives <= 0

    def guess(self, text: str, name: str) -> bool:
        """Try a chat message as a guess. Returns False if it isn't one."""
        if self.over:
            return False
        guess = text.strip().upper()
        if re.fullmatch(r"[A-Z]", guess):
            if guess in self.guessed:
                return False
            self.guessed.add(guess)
            count = self.answer.count(guess)
            if count:
                times = "once" if count == 1 else f"{count} times"
                self.event = f"✅ **{name}** guessed **{guess}**. It's in there {times}!"
                self.solved = set(letters_only(self.answer)) <= self.guessed
            else:
                self.wrong.append(guess)
                self.event = f"🪓 **{name}** guessed **{guess}**. Nope. *Chop.*"
            return True
        # Someone typing the whole answer wins. Wrong attempts look like
        # ordinary chat, so they're ignored.
        if len(guess) > 1 and letters_only(guess) == letters_only(self.answer):
            self.solved = True
            self.event = f"🎯 **{name}** got the whole thing!"
            return True
        return False

    def text(self) -> str:
        """The board, or the result once the game is over."""
        shown = "   ".join(
            " ".join(
                c if self.over or c in self.guessed or not c.isalpha() else "_"
                for c in word
            )
            for word in self.answer.split()
        )
        tree = "\n".join([*TREE[len(self.wrong):], STUMP])
        lines = ["🪓 **Hangman, but it's me**"]
        if self.event:
            lines.append(f"> {self.event}")
        lines.append(f"```\n{tree}\n\n{shown}\n```Category: **{self.category}**")
        if self.wrong:
            lines.append(f"Wrong: {' '.join(self.wrong)}")
        if self.solved:
            lines.append(f"🏆 You saved me! {random.choice(WIN_LINES)}")
        elif self.over:
            lines.append(f"💀 It was **{self.answer}**. {random.choice(LOSE_LINES)}")
        else:
            left = "1 chop" if self.lives == 1 else f"{self.lives} chops"
            lines.append(f"{left} left. Type a letter, or the whole answer.")
        return "\n".join(lines)


_recent: deque[str] = deque(maxlen=40)  # avoids repeating recent answers


def new_game() -> Game:
    choices = [(c, word) for c, words in WORDS.items() for word in words]
    fresh = [choice for choice in choices if choice[1] not in _recent] or choices
    category, answer = random.choice(fresh)
    _recent.append(answer)
    return Game(category, answer)


class Board:
    """One channel's game, shown in Discord."""

    def __init__(self, channel, host_id: int, on_close):
        self.channel = channel
        self.host_id = host_id
        self.game = new_game()
        self.on_close = on_close
        self.closed = False
        self.message: discord.Message | None = None
        self._last_guess = time.monotonic()
        self._posting = asyncio.Lock()
        self._changes = 0
        self._shown = -1
        self._idle: asyncio.Task | None = None

    async def open(self) -> None:
        await self.show()
        if not self.closed:
            self._idle = asyncio.create_task(self._watch_idle())

    async def guess(self, text: str, name: str) -> bool:
        """Handle a chat message. Returns False if it wasn't a guess."""
        if self.closed or not self.game.guess(text, name):
            return False
        self._last_guess = time.monotonic()
        if self.game.over:
            self.close()
        await self.show()
        return True

    async def stop(self, reason: str) -> None:
        self.close()
        await self._post(f"🪓 {reason} It was **{self.game.answer}**.")

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.on_close()

    async def show(self) -> None:
        """Put the board at the bottom of the channel."""
        self._changes += 1
        change = self._changes
        async with self._posting:
            # When guesses come in quickly, one post can cover several.
            if self._shown < change:
                self._shown = self._changes
                await self._send(self.game.text())

    async def _post(self, text: str) -> None:
        async with self._posting:
            await self._send(text)

    async def _send(self, text: str) -> None:
        old = self.message
        try:
            self.message = await self.channel.send(
                text, allowed_mentions=discord.AllowedMentions.none()
            )
        except discord.HTTPException as error:
            log.warning("Could not post hangman in #%s: %s", self.channel, error)
            self.close()
            return
        if old is not None:
            try:
                await old.delete()
            except discord.HTTPException:
                pass  # someone already deleted it

    async def _watch_idle(self) -> None:
        while not self.closed:
            left = self._last_guess + IDLE_SECONDS - time.monotonic()
            if left > 0:
                await asyncio.sleep(left)
            else:
                await self.stop("Nobody guessed for a while, so I put the axe away.")
