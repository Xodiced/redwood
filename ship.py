# SPDX-License-Identifier: BSD-2-Clause
"""The matchmaking for ?ship. The picture comes from shipimage.py."""

import hashlib
import random
import re

# (lowest percent, comments). Add your own.
VERDICTS = [
    (100, ["Perfect match. I'm disgusted. Book the venue. 💍",
           "100%. The prophecy is fulfilled."]),
    (85, ["Get a room. A treehouse, if you must. 🌳",
          "Everyone already knew. Everyone.",
          "I give it a decade and three dogs."]),
    (65, ["There's something here. Don't ruin it by talking.",
          "Promising! One of you should probably text first.",
          "Strong sitcom couple energy."]),
    (45, ["Could go either way. Flip a coin: `?flipacoin`",
          "Good friends who'd be awful roommates.",
          "It's not a yes. It's not a no. It's a shrug."]),
    (25, ["You'd argue about how to load a dishwasher until one of you left.",
          "I've seen better chemistry in a puddle.",
          "Maybe just wave at each other from a distance."]),
    (1, ["This would end in a restraining hedge. 🌿",
         "I've met fires I'd trust more than this.",
         "No. For the good of the forest, no."]),
    (0, ["Zero. I didn't even know it went that low.",
         "0%. Please stay on opposite sides of the server."]),
]
ALONE = [
    "Self-love is important. Slightly awkward, but important.",
    "Finally, someone who understands you.",
]
WITH_REDWOOD = [
    "I'm flattered, but I'm 2,000 years old and made of wood.",
    "It would never work. I can't leave the forest.",
]


def score(first: int, second: int) -> int:
    """A love percentage that's always the same for the same two people."""
    if first == second:
        return 100
    pair = f"{min(first, second)}+{max(first, second)}"
    return int.from_bytes(hashlib.sha256(pair.encode()).digest()[:8], "big") % 101


def couple_name(first: str, second: str) -> str:
    """Mash two names together, such as Sam and Alex into "Saex"."""
    one, two = (max(re.findall(r"[^\W_]+", n) or [n], key=len) for n in (first, second))
    name = one[: (len(one) + 1) // 2] + two[len(two) // 2:].lower()
    return name[:40]


def bar(percent: int) -> str:
    filled = round(percent / 10)
    return "❤️" * filled + "🖤" * (10 - filled)


def comment(percent: int) -> str:
    return next(random.choice(lines) for lowest, lines in VERDICTS if percent >= lowest)
