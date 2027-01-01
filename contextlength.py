# SPDX-License-Identifier: BSD-2-Clause
"""?context: how much of this channel's conversation Claude is sent.

Redwood keeps the last few exchanges with him in each channel, and sends them
with every new message so that Claude can follow along. brain.py decides how
many, and this only looks. Claude's token counter is free, so this costs nothing.
"""

import logging
import time

import aiohttp

import brain as brain_module
import models
import privacy

log = logging.getLogger("redwood.contextlength")

COUNTER = "https://api.anthropic.com/v1/messages/count_tokens"
# A conversation has to end with a person, so this is added to what's counted.
NEXT = {"role": "user", "content": "."}

instructions: dict[tuple[str, str], int] = {}  # (model, text) -> tokens, once counted


async def report(brain, channel_id: int) -> str:
    """What ?context says."""
    if brain is None:
        return "I'm not connected to Claude, so I don't remember conversations."
    history = list(brain._recall(channel_id))  # a copy, in case someone talks meanwhile
    last_used = brain.memory.get(channel_id, (0.0, None))[0]
    most = brain_module.MOST_TURNS
    kept = len(history) // 2

    lines = [
        f"🧠 **{kept} of {most}** exchanges remembered in this channel",
        f"`{'█' * kept}{'░' * (most - kept)}`",
    ]
    counted = await count(brain.api_key, history)
    if counted is None:
        lines.append("I couldn't get the token counts from Claude just now.")
    else:
        fixed, talk = counted
        lines += [
            f"**Conversation:** {talk:,} tokens",
            f"**My instructions:** {fixed:,} tokens",
            f"**Sent with each new message:** {fixed + talk:,} tokens, plus the message itself",
        ]
    if history:
        left = brain_module.MEMORY_SECONDS - (time.monotonic() - last_used)
        lines.append(f"If nobody talks to me, I'll forget it all <t:{int(time.time() + left)}:R>.")
    lines.append("-# An exchange is one message to me and my answer. I don't keep the rest of the chat.")
    return "\n".join(lines)


async def count(api_key: str, history: list[dict]) -> tuple[int, int] | None:
    """Tokens in the instructions and in the conversation, or None on failure."""
    # The same instructions as Brain.reply() sends
    system = f"{brain_module.PERSONA}\n\n{privacy.RULE} {privacy.CHAT_RULE}"
    key = (models.CHAT, system)
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            if key not in instructions:
                instructions[key] = await ask(session, api_key, system, [NEXT])
            fixed = instructions[key]
            total = await ask(session, api_key, system, [*history, NEXT]) if history else fixed
    except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError) as error:
        log.warning("Could not count tokens: %s: %s", type(error).__name__, error)
        return None
    return fixed, max(total - fixed, 0)


async def ask(session, api_key: str, system: str, messages: list[dict]) -> int:
    async with session.post(
        COUNTER,
        headers={"Authorization": f"Bearer {api_key}", "anthropic-version": "2026-10-21"},
        json={"model": models.CHAT, "system": system, "messages": messages},
    ) as response:
        if response.status != 200:
            raise ValueError(f"{response.status}: {(await response.text())[:300]}")
        return int((await response.json())["input_tokens"])
