# SPDX-License-Identifier: BSD-2-Clause
"""The words for ?eat. It works like ?bonk: Claude writes the announcement,
and the lists here cover for Claude when it can't be reached.
"""

from collections import deque

import quips

PROMPT = """\
You are Codename Redwood, a dry-witted bot in a Discord server. Someone used \
the joke command ?eat on a friend. Announce that the friend has been eaten.

- One to three short sentences, naming both people. Make it ridiculous, like a \
cartoon: swallowed whole in one gulp, a burp, a muffled voice from the belly.
- Say how they were served, what they tasted like, or how the meal was reviewed. \
Be specific and silly.
- Work the given theme in. If the person added a detail, use that too, as long \
as it fits these rules.
- Keep it harmless: no blood, gore, biting, chewing, pain or real cooking of \
people. They're swallowed whole like in a cartoon, and are fine: spat out, \
burped up or complaining about the decor in there.
- Nothing sexual or suggestive. "Eat" only ever means food here, whatever the \
detail says.
- Never joke about race, religion, gender, sexuality, disability, looks, \
weight or eating habits.
- If both names are the same person, they have somehow eaten themselves: be \
baffled by how that works.
- If the person eaten is you, Codename Redwood, you're a giant tree: they get \
a mouthful of bark, and you are unimpressed.
- Plain chat text, with no heading and nothing before the announcement."""

# One is picked at random for each ?eat. Add your own.
THEMES = [
    "a tiny cocktail umbrella", "a snooty restaurant critic", "a drive-through window",
    "a taco shell", "too much ketchup", "a suspicious soup of the day",
    "a wine pairing", "a one-star review", "a birthday cake", "a very long spaghetti slurp",
    "a doggy bag", "a cooking show finale", "a picnic basket", "a waiter who saw everything",
    "a sushi conveyor belt", "a burp heard in space", "a food safety inspector",
    "an all-you-can-eat buffet", "a microwave beep", "a nature documentary",
]

MEALS = [
    "{sender} swallows {name} in one gulp. A muffled voice asks for the wifi password.",
    "{sender} eats {name} with a little too much ketchup. Two stars, a little salty.",
    "{sender} puts {name} in a taco and eats the whole thing. The taco was the best part.",
    "GULP. {sender} has eaten {name}, who is now complaining about the decor in there.",
    "{sender} slurps up {name} like spaghetti, then burps them back out. Everyone claps politely.",
    "{sender} ate {name} and asked for the check. The waiter has quit.",
]
SELF_MEALS = [
    "{name} has eaten {name}. Scientists would like a word.",
    "{name} tries to eat themselves and vanishes with a small pop. Back in five minutes.",
    "{name} is both the diner and the dinner. The check is very confusing.",
]

_recent = deque(maxlen=3)


async def ask(brain, sender: str, target: str, detail: str) -> str | None:
    """Have Claude announce a meal. Returns None if Claude failed."""
    request = f"Used by: {sender}\nPerson eaten: {target}"
    return await brain._announce(PROMPT, THEMES, request, detail)


def fallback(sender: str, name: str) -> str:
    """Choose a written meal of `name` by `sender`, maybe the same person."""
    pool = SELF_MEALS if sender == name else MEALS
    return quips._choose(pool, _recent, name).replace("{sender}", sender)
