# SPDX-License-Identifier: BSD-2-Clause
"""Which Claude model each feature uses.

To change one, edit its line below and restart. Every call uses this file.
Prices are in dollars per million tokens (in / out), as of December 2026.
Names need their version: "claude-sonnet" on its own isn't a model.
When a new version comes out, update its name here once,
and add its price to costs.py so ?costs can count it.
"""

HAIKU = "claude-haiku-5-5"  # $0.10 / $0.50: fastest, for picking and sorting things
SONNET = "claude-sonnet-5-6"  # $2 / $10: better at conversation, humor and nuance

CHAT = SONNET  # @mentions
JOKES = SONNET  # ?kill ?hug ?tickle ?lick ?bonk ?eat ?yomama ?roast
JUDGE = SONNET  # ?judge, which also has to notice when someone isn't joking
TRANSLATE = SONNET  # ?translate, for slang and tone in any language
WORD_OF_THE_DAY = SONNET  # ?wotd, written once a day
WOULD_YOU_RATHER = SONNET  # ?wouldyourather, usually written six at a time
NEWS = HAIKU  # ?news, which only sorts and sums up search results
TEXTREACT = HAIKU  # ?textreact
MEMORIES = HAIKU  # picking out what to remember about people
