# SPDX-License-Identifier: BSD-2-Clause
"""The starboard: reposts a message once enough people react to it with ⭐.

Set STARBOARD_CHANNEL_ID in redwood.env to switch it on. A star from whoever
wrote the message doesn't count, and neither do stars from bots.
STARBOARD_STARS is how many stars it takes, 4 if it isn't set.
"""

import json
import logging
import os
import sys
from pathlib import Path

import aiohttp
import discord

log = logging.getLogger("redwood")

STAR = "⭐"
DEFAULT_STARS = 4
MAX_LENGTH = 2000  # Discord's limit for one message


class Starboard:
    def __init__(self, bot, channel_id: int, file: Path):
        self.bot = bot
        self.channel_id = channel_id
        self.file = file  # remembers what was reposted, so nothing goes up twice
        self.needed = stars_needed()
        self.posted = self._load()
        self.busy: set[int] = set()  # messages being checked right now
        self.again: set[int] = set()  # those that got another star meanwhile

    async def on_star(self, payload: discord.RawReactionActionEvent) -> None:
        """Handle any new reaction, including on messages from before a restart."""
        key = payload.message_id
        if (
            str(payload.emoji) != STAR or payload.guild_id is None
            or payload.channel_id == self.channel_id or key in self.posted
        ):
            return
        if key in self.busy:
            self.again.add(key)
            return
        self.busy.add(key)
        try:
            while True:
                self.again.discard(key)
                await self._check(payload)
                if key in self.posted or key not in self.again:
                    break
        except (discord.DiscordException, aiohttp.ClientError, TimeoutError) as error:
            log.error("Starboard: could not repost a message: %s: %s", type(error).__name__, error)
        finally:
            self.busy.discard(key)
            self.again.discard(key)

    async def _check(self, payload: discord.RawReactionActionEvent) -> None:
        source = await self._channel(payload.channel_id)
        message = await source.fetch_message(payload.message_id)
        if message.is_system() or await count_stars(message, self.needed) < self.needed:
            return
        board = await self._channel(self.channel_id)
        if board.guild.id != payload.guild_id:
            log.error("Starboard: STARBOARD_CHANNEL_ID is in a different server")
            return
        if reason := why_not(source, board):
            log.info("Starboard: skipped message %s: %s", message.id, reason)
            return
        await self._repost(message, board)
        self.posted.add(message.id)
        self._save()

    async def _channel(self, channel_id: int):
        return self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)

    async def _repost(self, message: discord.Message, board) -> None:
        # A forwarded message keeps what it says in a snapshot.
        said = message.message_snapshots[0] if message.message_snapshots else message
        files, links = await collect(said.attachments, board.guild.filesize_limit)
        links += [sticker.url for sticker in said.stickers]
        if message.poll:
            links.insert(0, f"📊 {message.poll.question}")

        name = discord.utils.escape_markdown(await author_name(message))
        header = f"{STAR} **{name}** in {message.channel.mention} ([see the original]({message.jump_url}))"
        ending = "".join(f"\n{link}" for link in links)
        room = MAX_LENGTH - len(header) - 1
        ending = ending if len(ending) <= room else ""
        room -= len(ending)
        text = said.content if len(said.content) <= room else said.content[:room - 1] + "…"
        await board.send(
            f"{header}\n{text}{ending}",
            files=files,
            # Link previews come back by themselves, so copy only bots' own cards.
            embeds=[embed for embed in said.embeds if embed.type == "rich"][:10]
            if message.author.bot else [],
            allowed_mentions=discord.AllowedMentions.none(),  # don't ping anyone again
        )

    def _load(self) -> set[int]:
        try:
            return set(json.loads(self.file.read_text()))
        except FileNotFoundError:
            return set()
        except (OSError, ValueError, TypeError) as error:
            log.error("Starboard: could not read %s, starting a new list: %s", self.file, error)
            return set()

    def _save(self) -> None:
        # Write a new file and swap it in, so a crash can't leave half a list.
        temporary = self.file.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps(sorted(self.posted)))
            temporary.replace(self.file)
        except OSError as error:
            log.error("Starboard: could not save %s: %s", self.file, error)


def stars_needed() -> int:
    """How many stars it takes, from STARBOARD_STARS in redwood.env."""
    value = os.environ.get("STARBOARD_STARS", "").strip() or str(DEFAULT_STARS)
    if not value.isdecimal() or int(value) < 1:
        sys.exit("STARBOARD_STARS must be a whole number, 1 or more")
    return int(value)


async def count_stars(message: discord.Message, needed: int) -> int:
    """How many people starred a message, not counting its author or bots. Gives
    0 without asking Discord who they are if there can't be enough."""
    reaction = next((r for r in message.reactions if str(r.emoji) == STAR), None)
    if reaction is None or reaction.count < needed:
        return 0
    people = set()
    # Discord lists normal and super reactions separately.
    for kind, count in (
        (discord.ReactionType.normal, reaction.normal_count),
        (discord.ReactionType.burst, reaction.burst_count),
    ):
        if count:
            async for person in reaction.users(type=kind):
                if not person.bot and person.id != message.author.id:
                    people.add(person.id)
    return len(people)


def why_not(source, board) -> str | None:
    """Why a channel's messages must stay off the starboard, or None if they can go up."""
    if isinstance(source, discord.Thread) and source.is_private():
        return "it's in a private thread"
    if source.is_nsfw() and not board.is_nsfw():
        return "its channel is age-restricted and the starboard isn't"
    for role in board.guild.roles:
        if (
            not role.is_bot_managed()
            and board.permissions_for(role).view_channel
            and not source.permissions_for(role).view_channel
        ):
            return f"the {role.name} role can see the starboard but not that channel"
    return None


async def author_name(message: discord.Message) -> str:
    """The author's nickname here, which a fetched message doesn't include."""
    author = message.author
    if isinstance(author, discord.User) and message.webhook_id is None:
        try:
            author = await message.guild.fetch_member(author.id)
        except discord.HTTPException:
            pass  # they left
    return author.display_name


async def collect(attachments, limit: int) -> tuple[list[discord.File], list[str]]:
    """Download attachments to post again. Any that are too big become links."""
    files, links = [], []
    for attachment in attachments:
        if attachment.size <= limit:
            try:
                files.append(await attachment.to_file(spoiler=attachment.is_spoiler()))
                limit -= attachment.size
                continue
            except (discord.DiscordException, aiohttp.ClientError, TimeoutError) as error:
                log.warning("Starboard: could not download a file: %s: %s", type(error).__name__, error)
        link = f"📎 [{attachment.filename}]({attachment.url})"
        links.append(f"||{link}||" if attachment.is_spoiler() else link)
    return files, links
