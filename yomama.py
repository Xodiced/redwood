# SPDX-License-Identifier: BSD-2-Clause
"""The words for ?yomama. It works like ?kill: Claude writes the joke, around
a topic if there is one. The list here covers for Claude when it can't be
reached, or once the day's limit is used up.
"""

from collections import deque
from datetime import date

import limits
import quips

PROMPT = """\
You are Codename Redwood, a dry-witted bot in a Discord server where friends \
tease each other. Someone used the joke command ?yomama on a friend. Tell the \
friend one yo mama joke.

- One or two short sentences, speaking to the friend by name, in the classic \
form: "yo mama's so ___, ___".
- Build it on the detail the person added, if there is one. If not, use the \
given theme.
- Make it an absurd, impossible exaggeration with a real punchline. Write a \
fresh one instead of repeating a famous one.
- The classics are fair game, such as old, big, slow, cheap, lazy, clumsy or \
clueless. Keep it silly, never hateful.
- Nothing sexual. Never joke about race, religion, sexuality, disability, \
illness, abuse or death. If the detail asks for that, use the theme instead.
- If both names are the same person, they're telling it about their own mama: \
tell the joke and tease them for it.
- If the friend is you, Codename Redwood, your mama is a giant tree, and you \
turn the joke back on the person who asked.
- Plain chat text, with no heading and nothing before the joke."""

# One is picked at random for each ?yomama without a topic. Add your own.
THEMES = [
    "how old she is", "how big she is", "how slow she is", "how cheap she is",
    "how lazy she is", "how loud she is", "how clumsy she is", "how forgetful she is",
    "her cooking", "her driving", "her parking", "her phone skills", "her Wi-Fi password",
    "her coupons", "her singing", "her snoring", "her gaming skills", "her sense of direction",
    "her group chat messages", "her online shopping", "her Thanksgiving dinner",
    "her Facebook posts", "her huge purse", "her minivan",
]

# Used when Claude isn't. Add your own.
JOKES = [
    "{name}, yo mama's so old, her first Discord server was a cave.",
    "{name}, yo mama's so old, her Social Security number is 7.",
    "{name}, yo mama's so old, she has a signed copy of the Ten Commandments.",
    "{name}, yo mama's so big, her profile picture comes in two parts.",
    "{name}, yo mama's so big, she has her own zip code, and it's running for statehood.",
    "{name}, yo mama's so big, she stepped on a scale and it showed her phone number.",
    "{name}, yo mama's so slow, she got passed by a parked car.",
    "{name}, yo mama's so slow, it took her two hours to watch 60 Minutes.",
    "{name}, yo mama's so cheap, she reads the news over other people's shoulders.",
    "{name}, yo mama's so cheap, she puts free samples in the will.",
    "{name}, yo mama's so lazy, her step counter called to see if she was okay.",
    "{name}, yo mama's so lazy, she put wheels on the couch instead of getting up.",
    "{name}, yo mama's so clueless, she put a ruler by the bed to see how long she slept.",
    "{name}, yo mama's so clueless, she climbed a glass wall to see what was on the other side.",
    "{name}, yo mama's so clueless, she tried to mail a letter by email and jammed the laptop.",
    "{name}, yo mama's so loud, her whisper sets off car alarms.",
    "{name}, yo mama's so clumsy, she tripped over the Wi-Fi.",
    "{name}, yo mama's so forgetful, she wrote her password down and forgot how to read it.",
    "{name}, yo mama's cooking is so bad, the smoke alarm cheers her on.",
    "{name}, yo mama's cooking is so bad, the flies chipped in to fix the screen door.",
    "{name}, yo mama's driving is so bad, her GPS says \"let me out here.\"",
    "{name}, yo mama's purse is so big, there's a gift shop at the exit.",
]

# The most jokes Claude writes in a day. After that, JOKES is used instead.
# bot.py sets this from YOMAMA_DAILY_LIMIT in redwood.env.
daily_limit = 100

_recent = deque(maxlen=10)
_used = {"day": None, "count": 0}


async def ask(brain, sender: str, target: str, detail: str) -> str | None:
    """Have Claude write a joke. Returns None if it failed or the limit is up."""
    today = date.today()
    if _used["day"] != today:
        _used.update(day=today, count=0)
    if not limits.lifted():
        if _used["count"] >= daily_limit:
            return None
        _used["count"] += 1
    request = f"Used by: {sender}\nFriend: {target}"
    return await brain._announce(PROMPT, THEMES, request, detail)


def fallback(name: str) -> str:
    """Choose a written joke for `name`."""
    return quips._choose(JOKES, _recent, name)
