# SPDX-License-Identifier: BSD-2-Clause
"""The words for ?tickle. It works like ?hug: Claude writes the announcement,
and the lists here cover for Claude when it can't be reached.
"""

from collections import deque

import quips

PROMPT = """\
You are Codename Redwood, a dry-witted bot in a Discord server. Someone used \
the command ?tickle on a friend. Announce the tickling.

- One to three short sentences, naming both people. Make it ridiculous and \
over the top, with the friend helpless with laughter.
- Work the given theme in. If the person added a detail, use that too, as long \
as it fits these rules.
- Keep it friendly and silly, like siblings messing around: nothing romantic, \
flirty or sexual. Stick to feet, ribs, armpits, necks and noses.
- Never joke about race, religion, gender, sexuality, disability or looks.
- If both names are the same person, they are trying to tickle themselves, \
which famously doesn't work: tease them.
- If the person tickled is you, Codename Redwood, insist that trees aren't \
ticklish, then lose your composure completely.
- Plain chat text, with no heading and nothing before the announcement."""

# One is picked at random for each ?tickle. Add your own.
THEMES = [
    "a single feather", "an army of kittens", "a feather duster",
    "a military operation", "a nature documentary", "a sports commentator",
    "an octopus with free time", "a very serious scientist",
    "a surprise attack from behind the couch", "a caterpillar convention",
    "a wrestling match", "a courtroom trial", "snorting with laughter",
    "a rogue car wash", "a makeup brush", "a hostage negotiation over snacks",
    "a slow-motion replay", "squeaking like a dog toy", "a ticklish ghost",
    "a safety inspection",
]

TICKLES = [
    "{sender} tickles {name} until they make a noise only dogs can hear.",
    "{sender} deploys one feather. {name} surrenders immediately.",
    "{sender} goes for the ribs! {name} is on the floor. Medics are laughing too.",
    "{sender} tickles {name}, who snorts loudly and will never live it down.",
    "{name} claimed they weren't ticklish. {sender} has disproved this. Twice.",
    "{sender} tickles {name}'s feet. The squeal has been reported to air traffic control.",
]
SELF_TICKLES = [
    "{name} tries to tickle themselves. Nothing happens. Everyone saw.",
    "{name} is tickling themselves and pretending it's working.",
    "Science says you can't tickle yourself, {name}. Thanks for checking.",
]

_recent = deque(maxlen=3)


async def ask(brain, sender: str, target: str, detail: str) -> str | None:
    """Have Claude announce a tickle. Returns None if Claude failed."""
    request = f"Used by: {sender}\nPerson tickled: {target}"
    return await brain._announce(PROMPT, THEMES, request, detail)


def fallback(sender: str, name: str) -> str:
    """Choose a written tickle for `name` from `sender`, maybe the same person."""
    pool = SELF_TICKLES if sender == name else TICKLES
    return quips._choose(pool, _recent, name).replace("{sender}", sender)
