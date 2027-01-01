# SPDX-License-Identifier: BSD-2-Clause
"""?fortune: a fortune cookie, from FreeBSD's own fortune program.

FreeBSD comes with the program but only a file of FreeBSD tips. For the classic
fortunes: pkg install fortune-mod-freebsd-classic
"""

import re

from fastfetch import MAX_LENGTH, _run

COOKIE = "🥠"
TRIES = 5  # how many times to draw again if one is too long for Discord
NOTHING = "The cookie was empty. `fortune` isn't working on my server."


async def report() -> str:
    """A fortune as a Discord message."""
    text = ""
    for _ in range(TRIES):
        # Plain "fortune" fails if the classic fortunes aren't installed, but
        # "all" still finds the tips. Neither picks from the offensive files.
        text = tidy(await _run("fortune") or await _run("fortune", "all"))
        if len(text) <= MAX_LENGTH:
            break
    return to_message(text) if text else NOTHING


def tidy(text: str) -> str:
    """Drop what only a terminal understands."""
    text = re.sub(r".\x08", "", text)  # letters typed over, for bold or underline
    text = re.sub(r"[^\S\n]*\n", "\n", text.expandtabs())
    return re.sub(r"[\x00-\x09\x0b-\x1f\x7f]", "", text).strip("\n")


def to_message(text: str) -> str:
    # A code block keeps poems and signatures lined up. Three backticks would
    # end it early.
    text = text[:MAX_LENGTH].replace("```", "'''")
    return f"{COOKIE}\n```\n{text}\n```"
