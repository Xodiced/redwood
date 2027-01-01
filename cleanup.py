# SPDX-License-Identifier: BSD-2-Clause
"""?cleanup: deletes someone's last 50 messages in the channel it's used in.

Whoever uses it needs the Manage Messages permission there, and so does Redwood.
"""

import logging
from datetime import timedelta

import discord

log = logging.getLogger("redwood.cleanup")

MOST = 50  # messages to delete
LOOK_BACK = 2000  # messages to look through, from everyone, to find them
# Discord only deletes messages in bulk if they're under 14 days old. The
# hour to spare is for messages that would turn 14 days old meanwhile.
BULK_AGE = timedelta(days=14) - timedelta(hours=1)


def why_not(channel, author, me) -> str | None:
    """Why `author` can't use this in `channel`, or None if they can."""
    if not channel.permissions_for(author).manage_messages:
        return "Only people with the **Manage Messages** permission here can use that."
    mine = channel.permissions_for(me)
    if not (mine.manage_messages and mine.read_message_history):
        return "I need the **Manage Messages** and **Read Message History** permissions here."
    return None


async def find(channel, person_id: int, before) -> list[discord.Message]:
    """Someone's last messages from before the command, newest first."""
    found = []
    async for message in channel.history(limit=LOOK_BACK, before=before):
        # Discord doesn't allow deleting some of its own notices.
        if (
            message.author.id != person_id or message.is_system()
            or message.type is discord.MessageType.thread_starter_message
        ):
            continue
        found.append(message)
        if len(found) == MOST:
            break
    return found


async def clean(channel, person, asked_by, before) -> str:
    """Delete someone's last messages, and return what to say about it."""
    name = discord.utils.escape_markdown(person.display_name)
    deleted = 0
    try:
        found = await find(channel, person.id, before)
        if not found:
            return f"I couldn't find any recent messages from **{name}** in this channel."
        cutoff = discord.utils.utcnow() - BULK_AGE
        recent = [message for message in found if message.created_at > cutoff]
        if len(recent) > 1:
            await channel.delete_messages(
                recent, reason=f"?cleanup by {asked_by} ({asked_by.id})"
            )
            deleted = len(recent)
        # The rest have to go one at a time, which is slower.
        for message in found[deleted:]:
            try:
                await message.delete()
            except discord.NotFound:
                continue  # somebody else got to it first
            deleted += 1
    except discord.HTTPException as error:
        log.warning("Could not clean up #%s: %s", channel, error)
        return f"Discord stopped me partway. I deleted {count(deleted)} from **{name}**."
    log.info("%s deleted %d messages from %s in #%s", asked_by, deleted, person, channel)
    return f"🧹 Deleted {count(deleted)} from **{name}**."


def count(number: int) -> str:
    return f"{number} message{'' if number == 1 else 's'}"
