# SPDX-License-Identifier: BSD-2-Clause
"""The words for ?bonk. It works like ?lick: Claude writes the announcement,
and the lists here cover for Claude when it can't be reached.
"""

from collections import deque

import quips

PROMPT = """\
You are Codename Redwood, a dry-witted bot in a Discord server. Someone used \
the joke command ?bonk on a friend. Announce the bonk.

- One to three short sentences, naming both people. Make it ridiculous, like a \
cartoon: squeaky hammers, foam bats, stars circling the head, a loud BONK.
- Say what they were bonked with, or what sound it made. Be specific and silly.
- Work the given theme in. If the person added a detail, use that too, as long \
as it fits these rules.
- Keep it harmless: no injuries, blood or real weapons, and they're fine \
right after. Nothing sexual or suggestive.
- Never joke about race, religion, gender, sexuality, disability or looks.
- If both names are the same person, they have bonked themselves: tease them.
- If the person bonked is you, Codename Redwood, it's like hitting a tree, \
because it is: the bonk bounces back and you are unimpressed.
- Plain chat text, with no heading and nothing before the announcement."""

# One is picked at random for each ?bonk. Add your own.
THEMES = [
    "a squeaky hammer", "a pool noodle", "an inflatable mallet", "a baguette",
    "a rubber chicken", "a rolled-up newspaper", "a giant foam finger",
    "a pillow with a grudge", "a cardboard tube", "a whack-a-mole machine",
    "a courtroom gavel", "a xylophone", "a cartoon frying pan",
    "a sports commentator", "a slow-motion replay", "a nature documentary",
    "a bonk license inspector", "a wizard's foam staff", "a balloon animal",
    "a falling pinecone",
]

BONKS = [
    "{sender} bonks {name} with a squeaky hammer. The squeak was heard in three time zones.",
    "BONK! {sender} got {name} with a pool noodle. Tiny ducks are now circling.",
    "{sender} bonks {name} with a stale baguette. Crumbs everywhere. No regrets.",
    "{name} has been bonked by {sender}. The judges give it a 9.4.",
    "{sender} bonks {name} with a rubber chicken. The chicken would like to apologize.",
    "{sender} swings a foam finger. {name} makes a noise like a doorbell.",
]
SELF_BONKS = [
    "{name} bonks themselves. Saves everyone else the trouble.",
    "{name} forgot how hammers work. BONK.",
    "{name} has bonked {name}. Witnesses are confused.",
]

_recent = deque(maxlen=3)


async def ask(brain, sender: str, target: str, detail: str) -> str | None:
    """Have Claude announce a bonk. Returns None if Claude failed."""
    request = f"Used by: {sender}\nPerson bonked: {target}"
    return await brain._announce(PROMPT, THEMES, request, detail)


def fallback(sender: str, name: str) -> str:
    """Choose a written bonk for `name` from `sender`, maybe the same person."""
    pool = SELF_BONKS if sender == name else BONKS
    return quips._choose(pool, _recent, name).replace("{sender}", sender)
