"""Levels: people earn XP by chatting, and the XP manager can change it.

Starts from the defaults of two popular bots. Dyno gives 20 to 30 XP a message,
at most once a minute. Arcane also waits a minute, and its default curve asks
for level * 100 + 75 XP to finish each level: 75, then 175, then 275.

Settings in redwood.env, all optional: XP_MIN, XP_MAX, XP_COOLDOWN_SECONDS,
XP_MANAGER_ID and LEVEL_UP_CHANNEL_ID.
"""

import json
import logging
import os
import random
import re
import sys
import time
import unicodedata
from math import isqrt
from pathlib import Path

import aiohttp
import discord

from helpmenu import COLOR

log = logging.getLogger("redwood")

PAGE = 10  # people per ?leaderboard page
MAX_AMOUNT = 10_000_000  # most XP to add or remove at once
MAX_LEVEL = 1000  # highest level ?setlevel accepts
TITLE = "🏆 Leaderboard"
TABLE_WIDTH = 30  # letters across. Much wider and phones break the lines
MANAGER_COMMANDS = {
    "addxp": "?addxp @someone 500",
    "removexp": "?removexp @someone 500",
    "setlevel": "?setlevel @someone 10",
}


def xp_for(level: int) -> int:
    """The total XP it takes to reach a level."""
    return 50 * level * level + 25 * level  # every level * 100 + 75 before it, added up


def level_of(xp: int) -> int:
    """The level someone with this much XP is on. The reverse of xp_for()."""
    return (isqrt(625 + 200 * xp) - 25) // 100


class Levels:
    def __init__(self, bot, file: Path):
        self.bot = bot
        self.file = file
        self.least = whole_number("XP_MIN", 20)
        self.most = whole_number("XP_MAX", 30)
        if self.least > self.most:
            sys.exit("XP_MIN can't be more than XP_MAX")
        self.cooldown = whole_number("XP_COOLDOWN_SECONDS", 60)
        self.manager_id = whole_number("XP_MANAGER_ID", 0)  # 0: nobody
        self.channel_id = whole_number("LEVEL_UP_CHANNEL_ID", 0)  # 0: don't announce levels
        self.earned: dict[int, float] = {}  # user ID -> when they last got XP
        # user ID -> {"name", "xp"}. The name is kept for ?leaderboard, because
        # Discord doesn't tell the bot who everyone is after a restart.
        self.people: dict[int, dict] = self._load()

    async def on_message(self, message: discord.Message) -> None:
        """Give XP for an ordinary message."""
        author = message.author
        if (
            message.guild is None or message.guild.id != self.bot.home_guild.id
            or author.bot or message.is_system() or not self.most
        ):
            return
        now = time.monotonic()
        last = self.earned.get(author.id)
        if last is not None and now - last < self.cooldown:
            return
        self.earned[author.id] = now
        before = self.xp(author.id)
        after = self._set(author, before + random.randint(self.least, self.most))
        await self.celebrate(author, before, after)

    async def celebrate(self, person, before: int, after: int) -> None:
        """Announce it if going from one amount of XP to another is a new level."""
        level = level_of(after)
        if not self.channel_id or level <= level_of(before):
            return
        name = discord.utils.escape_markdown(person.display_name)
        try:
            channel = self.bot.get_channel(self.channel_id) or await self.bot.fetch_channel(
                self.channel_id
            )
            await channel.send(
                f"{name} just leveled up to {level}!",
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except (
            discord.DiscordException, aiohttp.ClientError, TimeoutError, AttributeError
        ) as error:
            log.error("Levels: could not announce a level: %s: %s", type(error).__name__, error)

    # Commands. Each returns what to say.

    def show(self, person) -> str:
        """Handle "?level" and "?level @someone"."""
        if person.bot:
            return "Bots don't earn XP."
        xp = self.xp(person.id)
        if not xp:
            return f"{bold(person.display_name)} hasn't earned any XP yet."
        level = level_of(xp)
        start, end = xp_for(level), xp_for(level + 1)
        place = [user_id for user_id, _ in self.ranking()].index(person.id) + 1
        return (
            f"📈 {bold(person.display_name)} is level **{level}**, #{place} on the leaderboard.\n"
            f"{xp - start:,} of {end - start:,} XP to level {level + 1} ({xp:,} in total)"
        )

    def leaderboard(self, wanted: str, embeds: bool) -> str | discord.Embed:
        """Handle "?leaderboard" and "?leaderboard 2". It's a card if `embeds` are allowed."""
        ranking = self.ranking()
        if not ranking:
            return "Nobody has earned any XP yet. Start talking."
        pages = (len(ranking) + PAGE - 1) // PAGE
        page = parse(wanted) if wanted else 1
        if page is None or not 1 <= page <= pages:
            return f"Pick a page from 1 to {pages}, like `?leaderboard {pages}`."
        first = (page - 1) * PAGE
        people = [person for _, person in ranking[first:first + PAGE]]
        text = table(people, first + 1)
        footer = f"Page {page} of {pages}. See another with ?leaderboard {page % pages + 1}"
        if not embeds:
            return "\n".join([f"**{TITLE}**", text, *([f"-# {footer}"] if pages > 1 else [])])
        card = discord.Embed(title=TITLE, description=text, color=COLOR)
        return card.set_footer(text=footer) if pages > 1 else card

    def is_manager(self, user_id: int) -> bool:
        return bool(self.manager_id) and user_id == self.manager_id

    def manage(self, action: str, user_id: int, target, rest: str) -> str:
        """Handle ?addxp, ?removexp and ?setlevel."""
        if not self.manager_id:
            return "Nobody is the XP manager yet. Set `XP_MANAGER_ID` in redwood.env."
        if not self.is_manager(user_id):
            return "Only the XP manager can do that."
        number = parse(re.sub(r"<@!?\d+>", " ", rest))
        if target is None or number is None:
            return f"Try `{MANAGER_COMMANDS[action]}`"
        if target.bot:
            return "Bots don't earn XP."
        name = bold(target.display_name)
        if action == "setlevel":
            if number > MAX_LEVEL:
                return f"Pick a level from 0 to {MAX_LEVEL:,}."
            xp = self._set(target, xp_for(number))
            done = f"Set {name} to level {number}."
        else:
            if not 1 <= number <= MAX_AMOUNT:
                return f"Pick an amount from 1 to {MAX_AMOUNT:,}."
            before = self.xp(target.id)
            if action == "addxp":
                xp = self._set(target, before + number)
                done = f"Gave {name} {number:,} XP."
            else:
                xp = self._set(target, max(0, before - number))
                done = f"Took {before - xp:,} XP from {name}."
        log.info("Levels: %s used %s %s on %s, now %s XP", user_id, action, number, target.id, xp)
        return f"{done} They're now level **{level_of(xp)}** with {xp:,} XP."

    # Keeping score

    def xp(self, user_id: int) -> int:
        return self.people[user_id]["xp"] if user_id in self.people else 0

    def ranking(self) -> list[tuple[int, dict]]:
        """Everyone with XP, from the highest to the lowest."""
        scored = [entry for entry in self.people.items() if entry[1]["xp"]]
        return sorted(scored, key=lambda entry: -entry[1]["xp"])

    def _set(self, person, xp: int) -> int:
        self.people[person.id] = {"name": person.display_name, "xp": xp}
        self._save()
        return xp

    def _load(self) -> dict[int, dict]:
        try:
            saved = json.loads(self.file.read_text())
            return {
                int(user_id): {"name": str(person["name"]), "xp": max(0, int(person["xp"]))}
                for user_id, person in saved.items()
            }
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
            # Keep the unreadable file, or the next save would wipe everyone's XP.
            spare = self.file.with_name(f"{self.file.name}.broken-{int(time.time())}")
            log.error("Levels: could not read %s, moving it to %s: %s", self.file, spare, error)
            try:
                self.file.replace(spare)
            except OSError as problem:
                sys.exit(f"Could not read or move {self.file}: {problem}")
            return {}

    def _save(self) -> None:
        # Write a new file and swap it in, so a crash can't leave half a list.
        temporary = self.file.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps(self.people))
            temporary.replace(self.file)
        except OSError as error:
            log.error("Levels: could not save %s: %s", self.file, error)


def table(people: list[dict], first: int) -> str:
    """Line people up in columns, numbered from `first`.

    A code block, because an embed's own columns stack up on phones. Names go
    last: emoji and other wide letters in them would push later columns over.
    """
    rows = [("#", "LVL", "XP")]
    rows += [
        (str(place), str(level_of(person["xp"])), f"{person['xp']:,}")
        for place, person in enumerate(people, first)
    ]
    widths = [max(map(len, column)) for column in zip(*rows)]
    room = max(8, TABLE_WIDTH - sum(widths) - 2 * len(widths))
    names = ["NAME", *(fit(person["name"], room) for person in people)]
    lines = [
        "  ".join([*(cell.rjust(width) for cell, width in zip(row, widths)), name])
        for row, name in zip(rows, names)
    ]
    return "\n".join(["```", *lines, "```"])


def fit(name: str, room: int) -> str:
    """Make a name safe for a code block, and cut it to `room` letters across."""
    name = "".join(c for c in name if unicodedata.category(c) not in ("Cc", "Cf"))
    name = " ".join(name.replace("`", "'").split()) or "?"
    if sum(map(letter_width, name)) <= room:
        return name
    while sum(map(letter_width, name)) > room - 1:
        name = name[:-1]
    return name.rstrip() + "…"


def letter_width(letter: str) -> int:
    if unicodedata.combining(letter):
        return 0
    return 2 if unicodedata.east_asian_width(letter) in "WF" else 1


def bold(name: str) -> str:
    return f"**{discord.utils.escape_markdown(name)}**"


def parse(text: str) -> int | None:
    """Read a whole number, such as "1,500", or None if it isn't one."""
    digits = text.strip().replace(",", "")
    return int(digits) if re.fullmatch(r"[0-9]{1,12}", digits) else None


def whole_number(setting: str, default: int) -> int:
    value = os.environ.get(setting, "").strip() or str(default)
    if not re.fullmatch(r"[0-9]{1,20}", value):
        sys.exit(f"{setting} must be a whole number")
    return int(value)
