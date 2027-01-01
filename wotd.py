# SPDX-License-Identifier: BSD-2-Clause
"""The word of the day for ?wotd.

The words and definitions are the list below. Claude adds the pronunciation,
origin, examples and so on, once a day, and the result is saved so everyone
sees the same entry. Without Claude, people still get the word and definition.
"""

import asyncio
import json
import logging
import random
import time
from datetime import date
from pathlib import Path

import models
from brain import AMERICAN

log = logging.getLogger("redwood.wotd")

RETRY_SECONDS = 10 * 60  # after Claude fails, before asking for the same word again

# Add your own as: word | part of speech | definition
WORDS = """
absquatulate | verb | to leave abruptly or in a hurry
acersecomic | noun | a person whose hair has never been cut
acnestis | noun | the part of the back between the shoulder blades that an animal can't reach to scratch
adumbrate | verb | to outline or foreshadow something vaguely
agelast | noun | a person who never laughs
aglet | noun | the small tip on the end of a shoelace
alacrity | noun | brisk and cheerful readiness
anfractuous | adjective | winding, twisting or intricate
antediluvian | adjective | ridiculously old-fashioned; literally, from before the biblical flood
apocryphal | adjective | widely told but of doubtful truth
apophenia | noun | the tendency to see meaningful patterns in unrelated things
apotheosis | noun | the highest point of something; also, elevation to the rank of a god
apricity | noun | the warmth of the sun in winter
arcanum | noun | a secret or mystery known only to a few
assiduous | adjective | showing great care and persistence
atavistic | adjective | relating to something ancient or ancestral that reappears
avuncular | adjective | kind and friendly, like an uncle
bailiwick | noun | a person's area of skill, interest or authority
bathos | noun | a sudden drop from the serious to the silly
bibulous | adjective | very fond of drinking alcohol
bloviate | verb | to speak at length in a pompous, empty way
borborygmus | noun | the rumbling sound made by the stomach or intestines
brobdingnagian | adjective | gigantic
bumbershoot | noun | an umbrella
cacoethes | noun | an irresistible urge to do something unwise
cachinnate | verb | to laugh loudly
callipygian | adjective | having well-shaped buttocks
callow | adjective | young, inexperienced and immature
cantankerous | adjective | bad-tempered and argumentative
capricious | adjective | given to sudden changes of mood or behavior
catawampus | adjective | askew, crooked or out of line
chthonic | adjective | relating to the underworld
circumlocution | noun | using many words where few would do
clinquant | adjective | glittering with gold or tinsel
collywobbles | noun | stomach pain or queasiness, often from nerves
concatenate | verb | to link things together in a chain or series
contumelious | adjective | scornfully insulting and insolent
coruscate | verb | to flash or sparkle
crapulous | adjective | feeling ill from too much eating or drinking
crepuscular | adjective | relating to twilight, or active at that time
cromulent | adjective | acceptable or adequate, used humorously
cryptozoology | noun | the search for animals whose existence is unproven
curmudgeon | noun | a bad-tempered, difficult person
cynosure | noun | a person or thing that is the center of attention
defenestrate | verb | to throw someone or something out of a window
deipnosophist | noun | a person skilled in dinner-table conversation
deleterious | adjective | causing harm or damage
desultory | adjective | lacking a plan, purpose or enthusiasm
diaphanous | adjective | light, delicate and see-through
didactic | adjective | intended to teach, often in a preachy way
dilettante | noun | someone who dabbles in a subject without real commitment
discombobulate | verb | to confuse or disconcert someone
doryphore | noun | someone who takes pleasure in pointing out small mistakes
ebullient | adjective | cheerful and full of energy
eldritch | adjective | weird, sinister or ghostly
eleemosynary | adjective | relating to or dependent on charity
enervate | verb | to drain of energy or strength
ephemeral | adjective | lasting for a very short time
equanimity | noun | calmness, especially in a difficult situation
ersatz | adjective | being an inferior imitation or substitute
erudite | adjective | having or showing great learning
esculent | adjective | fit to be eaten
estivate | verb | to spend a hot or dry period in a dormant state
exiguous | adjective | very small in amount
expiate | verb | to make amends for a wrong
fanfaronade | noun | arrogant or boastful talk
farrago | noun | a confused mixture
fastidious | adjective | very attentive to accuracy, detail or cleanliness
fatuous | adjective | silly and pointless
flibbertigibbet | noun | a frivolous, flighty or overly talkative person
floccinaucinihilipilification | noun | the act of judging something to be worthless
frangible | adjective | easily broken
fugacious | adjective | tending to disappear or fade quickly
funambulist | noun | a tightrope walker
fustian | noun | pompous or pretentious speech or writing
gallimaufry | noun | a confused jumble of things
gargalesthesia | noun | the sensation caused by being tickled
garrulous | adjective | excessively talkative, especially about trivial things
gasconade | noun | extravagant boasting
gewgaw | noun | a showy thing that is useless or worthless
gobemouche | noun | a gullible person who believes anything
gongoozler | noun | someone who idly watches activity, originally on a canal
grandiloquent | adjective | pompous or extravagant in language or style
gregarious | adjective | fond of company
grommet | noun | a ring that reinforces a hole in thin material
halcyon | adjective | calm, peaceful and happy, usually of the past
hebetude | noun | the state of being dull or lethargic
hircine | adjective | relating to or resembling a goat
horripilation | noun | the bristling of hair on the skin from cold or fear; goosebumps
iconoclast | noun | a person who attacks cherished beliefs or institutions
idiosyncratic | adjective | peculiar to one individual
ignominious | adjective | deserving or causing public disgrace
imbroglio | noun | an extremely confused or complicated situation
inchoate | adjective | just begun and not fully formed
indefatigable | adjective | tireless and persistent
ineffable | adjective | too great or extreme to be put into words
ineluctable | adjective | impossible to avoid or resist
insouciant | adjective | showing a casual lack of concern
interrobang | noun | a punctuation mark combining a question mark and an exclamation mark
invective | noun | harsh, abusive or highly critical language
jejune | adjective | naive and simplistic, or dull
jentacular | adjective | relating to breakfast
kakistocracy | noun | government by the worst or least qualified people
kerfuffle | noun | a commotion or fuss
lachrymose | adjective | tearful, or inclined to weep
laconic | adjective | using very few words
lambent | adjective | glowing or flickering with a soft light
legerdemain | noun | skillful trickery; sleight of hand
limerence | noun | the state of being infatuated with someone
logorrhea | noun | a tendency to talk far too much
loquacious | adjective | tending to talk a great deal
lucubration | noun | study or writing done late at night
lugubrious | adjective | looking or sounding sad and dismal, often exaggeratedly
macrosmatic | adjective | having a well-developed sense of smell
mawkish | adjective | sentimental in a feeble or sickly way
mellifluous | adjective | sweet and smooth to hear
mendacious | adjective | not telling the truth
mercurial | adjective | subject to sudden changes of mood
meretricious | adjective | attractive on the surface but with no real value
misanthrope | noun | a person who dislikes humankind
mondegreen | noun | a misheard phrase that takes on a new meaning, especially in a song
mumpsimus | noun | a person who stubbornly sticks to an error after being corrected
myrmidon | noun | a follower who carries out orders without question
natiform | adjective | shaped like buttocks
nefarious | adjective | wicked or criminal
nepenthe | noun | something that brings forgetfulness of sorrow
nibling | noun | a niece or nephew
nudiustertian | adjective | relating to the day before yesterday
obdurate | adjective | stubbornly refusing to change one's mind
obfuscate | verb | to make something unclear or hard to understand
obsequious | adjective | obedient or attentive to an excessive degree
obstreperous | adjective | noisy and difficult to control
omphaloskepsis | noun | contemplation of one's own navel
oneiric | adjective | relating to dreams
opprobrium | noun | harsh public criticism or disgrace
oscitancy | noun | the act of yawning; drowsiness
otiose | adjective | serving no practical purpose
palimpsest | noun | a manuscript written over earlier, partly erased writing; something with visible layers of its past
panacea | noun | a supposed cure for everything
pandiculation | noun | stretching and yawning at the same time
paroxysm | noun | a sudden attack or outburst
parsimonious | adjective | very unwilling to spend money
pauciloquent | adjective | using few words when speaking
peregrinate | verb | to travel or wander from place to place
perfidious | adjective | deceitful and untrustworthy
perfunctory | adjective | done with minimal effort or thought
perspicacious | adjective | having a ready insight; shrewd
pertinacious | adjective | holding firmly to an opinion or course of action
petrichor | noun | the pleasant smell of rain on dry ground
philtrum | noun | the groove between the nose and the upper lip
phlegmatic | adjective | calm and not easily excited
pogonotrophy | noun | the growing of a beard
poltroon | noun | an utter coward
prestidigitation | noun | magic tricks performed with the hands
pulchritudinous | adjective | beautiful
punctilious | adjective | showing great attention to detail or correct behavior
pusillanimous | adjective | lacking courage; timid
quagmire | noun | an awkward or dangerous situation; also, soft boggy ground
querulous | adjective | complaining in a petulant way
quidnunc | noun | an inquisitive, gossipy person
quixotic | adjective | extremely idealistic and impractical
quotidian | adjective | ordinary or everyday
rambunctious | adjective | uncontrollably exuberant
recalcitrant | adjective | stubbornly uncooperative
recondite | adjective | little known; obscure
redoubtable | adjective | formidable, especially as an opponent
rodomontade | noun | boastful or inflated talk
sagacious | adjective | wise and showing good judgment
sanguine | adjective | optimistic, especially in a bad situation
sardonic | adjective | grimly mocking or cynical
scurrilous | adjective | making scandalous claims to damage someone's reputation
sesquipedalian | adjective | given to using long words; also, having many syllables
smellfungus | noun | a person who finds fault with everything
snollygoster | noun | a shrewd, unprincipled person, especially a politician
solecism | noun | a grammatical mistake, or a breach of good manners
somnambulist | noun | a sleepwalker
soporific | adjective | tending to cause sleep
stentorian | adjective | extremely loud and powerful, of a voice
sternutation | noun | the act of sneezing
susurrus | noun | a whispering or rustling sound
sybaritic | adjective | fond of luxury and pleasure
sycophant | noun | a person who flatters the powerful to gain advantage
taciturn | adjective | reserved and saying little
tatterdemalion | noun | a person in ragged clothing
temerity | noun | reckless boldness
tergiversate | verb | to be evasive, or to switch sides
tittynope | noun | a small quantity of something left over
truculent | adjective | eager to argue or fight
ultracrepidarian | noun | someone who gives opinions on things they know nothing about
umbrageous | adjective | giving shade; also, quick to take offense
unctuous | adjective | excessively flattering in an oily, insincere way
usufruct | noun | the right to use and profit from someone else's property without damaging it
uxorious | adjective | having great or excessive fondness for one's wife
vellichor | noun | the strange wistfulness of used bookstores
velleity | noun | a wish too weak to lead to any action
verisimilitude | noun | the appearance of being true or real
vicissitude | noun | a change of circumstances, usually for the worse
vituperate | verb | to blame or insult someone in strong language
vociferous | adjective | expressing opinions loudly and forcefully
widdershins | adverb | in a counterclockwise direction
xeric | adjective | relating to or adapted to a very dry environment
yclept | adjective | by the name of; called
zeugma | noun | a figure of speech where one word applies to two others in different senses
"""

PROMPT = """\
You are writing the word of the day for a Discord server. You are given a \
word, its part of speech and its definition. Reply with only a JSON object \
with these keys:

- "pronunciation": an easy respelling with the stressed syllable in capitals, \
such as "pet-ri-KOR"
- "ipa": the pronunciation in IPA, between slashes
- "origin": one to three sentences on where the word comes from and roughly \
when it entered English
- "usage": one or two sentences on tone and when people use it
- "examples": a list of two natural example sentences using the word
- "synonyms": a list of up to four words or short phrases
- "antonyms": a list of up to three, or an empty list if none make sense
- "related": a list of up to three related forms, or an empty list
- "fact": one interesting, true sentence about the word
- "redwood": one sentence in the voice of Redwood, a theatrical, foul-mouthed \
old tree, using the word correctly to insult the readers in general. No slurs, \
nothing sexual, and nothing about race, religion, gender, sexuality or \
disability.

Keep the whole reply under 1,300 characters, or it will be cut off.

Accuracy matters more than anything else. Stick to the definition given. If \
an origin is uncertain or disputed, say so, and never invent a date, a source \
or a story. Use an empty string for anything you aren't confident about.

Give the usual American pronunciation. """ + AMERICAN

TEXT_KEYS = ("pronunciation", "ipa", "origin", "usage", "fact", "redwood")
LIST_KEYS = ("examples", "synonyms", "antonyms", "related")


def load_words() -> dict[str, tuple[str, str]]:
    """Return word -> (part of speech, definition)."""
    words = {}
    for line in WORDS.strip().splitlines():
        parts = [part.strip() for part in line.split("|")]
        if len(parts) == 3 and all(parts):
            words[parts[0]] = (parts[1], parts[2])
        elif line.strip():
            log.warning("Skipped a word of the day that isn't in 3 parts: %s", line)
    return words


class WordOfTheDay:
    def __init__(self, file: Path):
        self.file = file
        self.words = load_words()
        self.day = ""
        self.word = ""
        self.details: dict | None = None  # None until Claude has written them
        self.failed = None  # when Claude last failed to write them
        self.used: list[str] = []
        self._lock = asyncio.Lock()
        self._load()

    async def text(self, brain) -> str:
        """Return today's entry. `brain` is the Claude connection, or None."""
        async with self._lock:  # so two people asking at once make one request
            today = date.today().isoformat()
            if self.day != today or self.word not in self.words:
                self._pick()
                self.day = today
                self._save()
            waiting = self.failed is not None and time.monotonic() - self.failed < RETRY_SECONDS
            if self.details is None and brain is not None and not waiting:
                self.details = await self._ask(brain)
                if self.details is not None:
                    self._save()
                elif not brain.used_up():
                    self.failed = time.monotonic()
            return self._format()

    def _pick(self) -> None:
        fresh = [word for word in self.words if word not in self.used]
        if not fresh:  # every word has had a turn, so start again
            self.used = []
            fresh = list(self.words)
        self.word = random.choice(fresh)
        self.used.append(self.word)
        self.details = self.failed = None

    async def _ask(self, brain) -> dict | None:
        kind, definition = self.words[self.word]
        request = f"Word: {self.word}\nPart of speech: {kind}\nDefinition: {definition}"
        answer = await brain._complete(
            PROMPT, [{"role": "user", "content": request}], models.WORD_OF_THE_DAY
        )
        if answer is None:
            return None
        try:
            data = json.loads(answer[answer.index("{"): answer.rindex("}") + 1])
        except ValueError:
            log.warning("Claude's word of the day wasn't valid JSON: %.200s", answer)
            return None
        # Keep only what was asked for, at a sensible length.
        details: dict = {}
        for key in TEXT_KEYS:
            value = data.get(key)
            details[key] = value.strip()[:350] if isinstance(value, str) else ""
        for key in LIST_KEYS:
            value = data.get(key)
            items = value if isinstance(value, list) else []
            details[key] = [i.strip()[:200] for i in items if isinstance(i, str) and i.strip()][:4]
        return details

    def _format(self) -> str:
        kind, definition = self.words[self.word]
        lines = ["📖 **Word of the day**", f"## {self.word}"]
        d = self.details
        if d is None:
            return "\n".join([*lines, f"*{kind}*", f"**Meaning:** {definition}"])
        sound = " · ".join(part for part in (d["pronunciation"], d["ipa"]) if part)
        lines.append(f"*{kind}*" + (f" · {sound}" if sound else ""))
        lines.append(f"**Meaning:** {definition}")
        if d["usage"]:
            lines.append(f"**When to use it:** {d['usage']}")
        if d["examples"]:
            lines.append("**Examples:**")
            lines += [f"- {example}" for example in d["examples"][:2]]
        for key in ("synonyms", "antonyms", "related"):
            if d[key]:
                title = "Related words" if key == "related" else key.capitalize()
                lines.append(f"**{title}:** {', '.join(d[key])}")
        if d["origin"]:
            lines.append(f"**Origin:** {d['origin']}")
        if d["fact"]:
            lines.append(f"**Fun fact:** {d['fact']}")
        if d["redwood"]:
            lines.append(f"\n🌲 *\"{d['redwood']}\"*")
        # Drop whole lines from the end if it's somehow too long for Discord.
        while len("\n".join(lines)) > 1950:
            lines.pop()
        return "\n".join(lines)

    def _load(self) -> None:
        try:
            data = json.loads(self.file.read_text())
            details = data["details"]
            if details is not None and set(details) != {*TEXT_KEYS, *LIST_KEYS}:
                details = None
            self.used = [str(word) for word in data["used"]]
            self.day, self.word, self.details = str(data["day"]), str(data["word"]), details
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError) as error:
            log.error("Could not read the word of the day: %s", error)

    def _save(self) -> None:
        temporary = self.file.with_suffix(".tmp")
        data = {
            "day": self.day, "word": self.word, "details": self.details, "used": self.used
        }
        try:
            temporary.write_text(json.dumps(data))
            temporary.replace(self.file)
        except OSError as error:
            log.error("Could not save the word of the day: %s", error)
