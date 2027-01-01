# SPDX-License-Identifier: BSD-2-Clause
"""Quiz questions for ?trivia and ?jeopardy, from Open Trivia DB (opentdb.com).

It's free with no key, but allows one request every 5 seconds. So questions
are fetched 50 at a time and handed out from memory. They're licensed under
CC BY-SA 4.0, which asks for the credit shown on each question.
"""

import asyncio
import logging
import random
import re
import time
from collections import deque
from typing import NamedTuple
from urllib.parse import unquote

import aiohttp
import discord

log = logging.getLogger("redwood.trivia")

API_URL = "https://opentdb.com/api.php"
BATCH = 50  # the most the site allows at once
REQUEST_GAP = 5.5  # seconds between requests
ANSWER_SECONDS = 25
LETTERS = "ABCD"
DIFFICULTIES = {"easy": "🟢 Easy", "medium": "🟡 Medium", "hard": "🔴 Hard"}
# What people type -> the site's category number, and other words that work.
CATEGORIES = {
    "general": (9, ["general knowledge"]),
    "books": (10, ["book", "literature"]),
    "film": (11, ["films", "movie", "movies"]),
    "music": (12, ["songs"]),
    "musicals": (13, ["theatre", "theater", "musicals and theatres"]),
    "tv": (14, ["television", "shows"]),
    "video games": (15, ["games", "gaming", "videogame"]),
    "board games": (16, ["boardgame", "tabletop"]),
    "science": (17, ["nature", "science and nature"]),
    "computers": (18, ["computer", "tech", "technology", "it"]),
    "math": (19, ["maths", "mathematics"]),
    "mythology": (20, ["myths"]),
    "sports": (21, ["sport"]),
    "geography": (22, ["countries"]),
    "history": (23, []),
    "politics": (24, []),
    "art": (25, ["arts"]),
    "celebrities": (26, ["celebs", "famous people"]),
    "animals": (27, ["animal"]),
    "vehicles": (28, ["cars", "car"]),
    "comics": (29, ["comic books"]),
    "gadgets": (30, []),
    "anime": (31, ["manga", "anime and manga"]),
    "cartoons": (32, ["cartoon", "animation"]),
}
CREDIT = "-# Question from [Open Trivia DB](<https://opentdb.com/>), CC BY-SA 4.0"

NOBODY_RIGHT = [
    "Not one of you. I've had squirrels do better. 🐿️",
    "Embarrassing. For all of you.",
    "I'm losing leaves over this.",
]
NOBODY_PLAYED = [
    "Nobody even tried. Cowards.",
    "Silence. Like a forest, but dumber.",
]


class TriviaError(Exception):
    """No question could be fetched. The text is safe to show in chat."""


class Question(NamedTuple):
    category: str
    difficulty: str
    text: str
    answers: list[str]
    correct: int  # position in answers


def squash(text: str) -> str:
    """Ignore case, spaces and punctuation, so "Video-Games" is "videogames"."""
    return re.sub(r"[^a-z0-9]", "", text.lower().replace("&", "and"))


def find_category(text: str) -> int | None:
    """Return the number of the category someone typed, or None if unknown."""
    wanted = squash(text)
    if not wanted:
        return None
    for name, (number, others) in CATEGORIES.items():
        if wanted in map(squash, [name, *others]):
            return number
    # Accept the start of a name, such as "geo", if only one fits.
    fits = [n for name, (n, _) in CATEGORIES.items() if squash(name).startswith(wanted)]
    return fits[0] if len(wanted) >= 3 and len(fits) == 1 else None


def category_list() -> str:
    return (
        "🧠 **Trivia categories**\n"
        + " · ".join(f"`{name}`" for name in sorted(CATEGORIES))
        + "\n\nPick one like `?trivia history`, or just `?trivia` for anything."
    )


def read_question(raw: dict) -> Question:
    """Turn one of the site's questions into ours, with shuffled answers."""
    right = unquote(raw["correct_answer"])
    answers = [right, *(unquote(answer) for answer in raw["incorrect_answers"])]
    if not 2 <= len(answers) <= len(LETTERS):
        raise ValueError("wrong number of answers")
    if set(answers) == {"True", "False"}:
        answers = ["True", "False"]
    else:
        random.shuffle(answers)
    return Question(
        category=unquote(raw["category"]),
        difficulty=unquote(raw["difficulty"]),
        text=unquote(raw["question"]),
        answers=answers,
        correct=answers.index(right),
    )


class Trivia:
    """Fetches questions and hands them out."""

    def __init__(self):
        self.session: aiohttp.ClientSession | None = None
        # Questions waiting, by category number. None is a mix of everything.
        self.questions: dict[int | None, list[Question]] = {}
        self.asked: deque[str] = deque(maxlen=1000)  # avoids repeats
        self._lock = asyncio.Lock()
        self._last_request = -REQUEST_GAP

    async def close(self) -> None:
        if self.session is not None:
            await self.session.close()

    async def next(self, category: int | None = None) -> Question:
        """Return a new question, or raise TriviaError."""
        async with self._lock:
            if not self.questions.get(category):
                await self._refill(category)
            question = self.questions[category].pop()
            self.asked.append(question.text)
            return question

    async def take(self, category: int | None, count: int, suits) -> list[Question]:
        """Return `count` questions that pass `suits`, or raise TriviaError."""
        async with self._lock:
            for _ in range(3):
                waiting = self.questions.get(category, [])
                chosen = [q for q in waiting if suits(q)][:count]
                if len(chosen) == count:
                    self.questions[category] = [q for q in waiting if q not in chosen]
                    self.asked.extend(q.text for q in chosen)
                    return chosen
                await self._refill(category)
                known = {q.text for q in self.questions[category]}
                self.questions[category] += [q for q in waiting if q.text not in known]
        raise TriviaError("I couldn't find enough questions. Try again in a minute.")

    async def _refill(self, category: int | None) -> None:
        # The site sends nothing if a category has fewer questions than asked
        # for, and the smallest has under 40, so ask for less each time.
        for amount in (BATCH, 30, 10):
            fetched = await self._fetch(category, amount)
            fresh = [q for q in fetched if q.text not in self.asked]
            # Once a category runs out of new questions, allow repeats.
            self.questions[category] = fresh or fetched
            if fetched:
                return
        raise TriviaError("The trivia people aren't answering. Try again in a minute.")

    async def _fetch(self, category: int | None, amount: int) -> list[Question]:
        """Fetch a batch. Returns nothing if the site is busy or has too few."""
        wait = self._last_request + REQUEST_GAP - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_request = time.monotonic()
        if self.session is None:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15))
        params = {"amount": amount, "encode": "url3986"}
        if category is not None:
            params["category"] = category
        try:
            async with self.session.get(API_URL, params=params) as response:
                if response.status == 429:
                    return []
                response.raise_for_status()
                data = await response.json(content_type=None)
            if data["response_code"] != 0:
                log.warning("Open Trivia DB returned code %s", data["response_code"])
                return []
            results = data["results"]
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError) as error:
            log.error("Trivia request failed: %s: %s", type(error).__name__, error)
            raise TriviaError("I couldn't reach the trivia people. Try again later.")
        questions = []
        for raw in results:
            try:
                questions.append(read_question(raw))
            except (KeyError, TypeError, ValueError) as error:
                log.warning("Skipped a trivia question: %s", error)
        return questions


class Round(discord.ui.View):
    """One question in a channel. Everyone gets one private answer."""

    def __init__(self, question: Question):
        super().__init__(timeout=None)
        self.question = question
        self.ends = int(time.time()) + ANSWER_SECONDS
        self.over = False
        self.picks: dict[int, tuple[str, int]] = {}  # user ID -> (name, choice)
        for choice in range(len(question.answers)):
            button = discord.ui.Button(
                label=LETTERS[choice], style=discord.ButtonStyle.primary
            )
            button.callback = self._picker(choice)
            self.add_item(button)

    def _picker(self, choice: int):
        async def pick(interaction: discord.Interaction) -> None:
            user = interaction.user
            answer = f"**{LETTERS[choice]}**"
            if self.over:
                reply = "Too late! Time's up."
            elif user.id in self.picks:
                reply = f"You already picked **{LETTERS[self.picks[user.id][1]]}**. No take-backs."
            else:
                name = discord.utils.escape_markdown(user.display_name)
                self.picks[user.id] = (name, choice)
                reply = f"Locked in: {answer}. You'll find out when time's up."
            await interaction.response.send_message(reply, ephemeral=True)

        return pick

    def _heading(self) -> list[str]:
        q = self.question
        level = DIFFICULTIES.get(q.difficulty, q.difficulty)
        return ["🧠 **Trivia**", f"-# {q.category} · {level}", f"### {plain(q.text)}"]

    def asking(self) -> str:
        lines = self._heading()
        lines += [f"**{LETTERS[i]}.** {plain(a)}" for i, a in enumerate(self.question.answers)]
        lines += ["", f"Answer with the buttons! Time's up <t:{self.ends}:R>.", CREDIT]
        return "\n".join(lines)

    def result(self) -> str:
        text = self._result(names)
        if len(text) > 1950:  # Discord allows 2000
            text = self._result(lambda people: f"{len(people)} of you")
        return text

    def _result(self, listed) -> str:
        """Write the result, using `listed` to turn a list of names into text."""
        lines = self._heading()
        for i, answer in enumerate(self.question.answers):
            mark = "✅" if i == self.question.correct else "▪️"
            text = plain(answer)
            lines.append(f"{mark} **{LETTERS[i]}.** " + (
                f"**{text}**" if i == self.question.correct else text
            ))
        right = [n for n, choice in self.picks.values() if choice == self.question.correct]
        wrong = [n for n, choice in self.picks.values() if choice != self.question.correct]
        lines.append("")
        if right:
            lines.append(f"🏆 Got it: {listed(right)}")
        if wrong:
            lines.append(f"❌ Nope: {listed(wrong)}")
        if not self.picks:
            lines.append(random.choice(NOBODY_PLAYED))
        elif not right:
            lines.append(random.choice(NOBODY_RIGHT))
        lines.append(CREDIT)
        return "\n".join(lines)


def plain(text: str) -> str:
    """Show text exactly as written, without Discord formatting it."""
    return discord.utils.escape_markdown(" ".join(text.split()))[:300]


def names(people: list[str]) -> str:
    shown = ", ".join(f"**{name}**" for name in people[:10])
    extra = len(people) - 10
    return f"{shown} and {extra} more" if extra > 0 else shown
