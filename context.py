# SPDX-License-Identifier: BSD-2-Clause
"""Explains messages to Claude, which only gets text.

Many of Redwood's answers are embeds or pictures with no ordinary text, such as
?locationshow. This turns any message into words, so that when someone replies
to one, Claude knows what they're talking about. New commands need nothing
extra to work with this.
"""

import logging
import re

import discord

log = logging.getLogger("redwood.context")

LONGEST = 1200  # characters used to describe one message


def describe(message) -> str:
    """Put everything in a message into words, or return "" if it's empty."""
    text = getattr(message, "clean_content", "").strip()
    return ". ".join(part for part in (f'"{text}"' if text else "", extras(message)) if part)


def extras(message) -> str:
    """Put everything except a message's ordinary text into words."""
    parts = []
    pictures = 0
    for embed in getattr(message, "embeds", []):
        words = [embed.title, embed.description]
        words += [f"{field.name}: {field.value}" for field in embed.fields]
        words.append(embed.footer.text)
        words = [plain(word) for word in words if word]
        if words:
            parts.append(f"a card saying: {' | '.join(words)}")
        pictures += bool(embed.image or embed.thumbnail)
    for file in getattr(message, "attachments", []):
        kind = file.content_type or ""
        if kind.startswith("image/"):
            note = f" ({file.description})" if file.description else ""
            parts.append(f"a picture called {file.filename}{note}")
            pictures += 1
        else:
            parts.append(f"a file called {file.filename}")
    parts += [f"a sticker called {s.name}" for s in getattr(message, "stickers", [])]
    if pictures:
        parts.append("Only the description is included here, so don't guess what a picture shows")
    return ". ".join(parts)


def plain(text: str) -> str:
    """Drop link addresses and extra spaces, which would waste room."""
    return " ".join(re.sub(r"\[(.+?)\]\((?:<[^>]*>|[^)]*)\)", r"\1", text).split())


def shorten(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


async def fetch(message) -> object | None:
    """Return the message that `message` replies to, or None."""
    link = message.reference
    if link is None or link.message_id is None:
        return None
    if link.resolved is not None:
        return link.resolved
    try:
        return await message.channel.fetch_message(link.message_id)
    except discord.HTTPException as error:
        log.info("Could not fetch a message being replied to: %s", error)
        return None


async def replying_to(bot, message, limit: int = LONGEST) -> str:
    """Explain what `message` replies to, for Claude. Returns "" if nothing."""
    original = await fetch(message)
    if original is None or not hasattr(original, "author"):
        return ""  # not a reply, or the original was deleted
    if original.author.id != bot.user.id:
        name = original.author.display_name
        about = describe(original) or "something with no text"
        return f"(replying to {name}'s message: {shorten(about, limit)})"

    # Claude is sent its own recent replies anyway, so don't pay to repeat one.
    said = original.content.strip()
    known = bot.brain.remembers(message.channel.id, said) if bot.brain else None
    if known == "last":
        return "(replying to your last message)"
    if known:
        return f'(replying to your earlier message that starts "{shorten(said, 80)}")'

    about = (describe(original) or "something with no text").rstrip(".")
    asked = bot.asked.get(original.id)  # slash commands
    if asked is None:
        command = await fetch(original)
        words = getattr(command, "clean_content", "").strip()
        if words.startswith("?"):
            asked = words
    if asked:
        asked = f' You posted it to answer the command "{shorten(asked, 200)}".'
    return f"(replying to your message: {shorten(about, limit)}.{asked or ''})"
