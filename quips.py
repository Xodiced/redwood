# SPDX-License-Identifier: BSD-2-Clause
"""What Redwood says. Edit freely, then restart.

ROASTS cover for Claude on ?roast. They don't know what the person said, so a
roast has to work on anyone.

KILLS, HUGS and LICKS are for ?kill, ?hug and ?lick, and are used only when
Claude can't be reached. {sender} is whoever typed the command. SELF_HUGS are for people who
?hug themselves, and SELF_LICKS for people who ?lick themselves.

The rest are replies to @mentions, also used when Claude can't be reached. Each category has trigger words and replies. The first category with a matching
word wins. Anything unmatched gets a QUESTION reply if it contains a "?", and a
GENERAL one if not. {name} becomes the person's display name.
"""

import random
import re
from collections import deque

CATEGORIES = [
    (
        [
            "who made you", "who created you", "who built you", "who coded you",
            "who programmed you", "who wrote you", "who developed you",
            "who designed you", "who made this bot",
            "who created this bot", "who made redwood", "who created redwood",
            "who is your creator", "who's your creator", "who’s your creator",
            "who is your developer", "who's your developer", "who’s your developer",
        ],
        [
            "I was created by Xodice.",
            "Xodice created me.",
            "That would be Xodice, my creator.",
        ],
    ),
    (
        ["thanks", "thank you", "thx", "ty", "cheers"],
        [
            "You're welcome, {name}. I'll add it to your tab.",
            "No problem. I was just standing here anyway. Tree thing.",
            "Gratitude accepted. Sunlight and water also accepted.",
        ],
    ),
    (
        ["bad bot", "stupid", "dumb", "useless", "shut up", "you suck"],
        [
            "I've survived log rotation, {name}. I'll survive this.",
            "My bark is worse than my bite, and yours is worse than both.",
            "Noted, and filed directly to /dev/null.",
            "Bold words from someone within falling distance.",
        ],
    ),
    (
        ["good bot", "love you", "awesome", "best bot", "nice job"],
        [
            "Stop it, {name}, you'll make me turn fall colors.",
            "I know. But do go on.",
            "Screenshotting this for my performance review.",
        ],
    ),
    (
        ["good night", "goodnight", "bye", "gn", "see ya"],
        [
            "Sleep well, {name}. I'll be here. I'm always here.",
            "Leaving already? I'd walk you out, but: roots.",
            "Bye! I'll try not to become sentient while you're gone.",
        ],
    ),
    (
        ["hello", "hi", "hey", "yo", "sup", "good morning", "howdy"],
        [
            "Oh good, {name}'s here. Now it's a forest.",
            "Hey {name}. I was in the middle of photosynthesizing, but sure.",
            "Hello! You've reached Redwood. Please leaf a message.",
            "Greetings, tiny fast-moving creature.",
        ],
    ),
]

QUESTION = [
    "I've consulted my rings. The answer is 'ask someone else'.",
    "Great question, {name}. Too bad about who you asked.",
    "Short answer: no. Long answer: nooooooooo.",
    "Yes. Wait, what was the question?",
    "Have you tried turning it off and planting it again?",
    "That's classified. It's in the codename.",
    "I could tell you, but it would take 800 years.",
]

GENERAL = [
    "You rang, {name}?",
    "I'm a daemon, not a miracle worker.",
    "If a bot gets pinged in a forest and nobody's around, can I ignore it?",
    "I was having a great idle loop until you showed up.",
    "Fascinating, {name}. I'm rooted to the spot.",
    "I'd turn over a new leaf, but I'm a conifer.",
    "Let me log that under 'things {name} says'. It's a big file.",
    "I have 99 processes and this just became one.",
    "Bold of you to assume I was listening.",
    "Codename Redwood, at your service. Terms and conditions apply.",
]

ROASTS = [
    "{name}, I've seen saplings with more developed arguments.",
    "Everyone be nice to {name}. They typed that all by themselves.",
    "{name} types like the keyboard owes them money.",
    "I've been alive for one deploy and I'm already tired of {name}.",
    "Somewhere, a tree is working hard to make oxygen for {name}. It deserves an apology.",
    "And with that, {name} has lowered the property value of this channel.",
    "Thanks {name}, I'll have that message framed and hung in the basement.",
    "{name}, that message could have been a silence.",
    "I ran {name}'s message through a spellchecker and it asked for a day off.",
    "Reading {name}'s messages is my cardio. I hate cardio.",
    "{name} has entered their villain era. The villain is grammar.",
    "I'd explain why that's wrong, {name}, but I only live to 2,000.",
    "{name} brings so much to this chat. Mostly notifications.",
    "I've got log files with more personality than {name}. Shorter, too.",
    "Congratulations {name}, that was almost a point.",
    "{name} is proof you can have fast internet and slow loading.",
    "Nobody panic, {name} is just thinking out loud. It'll be over soon.",
    "If {name} were a process, I'd have sent SIGKILL by now.",
    "10/10 confidence, {name}. We'll talk about the other scores later.",
    "I'm made of wood and even I felt how stiff that was, {name}.",
]

KILLS = [
    "{sender} signed {name} up for every newsletter on Earth. {name} was crushed by the unsubscribe forms.",
    "{name} was defeated by {sender}'s trained goose. The goose has no regrets.",
    "{sender} dropped a cartoon piano on {name}. It was out of tune, which was the real tragedy.",
    "{name} accepted {sender}'s invite to a quick meeting. That was four years ago. Nobody has seen {name} since.",
    "{sender} told {name} a pun so bad that {name}'s soul filed for relocation.",
    "{name} was turned into a decorative garden gnome by {sender}. Property values went up.",
]

HUGS = [
    "{sender} hugs {name} so hard that a nearby squirrel feels better about its day.",
    "{sender} wraps {name} in a hug rated for hurricane-force winds.",
    "{name} has received one (1) hug from {sender}. No returns, no refunds.",
    "{sender} hugs {name}. Somewhere, a grumpy cat almost smiles.",
    "{sender} deploys a hug to {name}. Zero downtime, no rollback needed.",
    "{sender} gives {name} the kind of hug usually reserved for airport arrivals.",
]

SELF_HUGS = [
    "Come here, {name}. This one's from me. Watch out for the bark.",
    "{name} gets a hug from the whole forest.",
    "One hug for {name}, courtesy of a very old tree with very long branches.",
]

LICKS = [
    "{sender} licks {name} like a golden retriever who just heard the front door.",
    "{sender} licks {name}. Tasting notes: static electricity, potato chips, mild regret.",
    "{sender} licks {name} and gets stuck, like a tongue on a frozen flagpole.",
    "{name} has been licked by {sender}. By playground law, {name} is now {sender}'s property.",
    "{sender} gives {name} one long, slow-motion giraffe lick. {name}'s hair will never recover.",
    "{sender} licks {name} and rates it two stars. Needs salt.",
]

SELF_LICKS = [
    "{name} licks their own elbow. Scientists are furious.",
    "{name} is grooming themselves like a cat. Everyone act normal.",
    "{name} licked themselves and has a review: 'could use seasoning'.",
]

_recent_roasts = deque(maxlen=8)
_recent_licks = deque(maxlen=3)
_recent_hugs = deque(maxlen=3)
_recent_kills = deque(maxlen=3)
_recent = deque(maxlen=4)  # avoids repeating the last few replies


def _pool(text: str) -> list[str]:
    for words, replies in CATEGORIES:
        pattern = r"\b(?:" + "|".join(map(re.escape, words)) + r")\b"
        if re.search(pattern, text, re.IGNORECASE):
            return replies
    return QUESTION if "?" in text else GENERAL


def pick(text: str, name: str) -> str:
    """Choose a reply to `text`, written by someone called `name`."""
    return _choose(_pool(text), _recent, name)


def roast(name: str) -> str:
    """Choose a roast for someone called `name`."""
    return _choose(ROASTS, _recent_roasts, name)


def kill(sender: str, name: str) -> str:
    """Choose a cartoon demise for `name`, caused by `sender`."""
    return _choose(KILLS, _recent_kills, name).replace("{sender}", sender)


def hug(sender: str, name: str) -> str:
    """Choose a hug for `name` from `sender`, who may be the same person."""
    pool = SELF_HUGS if sender == name else HUGS
    return _choose(pool, _recent_hugs, name).replace("{sender}", sender)


def lick(sender: str, name: str) -> str:
    """Choose a lick for `name` from `sender`, who may be the same person."""
    pool = SELF_LICKS if sender == name else LICKS
    return _choose(pool, _recent_licks, name).replace("{sender}", sender)


def _choose(pool: list[str], recent: deque, name: str) -> str:
    fresh = [line for line in pool if line not in recent] or pool
    choice = random.choice(fresh)
    recent.append(choice)
    # replace(), not format(), so stray braces in a quip can't crash the bot
    return choice.replace("{name}", name)
