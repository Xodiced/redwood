# SPDX-License-Identifier: BSD-2-Clause
"""?say: repeats someone's words as if Redwood had said them himself.

The words go up as a normal message, not a reply, and the "?say" message is
deleted, which needs the Manage Messages permission. Without it, that message
just stays. Only the manager, MANAGER_ID in redwood.env, can use this.
"""

import logging

import discord

log = logging.getLogger("redwood.say")

MAX_LENGTH = 2000  # Discord's limit for one message
USAGE = "What should I say? Try `?say hello`"


def why_not(words: str) -> str | None:
    """Why `words` can't be said, or None if they can."""
    if not words:
        return USAGE
    if len(words) > MAX_LENGTH:
        return f"That's too long for me. I can manage {MAX_LENGTH:,} characters."
    return None


async def repeat(channel, author, words: str) -> str | None:
    """Say it. Returns what went wrong, or None if it worked."""
    try:
        sent = await channel.send(words, allowed_mentions=discord.AllowedMentions.none())
    except discord.HTTPException as error:
        log.warning("Could not post in #%s: %s", channel, error)
        return "Discord wouldn't let me say that."
    log.info("%s (%s) had me say message %s in #%s", author, author.id, sent.id, channel)
    return None


async def remove(message: discord.Message) -> None:
    """Delete the "?say" message, if that's allowed."""
    if message.attachments:
        return  # only the words were repeated, so don't lose the files
    if not message.channel.permissions_for(message.guild.me).manage_messages:
        return
    try:
        await message.delete()
    except discord.HTTPException as error:
        log.warning("Could not delete a ?say message in #%s: %s", message.channel, error)
