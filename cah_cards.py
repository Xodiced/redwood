# SPDX-License-Identifier: BSD-2-Clause
"""Cards for ?cah. These are original, written in the style of the party game.

Add more here, or put them in a file called cah_custom.txt next to this one,
one card per line, which updates won't overwrite:

    black: My therapist quit because of ____.
    white: a haunted burrito

Black cards use ____ for each gap (one or two). One without a gap is a question.
White cards must be 100 characters or less.
"""

import logging
from pathlib import Path

log = logging.getLogger("redwood.cah")

BLACK = """
My therapist quit after I described ____ in graphic detail.
The last thing I saw before the lights went out was ____.
Scientists have finally discovered the real cause of ____.
What's that smell coming from under the sheets?
What ruined the wedding and the honeymoon?
I got fired for bringing ____ to the office Christmas party.
Nothing says "I love you" like a surprise ____.
In my will, I'm leaving you ____ and a detailed instruction manual.
Grandma's secret ingredient was always ____.
The aliens came all this way just to experience ____.
What's in the box, and why is it still twitching?
My autobiography will be titled "____: How I Ruined Christmas".
This flight has been delayed because of a passenger with ____.
Dating profile: looking for someone who can handle ____.
The museum's newest exhibit is just ____ under glass with a warning.
What gets me out of bed in the morning with a hard-on?
What keeps me awake at 3 a.m. with one hand under the covers?
Doctors hate him because of one weird trick involving ____.
New from the makers of bad decisions: ____, now in family size.
The school play was canceled after someone brought ____.
I don't have a problem with ____. I can stop any time I want.
Archaeologists were horrified to unearth ____ still warm and sticky.
My landlord says I can't keep ____ in the apartment anymore.
The Olympics have finally added competitive ____ as an event.
What did I find in the back of the fridge that made me hard?
Due to budget cuts, the fire department now relies on ____.
____: it's what's for dinner, and also what I finish on.
The king demands tribute! Bring him ____ and a clean towel.
Breaking news: local man defeated by ____ in public again.
What's my secret superpower that only works when I'm alone?
The haunted house was fine until we got to the room with ____.
I've replaced my entire personality with ____ and a dead stare.
Our server crashed because someone uploaded ____ in 4K.
The Wi-Fi password is ____. Don't ask how I know it.
What would the trees say about what we do against them?
My New Year's resolution is to finally try ____ with strangers.
The support group for people affected by ____ meets in the dark.
Step one: acquire ____. Step two: never speak of it again.
Step one: ____. Step two: ____. Step three: antibiotics.
I went looking for ____, but all I found was ____ and shame.
They said ____ and ____ could never be friends. They were wrong.
In a world ruled by ____, only one hero still believes in ____.
I traded ____ for ____ and I'd do it again in a heartbeat.
First came ____. Then came ____. Now nobody comes to our parties.
The recipe calls for equal parts ____ and ____. Stir carefully.
What's the real reason the dinosaurs died out?
The best man's speech was mostly about ____ and eye contact.
Kids these days, with their loud music and their ____.
The robot uprising began the moment they discovered ____.
My cat judges me for ____ every single night.
What's the worst thing to hear from a surgeon mid-procedure?
What's the worst thing to shout during a moment of silence?
Heaven is just an endless field of ____ and soft lighting.
I survived ____ and all I got was this lousy restraining order.
Dear diary, today I was betrayed by ____ again.
The secret eleventh commandment specifically forbids ____.
What did the witch put in my tea, and why am I leaking?
The mayor promised us roads. Instead we got ____ in every park.
For my last meal, I'd like ____ served with a side of regret.
What finally broke the group chat beyond repair?
The wizard has cursed you with ____ for the next seven years.
Please stop bringing ____ to family dinners. We're begging.
The company's new wellness program is just supervised ____.
What's hiding under the bed, and why is it breathing heavily?
""".strip().splitlines()

WHITE = """
my browser history, narrated by my grandma in church
crying in the self-checkout while making eye contact
a goose that knows what I did last summer
an unreasonable amount of lube and no shame
the last slice of pizza and the war crimes that followed
aggressively eye-contacting a pigeon until it looks away
a wizard who only knows one spell, and it's "creampie"
three raccoons in a trench coat sharing one cigarette
the group chat screenshots that should never see daylight
a very moist handshake that lasts way too long
being ghosted by an actual ghost who still sends nudes
the pure, unfiltered audacity of that man's cock
a suspiciously warm toilet seat at 3 a.m.
my villain origin story involving a locked bathroom stall
emotional support cheese and a lonely hand
a clown who refuses to leave the bed after sex
falling asleep during my own birthday party with my dick out
an apology written by a lawyer and notarized in cum
unsolicited bagpipes and unsolicited dick pics
a mime having a full nervous breakdown mid-blowjob
whatever Kevin is doing in the supply closet again
the crushing weight of unread emails and one leaked video
a single wet sock with mysterious origins and a smell
licking a battery just to feel something again
a pyramid scheme, but with actual pyramids and blood
the forbidden drawer that rattles and moans at night
a swarm of mildly annoyed bees with strong opinions
eating shredded cheese over the sink at 1 a.m. crying
a horse in a job interview who keeps making eye contact
getting absolutely destroyed by a toddler's honesty
accidentally liking a photo from 2011 of my ex naked
an owl that knows too much and won't stop staring at my crotch
a bounce house full of regret and other bodily fluids
the smell of an old gym bag left in the sun for weeks
my mom's Facebook comments under every thirst trap
a cursed PowerPoint presentation that ends with a dick pic
replying all to the entire company with my nudes
a slow clap that never ends and keeps getting louder
the ick, but permanent and genital
a duck wearing a tiny crown and judging my life choices
farting in an elevator and maintaining aggressive eye contact
an ex with a podcast about our sex life in detail
the floor, which is now lava and also sticky with cum
a mustache with its own secret agenda and a taste
unlimited breadsticks and no self-control whatsoever
a hostage situation at a petting zoo that went very wrong
a man named Gary who sells knives and dick from his car
pretending to know about wine while sweating through my pants
a bathtub full of beans and quiet, defeated sobbing
a lifetime supply of mayonnaise and one lonely spoon
my last two brain cells fighting to the death over porn
turning it off and on again while making eye contact
a daemon that refuses to die and keeps sending nudes
an unskippable ad for something deeply personal and wet
a gluten-free tornado of pure sexual chaos
a wedding DJ with unresolved anger and a hard-on
shouting at a printer in a public library mid-orgasm
a ferret with a law degree and a serious vendetta
the ghost of my productivity haunting the hallway naked
a full-size cardboard cutout of my boss in the bedroom
being raised by pigeons with severe boundary issues
a sentient pile of laundry that judges my masturbation habits
an extremely long voice message about my feelings and my cock
the sound of someone chewing with the door open
a midlife crisis on a unicycle in traffic with no pants
an uncle who's "just asking questions" about my sex life
my sleep paralysis demon vacuuming naked
an escape room I never escaped and still live in
a really committed Elvis impersonator in the bathroom mirror
tax fraud, but make it fashion and sticky with lube
a dramatic squirrel with a knife and a hard-on
explaining the joke until the room dies of secondhand shame
a vending machine that wants to fight me specifically
a spider with my car keys and no intention of returning them
pants, but only in theory and never in practice
a duel at dawn over a parking space and dignity
the entire plot of a movie you haven't seen but claim to
a baby with a deep voice and a cigarette
a jar labeled "do not open" that is already open and wet
reckless use of glitter in places glitter shouldn't be
an inflatable crocodile with a dark and wet past
sending "hi" and nothing else for three days after sex
a stolen traffic cone with emotional and sexual attachment
a llama in a neck brace who knows too much about me
the consequences of my own actions, arriving early and hard
a tiny violin playing the saddest song about my sex life
a bag of teeth that used to be mine
my imaginary friend's lawyer sending invoices for emotional damage
an all-you-can-eat buffet, taken as a personal sexual challenge
a magician who can't find the rabbit or his dignity
seventeen browser tabs of extremely poor decisions and porn
a fight in a garden center over a plant and a blowjob
the wrong kind of mushrooms, taken on purpose before sex
a dog that knows what I did and won't stop staring at my crotch
being the oldest person in the nightclub by a full decade
a motivational speech from a seagull with a knife
hiding in the bathroom at a party for forty minutes jerking off
a cult, but the snacks are actually really good and the orgies better
a cape worn for no good reason other than naked
moist towelettes in places they really shouldn't be
a cactus in need of a hug and serious therapy
the sheer disappointment of raisins in a cookie
someone else's trash juice on my shoes and in my mouth
a karaoke machine with only one extremely personal song
stepping on a LEGO in the dark while barefoot and hard
a sword bought at 2 a.m. for "self-defense" and other uses
an emotionally unavailable snowman melting slowly on my dick
three weeks of dirty dishes and one living thing in the sink
a swan that's had enough of everyone's nonsense and dick
a hot dog of unknown origin and extremely questionable temperature
the moment you wave back at someone who wasn't waving at you
a powerful sneeze that ends relationships and hard-ons
my doctor's concerned face when I describe the symptoms
a possum living its best life in my walls and my dreams
a haunted air fryer that whispers filthy things at night
crocs with socks worn with full confidence and no pants
a chainsaw, used responsibly until it wasn't
an angry letter to a cereal company about the prize and my cock
a conspiracy theory about ducks that checks out sexually
the neighbors' wind chimes at 3 a.m. every night
an improv troupe that never breaks character during sex
a monkey with a credit card and no supervision whatsoever
a deeply personal question at the dentist mid-clean
losing a staring contest with a fish in public while hard
a birthday card with no money and a weird sexual message
a tactical nap that lasted six hours and involved cum
a suspicious van full of cakes and no explanation
a trampoline in a thunderstorm with no regrets or clothes
a pirate with imposter syndrome and a rubber sword
the kind of silence that follows a very bad joke about anal
a sausage in a tuxedo for no clear reason other than sex
an elderly man's detailed opinion on highways and my sex life
the world's saddest balloon animal slowly deflating on my face
a knight allergic to horses and also commitment and condoms
a cheese so strong it has legal rights and a lawyer
running from my responsibilities in slow motion with my dick out
a really aggressive hug that lasts too long and gets hard
a bus full of trombonists playing one note forever
a vampire on a juice cleanse who is still thirsty for cock
the thing we agreed never to talk about again after the party
an eagle stealing my sandwich and my dignity
a time traveler who only came for the snacks and the sex
licking the spoon and putting it back in the jar
a goat on the roof watching me masturbate
a password on a sticky note that is also my OnlyFans
lying on the kitchen floor for a bit after a bad orgasm
an octopus with commitment issues and eight hands
the bees, but make them horny
a troll under a very small bridge with a big dick
sweating through a gray T-shirt during a job interview
a jazz funeral for my dignity and my last clean pair of pants
a passive-aggressive note on the fridge about the cum stains
the inside of a clown car after the orgy
an unlicensed theme park built entirely around ____
a badly timed high five that turns into a handjob
a pigeon wearing a bread necklace and staring at my crotch
a 47-step skincare routine that ends with a facial
a goblin with a clipboard checking my browser history
making it weird on purpose during sex
one deeply cursed potato with a face and a hard-on
a fire drill during a nap and a wet dream
a ventriloquist's dummy with opinions about my technique
buying a boat on impulse after a bad breakup
a raccoon in the ceiling watching me jerk off
a lizard person on their lunch break sucking dick
a snack so loud everyone turns around mid-blowjob
a medieval peasant seeing a potato chip for the first time
the big red button that launches the nukes and my orgasm
a sandwich made with malice and extra mayonnaise
a nemesis from elementary school who now has a bigger dick
a mysterious puddle that smells like regret and cum
a houseplant I've been watering that turns out to be plastic
an army of garden gnomes with very small hats and big cocks
a very small gun that shoots compliments and cum
an entire rotisserie chicken in a movie theater during a date
an old tree with a foul mouth and a big wooden dick
lying about reading the terms and conditions before sex
a wolf in an ill-fitting suit with a visible hard-on
a trophy for participation in the worst orgy
a cat walking across the keyboard at the worst possible time
mild peril and major dick
the smell of ambition and onions and sex
a ghost pepper dare that ends in the emergency room
a bucket of eyes (the toy kind, probably) and one real one
soup, but angry and full of cum
a grudge older than most countries and still hard
a parrot repeating my secrets and my safeword
the void, waving back with a middle finger and a hard-on
""".strip().splitlines()


def load() -> tuple[list[str], list[str]]:
    """Return the black and white cards, including any custom ones."""
    black, white = list(BLACK), list(WHITE)
    try:
        lines = Path(__file__).with_name("cah_custom.txt").read_text().splitlines()
    except FileNotFoundError:
        lines = []
    except (OSError, ValueError) as error:
        log.error("Could not read cah_custom.txt: %s", error)
        lines = []
    for number, line in enumerate(lines, 1):
        kind, _, text = line.partition(":")
        kind, text = kind.strip().lower(), " ".join(text.split())
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if kind == "black" and text and len(text) <= 200 and text.count("____") <= 2:
            black.append(text)
        elif kind == "white" and 0 < len(text) <= 100:
            white.append(text)
        else:
            log.warning("Skipped line %d of cah_custom.txt", number)
    return list(dict.fromkeys(black)), list(dict.fromkeys(white))
