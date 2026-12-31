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
from math import isqrt
from pathlib import Path

import aiohttp
import discord

log = logging.getLogger("redwood")

PAGE = 20  # people per ?leaderboard page
MEDALS = {1: " 🥇", 2: " 🥈", 3: " 🥉"}
MAX_AMOUNT = 10_000_000  # most XP to add or remove at once
MAX_LEVEL = 1000  # highest level ?setlevel accepts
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
        # user ID -> {"name", "xp"}. The name isn't shown, but it
        # says who is who when reading the file.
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

    def leaderboard(self, wanted: str) -> str | int:
        """Read the page in "?leaderboard 2". Returns its number, or what to say instead."""
        if not self.ranking():
            return "Nobody has earned any XP yet. Start talking."
        page = parse(wanted) if wanted else 1
        if page is None or not 1 <= page <= self.pages():
            return f"Pick a page from 1 to {self.pages()}, like `?leaderboard {self.pages()}`."
        return page

    def pages(self) -> int:
        return max(1, -(-len(self.ranking()) // PAGE))

    def card(self, guild: discord.Guild, page: int) -> discord.Embed:
        """One page of the leaderboard."""
        first = (page - 1) * PAGE
        # Mentions inside a card don't ping anyone.
        lines = [
            f"{place}. <@{user_id}> {person['xp']:,}xp lvl {level_of(person['xp'])}{MEDALS.get(place, '')}"
            for place, (user_id, person) in enumerate(self.ranking()[first:first + PAGE], first + 1)
        ]
        embed = discord.Embed(
            title=f"Leaderboard for {discord.utils.escape_markdown(guild.name)}",
            description="\n".join(lines) or "Nobody has any XP.",
            color=discord.Color.blurple(),
        )
        return embed.set_footer(text=f"Page {page}/{self.pages()}")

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


class Pages(discord.ui.View):
    """The leaderboard's buttons. The page is read from the message itself, so
    they keep working after the bot restarts."""

    def __init__(self, page: int = 1, pages: int = 1):
        super().__init__(timeout=None)
        self.previous.disabled = page <= 1
        self.number.label = f"Page {page}/{pages}"
        self.next.disabled = page >= pages

    @discord.ui.button(
        label="Previous", style=discord.ButtonStyle.success, custom_id="redwood:leaderboard:previous"
    )
    async def previous(self, interaction: discord.Interaction, _) -> None:
        await self._turn(interaction, -1)

    @discord.ui.button(disabled=True, label="Page", custom_id="redwood:leaderboard:number")
    async def number(self, interaction: discord.Interaction, _) -> None:
        """Only shows the page."""

    @discord.ui.button(
        label="Next", style=discord.ButtonStyle.success, custom_id="redwood:leaderboard:next"
    )
    async def next(self, interaction: discord.Interaction, _) -> None:
        await self._turn(interaction, 1)

    async def _turn(self, interaction: discord.Interaction, step: int) -> None:
        levels = interaction.client.levels
        shown = re.match(r"Page (\d+)/", interaction.message.embeds[0].footer.text)
        pages = levels.pages()
        page = min(max(int(shown[1]) + step, 1), pages)
        await interaction.response.edit_message(
            embed=levels.card(interaction.guild, page), view=Pages(page, pages)
        )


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
