# SPDX-License-Identifier: BSD-2-Clause
"""Slash versions of the "?" commands.

build() makes one for every entry in bot.COMMANDS. Each runs the same code as
its "?" version, by passing it a Request, which stands in for a chat message.
"""

import re
from types import SimpleNamespace
from typing import Literal, Optional

import discord
from discord import app_commands

from helpmenu import CATEGORIES as HELP_CATEGORIES
from levels import MAX_AMOUNT, MAX_LEVEL
from moderation import Refused, read_length
from trivia import CATEGORIES

# Only the person who used the slash command sees the answer. For /say, that's
# so nobody else sees who used it.
PRIVATE = {"costs", "say", "warnings"}

Topic = app_commands.Range[str, 1, 200]
Prompt = app_commands.Range[str, 1, 1000]
Category = Literal[tuple(sorted(CATEGORIES))]
HelpCategory = Literal[tuple(HELP_CATEGORIES)]


class Request:
    """A slash command dressed up as a message, so existing code can use it."""

    reference = None  # the message being replied to. run() can set it
    type = discord.MessageType.default

    def __init__(self, interaction: discord.Interaction, people: list[discord.Member]):
        self.interaction = interaction
        self.author = interaction.user
        self.channel = interaction.channel
        self.guild = interaction.guild
        self.mentions = people
        self.replied = False
        self.typed = ""  # the command, as someone would type it

    async def reply(self, content: str | None = None, *, mention_author=None, view=None, **extras):
        """Answer the command. Works like Message.reply()."""
        self.replied = True
        if content is not None:
            extras["content"] = content
        if view is not None:
            extras["view"] = view
        sent = await self.interaction.followup.send(wait=True, **extras)
        self.interaction.client.remember_command(sent.id, self.typed)
        return sent


async def run(
    interaction: discord.Interaction, action: str, rest: str = "",
    *people: discord.Member | None, reply_to: int | None = None,
) -> None:
    """Run a command as if it had been typed in chat, mentioning `people`.
    `reply_to` is the ID of a message in this channel to reply to."""
    bot = interaction.client
    request = Request(interaction, [person for person in people if person])
    if reply_to:
        request.reference = SimpleNamespace(message_id=reply_to, resolved=None)
    problem = None
    if interaction.guild is None or interaction.channel is None:
        problem = "That only works in a server channel."
    elif not request.channel.permissions_for(request.guild.me).send_messages:
        problem = "I'm not allowed to talk in this channel."
    elif not bot.moderating(action, request) and bot.quip_limit.get_bucket(request).get_tokens() < 1:
        # The "?" version stays silent here, but a slash command must answer.
        problem = "Slow down! Try again in a few seconds."
    if problem:
        await interaction.response.send_message(problem, ephemeral=True)
        return

    # Discord wants an answer within 3 seconds, so say "thinking" first. The
    # pop-up boxes need to be told to; slash commands do it anyway.
    await interaction.response.defer(thinking=True, ephemeral=action in PRIVATE)
    names = {i: await name_of(request.guild, int(i)) for i in re.findall(r"<@!?(\d+)>", rest)}
    clean = re.sub(r"<@!?(\d+)>", lambda m: names[m[1]], rest)
    shown = " ".join(f"@{person.display_name}" for person in request.mentions)
    request.typed = " ".join(f"/{action} {shown} {clean}".split())
    rest = " ".join([*(f"<@{person.id}>" for person in request.mentions), rest])
    try:
        await bot.run_command(request, action, rest.strip(), clean.strip())
    finally:
        if not request.replied:
            # Games post their own message, so clear the "thinking" one.
            try:
                await interaction.delete_original_response()
            except discord.HTTPException:
                pass


async def name_of(guild: discord.Guild, user_id: int) -> str:
    """Turn a mention typed into a text box into a name."""
    try:
        member = guild.get_member(user_id) or await guild.fetch_member(user_id)
    except discord.HTTPException:
        return "someone"
    return f"@{member.display_name}"


# How each kind of command is filled in. The kind is the third part of an entry
# in bot.COMMANDS. Every function returns the callback for one command.

def nothing(action: str):
    async def callback(interaction: discord.Interaction) -> None:
        await run(interaction, action)

    return callback


def person_and_detail(action: str):
    @app_commands.describe(person="Who to pick", detail="Anything to work in, if you like")
    async def callback(
        interaction: discord.Interaction, person: discord.Member,
        detail: Optional[Topic] = None,
    ) -> None:
        await run(interaction, action, detail or "", person)

    return callback


def person(action: str):
    @app_commands.describe(person="Who to pick")
    async def callback(interaction: discord.Interaction, person: discord.Member) -> None:
        await run(interaction, action, "", person)

    return callback


def maybe_person(action: str):
    @app_commands.describe(person="Who to look up. Leave it out for yourself")
    async def callback(
        interaction: discord.Interaction, person: Optional[discord.Member] = None
    ) -> None:
        await run(interaction, action, "", person)

    return callback


def person_and_amount(action: str):
    @app_commands.describe(person="Who to pick", amount="How much XP")
    async def callback(
        interaction: discord.Interaction, person: discord.Member,
        amount: app_commands.Range[int, 1, MAX_AMOUNT],
    ) -> None:
        await run(interaction, action, str(amount), person)

    return callback


def person_and_level(action: str):
    @app_commands.describe(person="Who to pick", level="Their new level. 0 starts them over")
    async def callback(
        interaction: discord.Interaction, person: discord.Member,
        level: app_commands.Range[int, 0, MAX_LEVEL],
    ) -> None:
        await run(interaction, action, str(level), person)

    return callback


def memory(action: str):
    @app_commands.describe(
        number="Which one, from /memories", everything="Or all of them",
        person="Someone else, if you're the manager",
    )
    async def callback(
        interaction: discord.Interaction, number: Optional[app_commands.Range[int, 1, 1000]] = None,
        everything: Optional[Literal["everything"]] = None,
        person: Optional[discord.Member] = None,
    ) -> None:
        await run(interaction, action, everything or str(number or ""), person)

    return callback


Reason = app_commands.Range[str, 1, 300]


def person_and_reason(action: str):
    @app_commands.describe(person="Who to pick", reason="Why, if you like")
    async def callback(
        interaction: discord.Interaction, person: discord.Member, reason: Optional[Reason] = None
    ) -> None:
        await run(interaction, action, reason or "", person)

    return callback


def anyone_and_reason(action: str):
    """Like person_and_reason, but takes people who aren't in the server."""
    @app_commands.describe(person="Who to pick, or the user ID of someone who left", reason="Why, if you like")
    async def callback(
        interaction: discord.Interaction, person: discord.User, reason: Optional[Reason] = None
    ) -> None:
        await run(interaction, action, reason or "", person)

    return callback


def person_time_and_reason(action: str):
    @app_commands.describe(
        person="Who to pick", time="Like 10m, 2h or 1d. Leave it out for an hour", reason="Why, if you like"
    )
    async def callback(
        interaction: discord.Interaction, person: discord.Member,
        time: Optional[app_commands.Range[str, 1, 40]] = None, reason: Optional[Reason] = None,
    ) -> None:
        # The "?" version takes other words as the reason, but here it's a typo.
        try:
            if time and (read_length(time.strip())[0] is None or read_length(time.strip())[1]):
                raise Refused("I can't read that time. Try `10m`, `2h` or `1d`.")
        except Refused as error:
            await interaction.response.send_message(str(error), ephemeral=True)
            return
        # Always send a time and a comma, so one in the reason can't be taken for it.
        await run(interaction, action, f"{time or '1h'}, {reason or ''}".strip(" ,"), person)

    return callback


def warning(action: str):
    @app_commands.describe(
        person="Who to pick", number="Which one, from /warnings", everything="Or all of them"
    )
    async def callback(
        interaction: discord.Interaction, person: discord.User,
        number: Optional[app_commands.Range[int, 1, 10000]] = None,
        everything: Optional[Literal["everything"]] = None,
    ) -> None:
        await run(interaction, action, everything or str(number or ""), person)

    return callback


def banned_person(action: str):
    @app_commands.describe(person="Their username or user ID")
    async def callback(
        interaction: discord.Interaction, person: app_commands.Range[str, 1, 100]
    ) -> None:
        await run(interaction, action, person)

    return callback


def slow_time(action: str):
    @app_commands.describe(time="Like 30s, 5m or off. Leave it out to see what it is now")
    async def callback(
        interaction: discord.Interaction, time: Optional[app_commands.Range[str, 1, 40]] = None
    ) -> None:
        await run(interaction, action, time or "")

    return callback


def page(action: str):
    @app_commands.describe(page="Leave it out for the top 20")
    async def callback(
        interaction: discord.Interaction, page: Optional[app_commands.Range[int, 1, 1000]] = None
    ) -> None:
        await run(interaction, action, str(page or ""))

    return callback


def text(action: str):
    @app_commands.describe(text="What or where")
    async def callback(interaction: discord.Interaction, text: Prompt) -> None:
        await run(interaction, action, text)

    return callback


def words(action: str):
    @app_commands.describe(words="What I should say")
    async def callback(
        interaction: discord.Interaction, words: app_commands.Range[str, 1, 2000]
    ) -> None:
        await run(interaction, action, words)

    return callback


def subject_and_message(action: str):
    @app_commands.describe(
        subject="What the emojis should be about",
        message="A link to the message: its menu > Copy Message Link. Leave it out for the last one",
    )
    async def callback(
        interaction: discord.Interaction, subject: app_commands.Range[str, 1, 100],
        message: Optional[app_commands.Range[str, 1, 200]] = None,
    ) -> None:
        try:
            chosen = message_id(message, interaction.channel_id) if message else None
        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)
            return
        await run(interaction, action, subject, reply_to=chosen)

    return callback


def message_id(link: str, channel_id: int) -> int:
    """Read a message's ID from its link, or from the bare ID. Raises
    ValueError, with something to tell the person, if it can't be used."""
    link = link.strip().strip("<>")
    if re.fullmatch(r"[0-9]{15,20}", link):
        return int(link)
    parts = re.fullmatch(
        r"https?://(?:\w+\.)?discord(?:app)?\.com/channels/[0-9]+/([0-9]{15,20})/([0-9]{15,20})/?", link
    )
    if parts is None:
        raise ValueError(
            "That's not a message link. Open the message's menu and pick **Copy Message Link**."
        )
    if int(parts[1]) != channel_id:
        raise ValueError("That message is in another channel. Use the command over there.")
    return int(parts[2])


def host(action: str):
    @app_commands.describe(host="A domain or IP address, like example.com")
    async def callback(
        interaction: discord.Interaction, host: app_commands.Range[str, 1, 300]
    ) -> None:
        await run(interaction, action, host)

    return callback


def topic(action: str):
    @app_commands.describe(topic="What it should be about, if you like")
    async def callback(
        interaction: discord.Interaction, topic: Optional[Topic] = None
    ) -> None:
        await run(interaction, action, topic or "")

    return callback


def category(action: str):
    @app_commands.describe(category="Leave it out for anything")
    async def callback(
        interaction: discord.Interaction, category: Optional[Category] = None
    ) -> None:
        await run(interaction, action, category or "")

    return callback


def help_topic(action: str):
    @app_commands.describe(category="Go straight to one part of the menu")
    async def callback(
        interaction: discord.Interaction, category: Optional[HelpCategory] = None
    ) -> None:
        await run(interaction, action, category or "")

    return callback


def opponent(action: str):
    @app_commands.describe(
        person="Who to play. Leave it out to play Redwood", option="End the running game"
    )
    async def callback(
        interaction: discord.Interaction, person: Optional[discord.Member] = None,
        option: Optional[Literal["stop"]] = None,
    ) -> None:
        if option:
            await run(interaction, action, option)
        else:
            await run(interaction, action, "", person)

    return callback


def quit_or_stop(action: str):
    @app_commands.describe(option="Leave or end the running game")
    async def callback(
        interaction: discord.Interaction, option: Optional[Literal["quit", "stop"]] = None
    ) -> None:
        await run(interaction, action, option or "")

    return callback


def battleship_move(action: str):
    @app_commands.describe(
        fire="A square to fire at, like b7", person="Who to challenge. Leave it out to play Redwood",
        option="Anything else",
    )
    async def callback(
        interaction: discord.Interaction, fire: Optional[app_commands.Range[str, 2, 5]] = None,
        person: Optional[discord.Member] = None,
        option: Optional[Literal["rules", "skip", "quit", "stop"]] = None,
    ) -> None:
        await run(interaction, action, option or fire or "", person)

    return callback


def risk_move(action: str):
    @app_commands.describe(
        move="What to do. Leave it out to see the map or start a game",
        details="Where, and how many: brazil 3, or india from china",
    )
    async def callback(
        interaction: discord.Interaction,
        move: Optional[Literal[
            "place", "attack", "move", "end", "land", "cards", "trade", "map", "rules",
            "join", "bot", "start", "skip", "quit", "stop",
        ]] = None,
        details: Optional[app_commands.Range[str, 1, 100]] = None,
    ) -> None:
        await run(interaction, action, f"{move or ''} {details or ''}".strip())

    return callback


def monopoly_move(action: str):
    @app_commands.describe(
        move="What to do. Leave it out to see the board or start a game",
        details="What and how much: maple 2, or maple, 50 for honey hill",
        person="Who to trade with",
    )
    async def callback(
        interaction: discord.Interaction,
        move: Optional[Literal[
            "roll", "buy", "auction", "bid", "pass", "build", "sell", "mortgage", "redeem", "trade",
            "accept", "decline", "assets", "look", "map", "rules", "join", "bot", "start", "skip",
            "quit", "stop",
        ]] = None,
        details: Optional[app_commands.Range[str, 1, 200]] = None,
        person: Optional[discord.Member] = None,
    ) -> None:
        await run(interaction, action, f"{move or ''} {details or ''}".strip(), person)

    return callback


def stop_only(action: str):
    @app_commands.describe(option="End the running game")
    async def callback(
        interaction: discord.Interaction, option: Optional[Literal["stop"]] = None
    ) -> None:
        await run(interaction, action, option or "")

    return callback


def fighters(action: str):
    @app_commands.describe(
        person="Name only them to fight them yourself", second="Fights the first person",
        third="With 4 people, the first two fight the last two",
        fourth="With 4 people, the first two fight the last two",
    )
    async def callback(
        interaction: discord.Interaction, person: discord.Member,
        second: Optional[discord.Member] = None, third: Optional[discord.Member] = None,
        fourth: Optional[discord.Member] = None,
    ) -> None:
        await run(interaction, action, "", person, second, third, fourth)

    return callback


def two_people(action: str):
    @app_commands.describe(person="Who to pick", other="Who with. Leave it out for yourself")
    async def callback(
        interaction: discord.Interaction, person: discord.Member,
        other: Optional[discord.Member] = None,
    ) -> None:
        await run(interaction, action, "", person, other)

    return callback


def text_and_language(action: str):
    @app_commands.describe(
        text="What to translate", language="Translate it into this. Leave it out for English"
    )
    async def callback(
        interaction: discord.Interaction, text: Prompt,
        language: Optional[app_commands.Range[str, 1, 40]] = None,
    ) -> None:
        await run(interaction, action, f"{language or 'English'}: {text}")

    return callback


def heads_or_tails(action: str):
    @app_commands.describe(call="Call it before it lands, if you like")
    async def callback(
        interaction: discord.Interaction, call: Optional[Literal["heads", "tails"]] = None
    ) -> None:
        await run(interaction, action, call or "")

    return callback


KINDS = SimpleNamespace(
    nothing=nothing, person_and_detail=person_and_detail, person=person, text=text,
    topic=topic, category=category, opponent=opponent, quit_or_stop=quit_or_stop,
    stop_only=stop_only, heads_or_tails=heads_or_tails,
    text_and_language=text_and_language, two_people=two_people,
    fighters=fighters, help_topic=help_topic, risk_move=risk_move,
    monopoly_move=monopoly_move, battleship_move=battleship_move, maybe_person=maybe_person,
    person_and_amount=person_and_amount, person_and_level=person_and_level, page=page,
    host=host, subject_and_message=subject_and_message, memory=memory,
    person_and_reason=person_and_reason, anyone_and_reason=anyone_and_reason,
    person_time_and_reason=person_time_and_reason, warning=warning,
    banned_person=banned_person, slow_time=slow_time, words=words,
)


def describe(does: str) -> str:
    """Shorten a ?help description for Discord's menu, dropping "?" examples."""
    short = does.split("`")[0].strip()
    short = re.sub(r",? like$", "", short).rstrip(".")
    if len(short) > 100:  # keep whole sentences if possible
        short = short[:100].rpartition(". ")[0] or short[:100]
    return short


def build(commands: dict[str, tuple]) -> list[app_commands.Command]:
    """Make a slash command for every "?" command."""
    return [
        app_commands.Command(name=name, description=describe(does), callback=kind(name))
        for name, (_, does, kind, _) in commands.items()
    ]
