# SPDX-License-Identifier: BSD-2-Clause
"""?stats: how many messages a channel has, and who sent the most.

Discord doesn't tell bots who sent how many, so this reads the channel's whole
history once, which is slow in a big channel. It remembers where it got to, so
after that it only reads what's new, and a restart doesn't start it over.

Messages deleted before they're counted are missed. Ones deleted afterwards
still count.
"""

import asyncio
import json
import logging
from pathlib import Path

import aiohttp
import discord

log = logging.getLogger("redwood.stats")

TOP = 10  # people to list
MEDALS = {1: " 🥇", 2: " 🥈", 3: " 🥉"}
PATIENCE = 8  # seconds to count before saying it'll take a while
SAVE_EVERY = 1000  # messages


class Stats:
    def __init__(self, file: Path):
        self.file = file
        self.counting: set[int] = set()  # channels being counted right now
        # channel ID -> {"last": ID of the last message counted, "done": whether
        # the whole history was ever counted, "bots": messages from bots,
        # "people": {user ID: messages}}
        self.channels: dict[int, dict] = self._load()

    async def command(self, bot, message, before: int) -> None:
        """Handle "?stats". Counts everything up to the message ID `before`."""
        channel = message.channel
        allowed = channel.permissions_for(message.guild.me)
        if not (allowed.read_message_history and allowed.embed_links):
            await bot.say(
                message, "I need the **Read Message History** and **Embed Links** permissions here."
            )
            return
        if channel.id in self.counting:
            await bot.say(
                message,
                f"I'm still counting, {self._total(channel.id):,} messages so far. "
                "I'll post the results here.",
            )
            return
        first_time = not self.channels.get(channel.id, {}).get("done")
        self.counting.add(channel.id)
        task = asyncio.create_task(self._count(channel, before))
        try:
            await bot.while_typing(message, lambda: asyncio.wait({task}, timeout=PATIENCE))
            slow = not task.done()
            if slow:
                why = "I haven't counted this whole channel yet" if first_time else "There's a lot to catch up on"
                await bot.say(message, f"🔢 {why}, so this can take a while. I'll post the results here.")
            problem = await task
        finally:
            task.cancel()  # does nothing if it finished
            self.counting.discard(channel.id)
        if problem:
            await self._answer(bot, message, slow, content=problem)
        else:
            await self._answer(bot, message, slow, embed=self.card(channel))

    async def _answer(self, bot, message, slow: bool, **answer) -> None:
        if not slow:
            await bot.say(message, answer.pop("content", None), **answer)
            return
        # A slash command can only be replied to for 15 minutes, so post it instead.
        try:
            await message.channel.send(allowed_mentions=discord.AllowedMentions.none(), **answer)
        except discord.HTTPException as error:
            log.warning("Could not post stats in #%s: %s", message.channel, error)

    async def _count(self, channel, before: int) -> str | None:
        """Count what's new. Returns what to say if it went wrong."""
        entry = self.channels.setdefault(
            channel.id, {"last": 0, "done": False, "bots": 0, "people": {}}
        )
        seen = 0
        try:
            history = channel.history(
                limit=None, after=discord.Object(entry["last"]), oldest_first=True
            )
            async for message in history:
                if message.id >= before:
                    break
                entry["last"] = message.id
                seen += 1
                if seen % SAVE_EVERY == 0:
                    self._save()
                if message.is_system():
                    continue  # "someone joined", "someone pinned a message" and so on
                if message.author.bot or message.webhook_id:
                    entry["bots"] += 1
                else:
                    people = entry["people"]
                    people[message.author.id] = people.get(message.author.id, 0) + 1
            entry["done"] = True
        except (discord.DiscordException, aiohttp.ClientError, OSError) as error:
            log.warning("Could not count #%s: %s: %s", channel, type(error).__name__, error)
            return "Discord stopped me partway. Try `?stats` again and I'll carry on from there."
        finally:
            self._save()  # also when the bot is stopping
        log.info("Counted %d new messages in #%s", seen, channel)
        return None

    def card(self, channel) -> discord.Embed:
        entry = self.channels[channel.id]
        people = sorted(entry["people"].items(), key=lambda person: -person[1])
        typed = sum(entry["people"].values())
        lines = [f"**{self._total(channel.id):,}** messages: {typed:,} from people, {entry['bots']:,} from bots"]
        if people:
            lines.append("")
        # Mentions inside a card don't ping anyone.
        lines += [
            f"{place}. <@{user_id}> {number:,}{MEDALS.get(place, '')}"
            for place, (user_id, number) in enumerate(people[:TOP], 1)
        ]
        return discord.Embed(
            title=f"Stats for #{discord.utils.escape_markdown(channel.name)}",
            description="\n".join(lines), color=discord.Color.blurple(),
        )

    def _total(self, channel_id: int) -> int:
        entry = self.channels.get(channel_id)
        return entry["bots"] + sum(entry["people"].values()) if entry else 0

    def _load(self) -> dict[int, dict]:
        try:
            return {
                int(channel_id): {
                    "last": int(entry["last"]), "done": bool(entry["done"]), "bots": int(entry["bots"]),
                    "people": {int(user_id): int(n) for user_id, n in entry["people"].items()},
                }
                for channel_id, entry in json.loads(self.file.read_text()).items()
            }
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
            # Nothing is lost: it can all be counted again.
            log.error("Could not read %s, so I'll count again: %s", self.file, error)
            return {}

    def _save(self) -> None:
        # Write a new file and swap it in, so a crash can't leave half of one.
        temporary = self.file.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps(self.channels))
            temporary.replace(self.file)
        except OSError as error:
            log.error("Could not save %s: %s", self.file, error)
