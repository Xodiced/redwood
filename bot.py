# SPDX-License-Identifier: BSD-2-Clause
"""Codename Redwood: a Discord bot."""

import asyncio
import io
import logging
import os
import platform
import random
import re
import signal
import sys
import time
from pathlib import Path

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

import alive
import battleship
import bonk
import brain as brain_module
import cah
import cleanup
import connect4
import context
import contextlength
import costs
import eat
import fastfetch
import figlet
import fortune
import helpmenu
import jeopardy
import judge
import levels
import limits
import memories
import moderation
import monopoly
import nslookup
import prices
import pvp
import quips
import risk
import say
import ship
import shipimage
import showavatar
import stats
import textreact
import tickle
import tictactoe
import translate
import slash
import wouldyourather
import yomama
from artist import Artist, DrawError
from filmer import Filmer
from brain import Brain
from hangman import Board
from locationshow import LocationError, Locations
from imagesearch import ImageSearch, SearchError
from slash import KINDS
from starboard import Starboard
from news import News, NewsError
from trivia import (
    ANSWER_SECONDS, Round, Trivia, TriviaError, category_list, find_category
)
from uno import Player, Table
from weather import Weather, WeatherError
from wotd import WordOfTheDay

log = logging.getLogger("redwood")

PVP_SECONDS = 2.5  # pause between rounds of a ?pvp fight
DATA_DIR = Path(os.environ.get("REDWOOD_DATA", "/var/db/redwood"))
# The service script writes why it's stopping here, such as "restarting".
REASON_FILE = Path(os.environ.get("REDWOOD_REASON", "/var/run/redwood.reason"))
PAINTING = "redwood.jpg"  # what ?draw calls its pictures, so ?videogen can spot them

# Every "?" command: name -> (how to type it, what it does, how its slash
# version is filled in, its ?help category; see slash.py and helpmenu.py). The bot only
# recognises commands listed here, and ?help is built from this list, so a new
# command can't work without also showing up in ?help.
COMMANDS = {
    "help": ("?help [category or command]", "Show the menu, or go straight to one part of it", KINDS.help_topic, "settings"),
    "roast": ("?roast @someone [about what]", "Roast them", KINDS.person_and_detail, "people"),
    "kill": ("?kill @someone [how]", "Give them a ridiculous cartoon death", KINDS.person_and_detail, "people"),
    "hug": ("?hug @someone [why]", "Give them an over-the-top hug", KINDS.person_and_detail, "people"),
    "tickle": ("?tickle @someone [where]", "Tickle them until they beg for mercy", KINDS.person_and_detail, "people"),
    "lick": ("?lick @someone [where]", "Lick them. Nobody knows why", KINDS.person_and_detail, "people"),
    "bonk": ("?bonk @someone [with what]", "Bonk them on the head. BONK", KINDS.person_and_detail, "people"),
    "eat": ("?eat @someone [with what]", "Swallow them whole. They'll be fine", KINDS.person_and_detail, "people"),
    "yomama": ("?yomama @someone [about what]", "Tell them a yo mama joke", KINDS.person_and_detail, "people"),
    "textreact": (
        "?textreact subject",
        "Cover a message in emojis about something, like `?textreact animals`. Reply to "
        "the message you want, or right-click it (hold it on a phone) and pick Apps > "
        "React with emojis. Otherwise I'll use the last one",
        KINDS.subject_and_message, "people",
    ),
    "ship": ("?ship @someone [@someone else]", "See how well two people match", KINDS.two_people, "people"),
    "judge": ("?judge @someone", "Put them on trial for their last 20 messages here", KINDS.person, "people"),
    "memories": ("?memories [@someone]", "See what I remember about you, or someone else. I learn from what people say to me", KINDS.maybe_person, "people"),
    "forget": ("?forget number or everything", "Make me forget one thing about you, or everything, like `?forget 2` or `?forget everything`. The numbers are in `?memories`", KINDS.memory, "people"),
    "draw": ("?draw something", "Paint a picture of whatever you describe", KINDS.text, "tools"),
    "videogen": ("?videogen something", "Make a short video with sound. `?draw` pictures come to life if you reply to them with this", KINDS.text, "tools"),
    "imagesearch": ("?imagesearch something", "Find a few pictures on the web", KINDS.text, "tools"),
    "translate": (
        "?translate language: text",
        "Translate something, like `?translate Spanish: where is the library?` Or reply to "
        "a message with `?translate` for English, or `?translate French`",
        KINDS.text_and_language, "tools",
    ),
    "locationshow": ("?locationshow place", "A map, and often a photo, of an address, town or lat/long", KINDS.text, "tools"),
    "weather": ("?weather place", "The forecast for a city, zip code or coordinates, like `?weather Paris, Texas`", KINDS.text, "tools"),
    "news": ("?news place", "Current headlines for anywhere in the world, like `?news Atlanta, Georgia`", KINDS.text, "tools"),
    "wotd": ("?wotd", "The word of the day: a rare one, and everything about it", KINDS.nothing, "tools"),
    "fastfetch": ("?fastfetch", "What the server I live on is made of", KINDS.nothing, "tools"),
    "figlet": ("?figlet text", "Write something in huge letters", KINDS.text, "tools"),
    "fortune": ("?fortune", "Crack open a fortune cookie", KINDS.nothing, "tools"),
    "alive": ("?alive example.com", "Ping a website or IP address 5 times to see if it's up. Once every 5 minutes each", KINDS.host, "tools"),
    "nslookup": ("?nslookup example.com", "Get the IP address of a domain, or the domain of an IP address, like `?nslookup 1.1.1.1`", KINDS.host, "tools"),
    "say": ("?say words", "Repeat your words as if I said them myself. Manager only", KINDS.words, "tools"),
    "showavatar": ("?showavatar @someone", "See someone's profile picture, much larger", KINDS.person, "tools"),
    "stats": ("?stats", "How many messages this channel has, and who sent the most", KINDS.nothing, "tools"),
    "level": ("?level [@someone]", "See your level, or someone else's", KINDS.maybe_person, "levels"),
    "leaderboard": ("?leaderboard [page]", "Everyone's level, from highest to lowest", KINDS.page, "levels"),
    "addxp": ("?addxp @someone amount", "Give someone XP. Manager only", KINDS.person_and_amount, "levels"),
    "removexp": ("?removexp @someone amount", "Take XP away from someone. Manager only", KINDS.person_and_amount, "levels"),
    "setlevel": ("?setlevel @someone level", "Put someone on a level, or on 0 to start them over. Manager only", KINDS.person_and_level, "levels"),
    "flipacoin": ("?flipacoin [heads or tails]", "Flip a coin, and call it if you dare", KINDS.heads_or_tails, "games"),
    "trivia": ("?trivia [category]", "A quiz question for everyone. `?trivia list` shows the categories", KINDS.category, "games"),
    "wouldyourather": ("?wouldyourather [topic]", "An impossible choice. Everyone votes", KINDS.topic, "games"),
    "jeopardy": ("?jeopardy", "Buzz in, answer and win fake money. `?jeopardy quit` leaves, `?jeopardy stop` ends it", KINDS.quit_or_stop, "games"),
    "cah": ("?cah", "Fill in the blank with something awful. `?cah quit` leaves, `?cah stop` ends it", KINDS.quit_or_stop, "games"),
    "pvp": (
        "?pvp @someone [@more people]",
        "A D&D-style fight to the death. Name 1 person to fight them yourself, 2 to make "
        "them fight each other, 3 to team up with the first one, or 4 for two teams: the "
        "first two against the last two",
        KINDS.fighters, "games",
    ),
    "battleship": ("?battleship [@someone]", "Sink a hidden fleet, mine if you don't pick anyone. `?battleship rules` explains how to play", KINDS.battleship_move, "games"),
    "connect4": ("?connect4 [@someone]", "Play Connect 4, against me if you don't pick anyone. `?connect4 stop` ends it", KINDS.opponent, "games"),
    "tictactoe": ("?tictactoe [@someone]", "Play tic-tac-toe, against me if you don't pick anyone. `?tictactoe stop` ends it", KINDS.opponent, "games"),
    "hangman": ("?hangman", "Guess the word together before I'm chopped down. `?hangman stop` ends it", KINDS.stop_only, "games"),
    "uno": ("?uno", "Play UNO together, or against me. `?uno quit` leaves, `?uno stop` ends it", KINDS.quit_or_stop, "games"),
    "risk": ("?risk", "Conquer the world, against friends or bots. `?risk rules` explains how to play", KINDS.risk_move, "games"),
    "monopoly": ("?monopoly", "Buy property and bankrupt your friends, or bots. `?monopoly rules` explains how to play", KINDS.monopoly_move, "games"),
    "costs": ("?costs", "What the paid services I use have cost so far. Manager only", KINDS.nothing, "settings"),
    "context": ("?context", "How much of this channel's conversation with me I remember", KINDS.nothing, "settings"),
    "cleanup": ("?cleanup @someone", "Delete someone's last 50 messages in this channel. Needs the Manage Messages permission", KINDS.person, "moderation"),
    "warn": ("?warn @someone [why]", "Give someone a warning, which I write down", KINDS.person_and_reason, "moderation"),
    "warnings": ("?warnings [@someone]", "See your warnings, or someone else's if you're a moderator", KINDS.maybe_person, "moderation"),
    "unwarn": ("?unwarn @someone number or everything", "Take back a warning, like `?unwarn @someone 2`", KINDS.warning, "moderation"),
    "mute": ("?mute @someone [how long] [why]", "Stop someone from talking for a while, like `?mute @someone 10m spamming`. An hour if you don't say, 28 days at most", KINDS.person_time_and_reason, "moderation"),
    "unmute": ("?unmute @someone", "Let them talk again", KINDS.person, "moderation"),
    "kick": ("?kick @someone [why]", "Remove someone. They can come back with an invite", KINDS.person_and_reason, "moderation"),
    "ban": ("?ban @someone [why]", "Remove someone for good. Their user ID works too, even if they've left", KINDS.anyone_and_reason, "moderation"),
    "unban": ("?unban username or ID", "Let a banned person come back", KINDS.banned_person, "moderation"),
    "slowmode": ("?slowmode [time or off]", "Limit how often people can post in this channel, like `?slowmode 30s`", KINDS.slow_time, "moderation"),
    "lock": ("?lock", "Stop everyone from posting in this channel", KINDS.nothing, "moderation"),
    "unlock": ("?unlock", "Put a channel back how it was before it was locked", KINDS.nothing, "moderation"),
}

COIN_RIGHT = [
    "You called it. Don't let it go to your head.",
    "Correct. A 50/50 guess, but sure, take a bow.",
    "Right! Quit now while you're ahead.",
]
COIN_WRONG = [
    "Wrong. It only has two sides.",
    "Nope. The coin and I are both disappointed.",
    "Tough luck. Best two out of three?",
]

COMMAND_PATTERN = re.compile(rf"\?({'|'.join(COMMANDS)})(?!\S)", re.IGNORECASE)


class Redwood(commands.Bot):
    def __init__(
        self,
        guild_id: int,
        brain: Brain | None = None,
        artist: Artist | None = None,
        news: News | None = None,
        images: ImageSearch | None = None,
        filmer: Filmer | None = None,
    ):
        # Reading "?" commands such as "?kill" needs message content, which must
        # also be switched on in the Developer Portal: Bot > Message Content Intent.
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            help_command=None,
            activity=discord.Game("?help for commands"),
        )
        self.home_guild = discord.Object(id=guild_id)
        # Each person gets up to 3 witty replies per 30 seconds, except the manager.
        self.quip_limit = limits.Cooldowns.from_cooldown(
            3, 30, commands.BucketType.user
        )
        self.brain = brain  # None: reply to mentions from quips.py instead
        self.artist = artist  # None: ?draw is switched off
        self.filmer = filmer  # None: ?videogen is switched off
        self.news = news  # None: ?news is switched off
        self.images = images  # None: ?imagesearch is switched off
        self.status_channel: int | None = None  # where to say he's on or off. main() sets it
        self.starboard: Starboard | None = None  # None: switched off. main() sets it
        self.manager_id = levels.whole_number("MANAGER_ID", 0)  # 0: nobody
        limits.manager_id = self.manager_id
        self.announced = False  # whether he's said he's online
        self.stopping = False
        self.menu = helpmenu.Menu(self, COMMANDS)
        self.asked: dict[int, str] = {}  # his message ID -> the slash command it answers
        self.weather = Weather()
        self.locations = Locations(
            os.environ.get("CONTACT", "").strip(), DATA_DIR / "tiles"
        )
        self.dilemmas = wouldyourather.Questions()
        self.vote_channels: set[int] = set()  # channels with a vote open
        self.trivia = Trivia()
        self.trivia_channels: set[int] = set()  # channels with a question open
        self.wotd = WordOfTheDay(DATA_DIR / "wotd.json")
        self.judged: dict[tuple[int, int], float] = {}  # (channel, person) -> time
        self.cleaning: set[int] = set()  # channels being cleaned up
        self.pvp_channels: set[int] = set()  # channels with a fight on
        # (command, channel ID) -> game, for Connect 4 and tic-tac-toe
        self.matches: dict[tuple[str, int], connect4.Match] = {}
        self.hangman_boards: dict[int, Board] = {}  # channel ID -> game
        self.jeopardy_shows: dict[int, jeopardy.Show] = {}  # channel ID -> game
        self.cah_parties: dict[int, cah.Party] = {}  # channel ID -> game
        self.uno_tables: dict[int, Table] = {}  # channel ID -> game
        self.pinged: dict[int, float] = {}  # user ID -> when they can use ?alive again
        self.levels = levels.Levels(self, DATA_DIR / "levels.json")
        self.stats = stats.Stats(DATA_DIR / "stats.json")
        self.memories = memories.Memories(self, DATA_DIR / "memories.json")
        self.moderation = moderation.Moderation(self, DATA_DIR)
        self.battleship = battleship.Battleship(self, DATA_DIR / "battleship.json")
        self.risk = risk.Risk(self, DATA_DIR / "risk.json")
        self.monopoly = monopoly.Monopoly(self, DATA_DIR / "monopoly.json")

    async def setup_hook(self) -> None:
        # Exit cleanly when the FreeBSD service is stopped.
        asyncio.get_running_loop().add_signal_handler(
            signal.SIGTERM, lambda: asyncio.create_task(self.shut_down())
        )

        # So buttons on old messages keep working
        for view in (
            helpmenu.Buttons(), risk.LobbyButtons(), risk.TurnButtons(), monopoly.Controls(),
            battleship.Controls(), levels.Pages(),
        ):
            self.add_view(view)
        self.monopoly.resume()
        # Kept in a variable because Python may drop a task nobody holds
        self.price_check = asyncio.create_task(prices.current.keep_fresh())

        # Register the slash commands on your own server only.
        self.tree.copy_global_to(guild=self.home_guild)
        try:
            synced = await self.tree.sync(guild=self.home_guild)
        except discord.Forbidden:
            log.error(
                "Could not register commands on server %s. Check DISCORD_GUILD_ID "
                "and that the bot has been invited, then restart.",
                self.home_guild.id,
            )
        else:
            log.info("Registered %d slash commands", len(synced))

    async def close(self) -> None:
        if self.brain is not None:
            await self.brain.close()
        if self.artist is not None:
            await self.artist.close()
        if self.filmer is not None:
            await self.filmer.close()
        if self.news is not None:
            await self.news.close()
        if self.images is not None:
            await self.images.close()
        await self.weather.close()
        await self.locations.close()
        await self.trivia.close()
        await super().close()

    async def on_ready(self) -> None:
        log.info("Online as %s in %d server(s)", self.user, len(self.guilds))
        # Discord also calls this after brief connection drops, so only say it once.
        if not self.announced and not self.stopping:
            self.announced = True
            await self.announce("Redwood is now online.")

    async def announce(self, text: str) -> None:
        """Say something in the status channel, if there is one."""
        if self.status_channel is None:
            return
        try:
            channel = self.get_channel(self.status_channel) or await self.fetch_channel(
                self.status_channel
            )
            await channel.send(text)
        except (discord.DiscordException, aiohttp.ClientError, AttributeError) as error:
            log.error("Could not post in the status channel: %s: %s", type(error).__name__, error)

    async def shut_down(self) -> None:
        """Say why he's going, then disconnect."""
        if self.stopping:
            return
        self.stopping = True
        try:
            # The service waits for this, so don't hold it up for long.
            await asyncio.wait_for(self.announce(f"Redwood {stop_reason()}."), 5)
        except TimeoutError:
            log.warning("Gave up saying goodbye: Discord is too slow")
        finally:
            await self.close()

    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent) -> None:
        if self.starboard is not None:
            await self.starboard.on_star(payload)

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        limits.asker.set(message.author.id)
        command = COMMAND_PATTERN.match(message.content)
        if message.guild and command:
            await self.run_command(
                message,
                command[1].lower(),
                message.content[command.end():].strip(),
                # clean_content turns mentions into readable names
                message.clean_content[command.end():].strip(),
            )
            return
        await self.levels.on_message(message)
        board = self.hangman_boards.get(message.channel.id)
        if board and await board.guess(message.content, display_name(message)):
            return
        if not self.is_mentioned(message):
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return  # over the limit: stay quiet
        self.memories.hear(message)

        reply = await self.ask_claude(message) if self.brain else None
        if reply is None:
            # Drop the <@id> mentions so only the person's words are matched.
            text = re.sub(r"<@[!&]?\d+>", " ", message.content)
            reply = quips.pick(text, display_name(message))
        await self.say(message, reply)

    async def run_command(
        self, message: "discord.Message | slash.Request", action: str, rest: str, clean: str
    ) -> None:
        """Run a "?" command, or its slash version. `rest` is what followed the
        name, and `clean` is the same with mentions turned into names."""
        costs.command.set(action)
        limits.asker.set(message.author.id)
        if action == "help":
            await self.help(message, rest)
        elif action == "draw":
            await self.draw(message, clean)
        elif action == "videogen":
            await self.film(message, clean)
        elif action == "imagesearch":
            await self.search_images(message, rest)
        elif action == "locationshow":
            await self.show_location(message, rest)
        elif action == "translate":
            await self.translate(message, clean)
        elif action == "weather":
            await self.show_weather(message, clean)
        elif action == "alive":
            await self.check_alive(message, clean)
        elif action == "nslookup":
            await self.look_up_host(message, clean)
        elif action == "fastfetch":
            await self.show_specs(message)
        elif action == "figlet":
            await self.write_big(message, clean)
        elif action == "fortune":
            await self.tell_fortune(message)
        elif action == "say":
            await self.repeat_words(message, rest)
        elif action == "showavatar":
            await self.show_avatar(message, rest)
        elif action == "stats":
            await self.show_stats(message)
        elif action == "news":
            await self.show_news(message, clean)
        elif action in ("level", "leaderboard", *levels.MANAGER_COMMANDS):
            await self.show_levels(message, action, rest)
        elif action in ("memories", "forget"):
            await self.show_memories(message, action, rest)
        elif action == "flipacoin":
            await self.flip_a_coin(message, rest.lower())
        elif action == "wotd":
            await self.word_of_the_day(message)
        elif action == "battleship":
            words = re.sub(r"<@!?\d+>", " ", rest)
            target = find_target(message, rest) if "<@" in rest else None
            await self.battleship.command(message, words, target)
        elif action == "monopoly":
            await self.monopoly.command(message, clean, rest)
        elif action == "risk":
            await self.risk.command(message, clean)
        elif action == "cah":
            await self.cards(message, rest.lower())
        elif action == "jeopardy":
            await self.jeopardy(message, rest.lower())
        elif action == "wouldyourather":
            await self.would_you_rather(message, clean)
        elif action == "trivia":
            await self.ask_trivia(message, rest)
        elif action == "textreact":
            await self.text_react(message, clean)
        elif action == "ship":
            await self.ship(message, rest)
        elif action == "costs":
            await self.show_costs(message)
        elif action == "context":
            await self.show_context(message)
        elif action == "cleanup":
            await self.clean_up(message, rest)
        elif action in moderation.COMMANDS:
            await self.moderate(message, action, rest)
        elif action == "judge":
            await self.judge(message, rest)
        elif action == "pvp":
            await self.pvp(message, rest)
        elif action in ("connect4", "tictactoe"):
            kind = connect4.Match if action == "connect4" else tictactoe.Match
            await self.board_game(message, rest, kind)
        elif action == "hangman":
            await self.hangman(message, rest.lower())
        elif action == "uno":
            await self.uno(message, rest.lower())
        else:
            await self.do_to_someone(message, action, rest)

    async def help(self, message: discord.Message, topic: str) -> None:
        """Handle "?help", "?help games" and "?help pvp"."""
        allowed = message.channel.permissions_for(message.guild.me)
        if not allowed.send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        text, category = self.menu.find(topic) if topic else (self.menu.overview(), None)
        if not text:
            await self.say(message, "I don't have that one. Type `?help` to see everything.")
            return
        # Leave every button on here: this message is public, so they open
        # private copies.
        view = helpmenu.Buttons()
        if allowed.embed_links:
            embed = discord.Embed(description=text, color=helpmenu.COLOR)
            await self.say(message, None, embed=embed, view=view)
        else:
            await self.say(message, text, view=view)

    async def ask_claude(self, message: discord.Message) -> str | None:
        text = message.clean_content.strip()
        # Put pictures, stickers and the message being replied to into words,
        # so Claude knows what the person is talking about.
        if message.attachments or message.stickers:
            text = f"{text} (sent {context.shorten(context.extras(message), 400)})".strip()
        about = await context.replying_to(self, message, limit=max(300, 1700 - len(text)))
        text = f"{about} {text or '(mentioned you without saying anything)'}".strip()
        # Whoever is talking, and up to 3 people they mentioned
        others = [p for p in message.mentions if p.id not in (self.user.id, message.author.id)]
        known = self.memories.notes([message.author, *others[:3]])
        return await self.while_typing(
            message,
            lambda: self.brain.reply(
                message.channel.id, message.author.display_name, text, known
            ),
        )

    async def do_to_someone(
        self, message: discord.Message, action: str, rest: str
    ) -> None:
        """Handle "?kill @someone [detail]", and ?hug, ?tickle, ?lick, ?bonk, ?eat,
        ?yomama and ?roast the same way."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return

        target = find_target(message, rest)
        if target is None:
            who = {
                "kill": "Name your victim:",
                "hug": "Who needs a hug?",
                "tickle": "Who's ticklish?",
                "lick": "Who are we licking?",
                "bonk": "Who needs a bonk?",
                "eat": "Who's on the menu?",
                "yomama": "Whose mama?",
                "roast": "Who's getting roasted?",
            }[action]
            await self.say(message, f"{who} `?{action} @someone`")
            return
        if action == "kill" and target.id == message.author.id:
            await self.say(message, "Nope. You're staying right here with us.")
            return

        # Whatever else was typed, such as "with a spoon".
        detail = re.sub(r"<[@#][!&]?\d+>", " ", rest)
        detail = " ".join(detail.split())
        reply = None
        if self.brain:
            # A few at a time, so the jokes vary
            brain_module.notes.set(self.memories.notes([target], most=3))
            ask = {
                "kill": self.brain.kill,
                "hug": self.brain.hug,
                "tickle": lambda *words: tickle.ask(self.brain, *words),
                "lick": self.brain.lick,
                "bonk": lambda *words: bonk.ask(self.brain, *words),
                "eat": lambda *words: eat.ask(self.brain, *words),
                "yomama": lambda *words: yomama.ask(self.brain, *words),
                "roast": self.brain.roast,
            }[action]
            reply = await self.while_typing(
                message,
                lambda: ask(message.author.display_name, target.display_name, detail),
            )
        if reply is None:
            sender = display_name(message)
            name = discord.utils.escape_markdown(target.display_name)
            if action == "kill":
                reply = quips.kill(sender, name)
            elif action == "hug":
                reply = quips.hug(sender, name)
            elif action == "tickle":
                reply = tickle.fallback(sender, name)
            elif action == "lick":
                reply = quips.lick(sender, name)
            elif action == "bonk":
                reply = bonk.fallback(sender, name)
            elif action == "eat":
                reply = eat.fallback(sender, name)
            elif action == "yomama":
                reply = yomama.fallback(name)
            else:
                reply = quips.roast(name)
        await self.say(message, reply)

    async def show_memories(self, message: discord.Message, action: str, rest: str) -> None:
        """Handle "?memories", "?memories @someone", "?forget 2" and "?forget everything"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        if action == "forget":
            # Only a typed name counts, so replying to someone doesn't pick them.
            target = find_target(message, rest) if "<@" in rest else message.author
            if target is None:
                text = "I can't find that person."
            else:
                text = self.memories.forget(message.author.id, target, rest)
        else:
            text = self.memories.show(find_target(message, rest) or message.author)
        await self.say(message, text)

    async def show_levels(self, message: discord.Message, action: str, rest: str) -> None:
        """Handle ?level, ?leaderboard, ?addxp, ?removexp and ?setlevel."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        managing = action in levels.MANAGER_COMMANDS
        target = find_target(message, rest)
        if managing:
            before = self.levels.xp(target.id) if target else 0
            text = self.levels.manage(action, message.author.id, target, rest)
        elif action == "leaderboard":
            text = self.levels.leaderboard(rest)
            if isinstance(text, int):  # a page to show
                if message.channel.permissions_for(message.guild.me).embed_links:
                    card = self.levels.card(message.guild, text)
                    view = levels.Pages(text, self.levels.pages())
                    await self.say(message, None, embed=card, view=view)
                    return
                text = "I need the **Embed Links** permission here."
        elif target is None and rest:
            text = "Try `?level` or `?level @someone`."
        else:
            text = self.levels.show(target or message.author)
        await self.say(message, text)
        # Not for ?setlevel, so importing levels from another bot doesn't flood the channel.
        if target and action in ("addxp", "removexp"):
            await self.levels.celebrate(target, before, self.levels.xp(target.id))

    def remember_command(self, message_id: int, command: str) -> None:
        """Note which slash command a message answers, for later replies."""
        self.asked[message_id] = command
        while len(self.asked) > 500:
            self.asked.pop(next(iter(self.asked)))

    async def draw(self, message: discord.Message, prompt: str) -> None:
        """Handle "?draw a description of the picture"."""
        allowed = message.channel.permissions_for(message.guild.me)
        if not allowed.send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        if self.artist is None:
            await self.say(message, "Nobody has bought me any paint yet.")
            return
        if not prompt:
            await self.say(message, "Draw what? `?draw a raccoon running for mayor`")
            return
        if not allowed.attach_files:  # check before paying for a picture
            await self.say(message, "I need the **Attach Files** permission here.")
            return
        try:
            picture = await self.while_typing(
                message, lambda: self.artist.draw(message.author.id, prompt)
            )
        except DrawError as error:
            await self.say(message, str(error))
            return
        if picture is not None:
            file = discord.File(io.BytesIO(picture), filename=PAINTING)
            await self.say(message, None, file=file)

    async def film(self, message: discord.Message, prompt: str) -> None:
        """Handle "?videogen a description of the video", which can also be a
        reply to a ?draw picture, to bring it to life."""
        allowed = message.channel.permissions_for(message.guild.me)
        if not allowed.send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        original = await context.fetch(message)
        painting = self.painting_in(original)
        problem = None
        if self.filmer is None:
            problem = "Nobody has bought me a camera yet."
        elif painting is None and (has_picture(message) or has_picture(original)):
            problem = "I only bring my own `?draw` pictures to life. Reply to one of those."
        elif painting is None and not prompt:
            problem = "Film what? `?videogen a raccoon giving a victory speech`"
        elif not allowed.attach_files:  # check before paying for a video
            problem = "I need the **Attach Files** permission here."
        if problem:
            await self.say(message, problem)
            return
        # Discord allows 20 MB everywhere now, which discord.py doesn't know yet.
        limit = max(message.guild.filesize_limit, 20 * 1024 * 1024)
        try:
            picture = await painting.read() if painting else None
        except discord.HTTPException as error:  # before paying for anything
            log.warning("Could not read a picture to animate: %s", error)
            await self.say(message, "I can't find that picture anymore. Draw me a new one.")
            return
        try:
            order = await self.filmer.start(message.author.id, prompt, picture)
            await self.say(message, "🎬 Rolling! This can take a few minutes. I'll post it here.")
            url, video = await self.filmer.finish(message.author.id, order, limit)
        except DrawError as error:
            await self.say(message, str(error))
            return
        await self.premiere(message, url, video)

    def painting_in(self, original) -> discord.Attachment | None:
        """The ?draw picture in one of Redwood's own messages, if there is one."""
        author = getattr(original, "author", None)
        if author is None or author.id != self.user.id:
            return None
        return next((file for file in original.attachments if file.filename == PAINTING), None)

    async def premiere(self, message: discord.Message, url: str, video: bytes | None) -> None:
        """Post a finished video. It's paid for, so try hard not to lose it."""
        quiet = discord.AllowedMentions.none()
        if video is not None:
            # Replying fails if the command was deleted, so then just post it.
            for send, extras in ((message.reply, {"mention_author": False}), (message.channel.send, {})):
                file = discord.File(io.BytesIO(video), filename="redwood.mp4")
                try:
                    await send(file=file, allowed_mentions=quiet, **extras)
                    return
                except discord.HTTPException as error:
                    log.warning("Could not post a video in #%s: %s", message.channel, error)
        try:
            await message.channel.send(
                f"🎬 I couldn't upload this one, so [watch it here]({url}). "
                "The link stops working in about an hour.",
                allowed_mentions=quiet,
            )
        except discord.HTTPException as error:
            log.error("Lost a video in #%s: %s", message.channel, error)

    async def search_images(self, message: discord.Message, query: str) -> None:
        """Handle "?imagesearch something"."""
        allowed = message.channel.permissions_for(message.guild.me)
        if not allowed.send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        problem = None
        if self.images is None:
            problem = "Nobody has set up image search yet."
        elif not query:
            problem = "Search for what? Try `?imagesearch red panda`"
        elif re.search(r"<@!?\d+>", query):
            problem = "I'm not looking up pictures of people in here. Creepy."
        elif not allowed.embed_links:  # check before using up a search
            problem = "I need the **Embed Links** permission here."
        if problem:
            await self.say(message, problem)
            return
        try:
            embeds = await self.while_typing(
                message, lambda: self.images.find(message.author.id, query)
            )
        except SearchError as error:
            await self.say(message, str(error))
            return
        if embeds:
            await self.say(message, None, embeds=embeds)

    async def show_location(self, message: discord.Message, place: str) -> None:
        """Handle "?locationshow address, town or coordinates"."""
        allowed = message.channel.permissions_for(message.guild.me)
        if not allowed.send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        problem = None
        if not place:
            problem = "Where? Try `?locationshow Atlanta, Georgia` or `?locationshow 33.749, -84.388`"
        elif re.search(r"<@!?\d+>", place):
            problem = "I'm not telling you where people live. Creepy."
        elif not (allowed.embed_links and allowed.attach_files):
            problem = "I need the **Embed Links** and **Attach Files** permissions here."
        if problem:
            await self.say(message, problem)
            return
        try:
            shown = await self.while_typing(message, lambda: self.locations.show(place))
        except LocationError as error:
            await self.say(message, str(error))
            return
        if shown:
            embeds, file = shown
            await self.say(message, None, embeds=embeds, file=file)

    async def translate(self, message: discord.Message, request: str) -> None:
        """Handle "?translate language: text", or a reply with "?translate language"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        if self.brain is None:
            await self.say(message, "My translator isn't in today.")
            return
        original = None
        # A colon means they typed the text themselves, even in a reply.
        if message.reference and ":" not in request:
            replied = message.reference.resolved
            if replied is None and message.reference.message_id:
                try:
                    replied = await message.channel.fetch_message(message.reference.message_id)
                except discord.HTTPException:
                    pass
            original = getattr(replied, "clean_content", "").strip()
            if not original:
                await self.say(message, "There's no text in that message for me to translate.")
                return
        if not request and not original:
            await self.say(message, translate.USAGE)
            return
        result = await self.while_typing(
            message, lambda: translate.translate(self.brain, request, original)
        )
        if result:
            await self.say(message, result)

    async def show_weather(self, message: discord.Message, place: str) -> None:
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        if not place:
            await self.say(
                message, "Where? Try `?weather Paris, Texas`, `?weather 90210` or `?weather 40.7, -74`"
            )
            return
        try:
            report = await self.while_typing(message, lambda: self.weather.report(place))
        except WeatherError as error:
            report = str(error)
        if report is not None:
            await self.say(message, report)

    async def show_news(self, message: discord.Message, place: str) -> None:
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        if self.news is None:
            await self.say(message, "The newsroom is closed.")
            return
        if not place:
            await self.say(message, "Where? Try `?news Atlanta, Georgia` or `?news Japan`")
            return

        async def find() -> str:
            # Claude knows places by name, but look up anything with a number
            # in it, since that's probably a postal code.
            area = place
            if any(c.isdigit() for c in place):
                area = await self.weather.place_name(place) or place
            return await self.news.report(message.author.id, area)

        try:
            report = await self.while_typing(message, find)
        except NewsError as error:
            report = str(error)
        if report is not None:
            await self.say(message, report)

    async def show_specs(self, message: discord.Message) -> None:
        """Handle "?fastfetch"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        await self.say(message, await self.while_typing(message, lambda: fastfetch.report(DATA_DIR)))

    async def show_costs(self, message: discord.Message) -> None:
        """Handle "?costs"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        if problem := self.not_manager(message.author.id):
            await self.say(message, problem)
            return
        report = await self.while_typing(message, costs.tally.check)
        if report:
            await self.say(message, report)

    async def show_context(self, message: discord.Message) -> None:
        """Handle "?context"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        answer = await self.while_typing(
            message, lambda: contextlength.report(self.brain, message.channel.id)
        )
        if answer:
            await self.say(message, answer)

    async def write_big(self, message: discord.Message, text: str) -> None:
        """Handle "?figlet hello"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        if not text:
            await self.say(message, figlet.USAGE)
            return
        answer = await self.while_typing(message, lambda: figlet.report(text))
        if answer:
            await self.say(message, answer)

    async def tell_fortune(self, message: discord.Message) -> None:
        """Handle "?fortune"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        await self.say(message, await self.while_typing(message, fortune.report))

    async def repeat_words(self, message: "discord.Message | slash.Request", words: str) -> None:
        """Handle "?say hello"."""
        channel = message.channel
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        problem = self.not_manager(message.author.id) or say.why_not(words)
        if problem is None:
            problem = await say.repeat(channel, message.author, words)
        if problem:
            await self.say(message, problem)
        elif not isinstance(message, slash.Request):
            await say.remove(message)

    async def show_avatar(self, message: discord.Message, rest: str) -> None:
        """Handle "?showavatar @someone"."""
        allowed = message.channel.permissions_for(message.guild.me)
        if not allowed.send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        target = find_target(message, rest)
        if target is None:
            await self.say(message, "Whose picture? `?showavatar @someone`")
        elif allowed.embed_links:
            await self.say(message, None, embed=showavatar.card(target, helpmenu.COLOR))
        else:
            await self.say(message, showavatar.link(target))

    async def show_stats(self, message: "discord.Message | slash.Request") -> None:
        """Handle "?stats"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        # Don't count the command itself, or a slash command's "thinking" message.
        start = message.interaction.id if isinstance(message, slash.Request) else message.id
        await self.stats.command(self, message, start)

    async def check_alive(self, message: discord.Message, text: str) -> None:
        """Handle "?alive example.com"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        now, user_id = time.time(), message.author.id
        ready = self.pinged.get(user_id, 0)
        if ready > now and not self.is_manager(user_id):
            await self.say(message, f"Easy, tiger. You can ping something again <t:{int(ready) + 1}:R>.")
            return
        # Start the wait straight away, so nobody can sneak in a few at once.
        self.pinged = {i: when for i, when in self.pinged.items() if when > now}
        self.pinged[user_id] = now + alive.COOLDOWN_MINUTES * 60
        try:
            host = alive.tidy_host(text)
            address = await alive.look_up(host)
        except alive.AliveError as error:
            self.pinged.pop(user_id, None)  # nothing was pinged, so no wait
            await self.say(message, str(error))
            return
        try:
            answer = await self.while_typing(message, lambda: alive.report(host, address))
        except alive.AliveError as error:
            answer = str(error)
        if answer:
            await self.say(message, answer)

    async def look_up_host(self, message: discord.Message, text: str) -> None:
        """Handle "?nslookup example.com" and "?nslookup 1.1.1.1"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        try:
            answer = await self.while_typing(message, lambda: nslookup.report(text))
        except nslookup.LookupFailed as error:
            answer = str(error)
        if answer:
            await self.say(message, answer)

    async def flip_a_coin(self, message: discord.Message, call: str) -> None:
        """Handle "?flipacoin" and "?flipacoin heads"."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        call = {"h": "heads", "head": "heads", "t": "tails", "tail": "tails"}.get(call, call)
        if call not in ("", "heads", "tails"):
            await self.say(message, "It's a coin. Try `?flipacoin`, `?flipacoin heads` or `?flipacoin tails`.")
            return
        side = random.choice(["heads", "tails"])
        text = f"🪙 It's **{side}**!"
        if call == side:
            text += " " + random.choice(COIN_RIGHT)
        elif call:
            text += f" You called {call}. " + random.choice(COIN_WRONG)
        await self.say(message, text)

    async def word_of_the_day(self, message: discord.Message) -> None:
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        text = await self.while_typing(message, lambda: self.wotd.text(self.brain))
        if text is not None:
            await self.say(message, text)

    async def cards(self, message: discord.Message, option: str) -> None:
        """Handle "?cah", "?cah quit" and "?cah stop"."""
        channel, author = message.channel, message.author
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        party = self.cah_parties.get(channel.id)

        if option not in ("", "quit", "stop"):
            await self.say(message, "Try `?cah`, `?cah quit` or `?cah stop`.")
        elif party is None:
            if option:
                await self.say(message, "There's no card game here. Type `?cah` to start one.")
                return
            party = cah.Party(
                channel,
                host=cah.Player(author.id, display_name(message)),
                redwood=cah.Player(self.user.id, "Redwood", is_bot=True),
                on_close=lambda: self.cah_parties.pop(channel.id, None),
            )
            self.cah_parties[channel.id] = party
            await party.open()
        elif option == "stop":
            if author.id != party.host_id and not channel.permissions_for(author).manage_messages:
                await self.say(message, "Only whoever started the game, or a moderator, can stop it.")
                return
            await party.stop("Game stopped.")
        elif option == "quit":
            player = party.find(author.id)
            if player is None:
                await self.say(message, "You're not in this game.")
            elif not party.started:
                await self.say(message, "It hasn't started yet. Use the buttons to leave.")
            else:
                party.remove(player)
                await self.say(message, "Fine. We'll be terrible without you.")
        else:
            await self.say(message, "There's already a game here. Press **Join** on it to get in.")

    async def jeopardy(self, message: discord.Message, option: str) -> None:
        """Handle "?jeopardy", "?jeopardy quit" and "?jeopardy stop"."""
        channel, author = message.channel, message.author
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        show = self.jeopardy_shows.get(channel.id)

        if option not in ("", "quit", "stop"):
            await self.say(message, "Try `?jeopardy`, `?jeopardy quit` or `?jeopardy stop`.")
        elif show is None:
            if option:
                await self.say(message, "There's no Jeopardy game here. Type `?jeopardy` to start one.")
                return
            show = jeopardy.Show(
                channel,
                host=jeopardy.Player(author.id, display_name(message)),
                trivia=self.trivia,
                on_close=lambda: self.jeopardy_shows.pop(channel.id, None),
            )
            self.jeopardy_shows[channel.id] = show
            await show.open()
        elif option == "stop":
            if author.id != show.host_id and not channel.permissions_for(author).manage_messages:
                await self.say(message, "Only whoever started the game, or a moderator, can stop it.")
                return
            await show.stop("Game stopped.")
        elif option == "quit":
            player = show.find(author.id)
            if player is None:
                await self.say(message, "You're not in this game.")
            elif not show.started:
                await self.say(message, "It hasn't started yet. Use the buttons to leave.")
            else:
                show.quit(player)
                await self.say(message, f"Bye. You leave with {jeopardy.money(player.score)}.")
                if not show.players:
                    await show.stop("Everyone left.")
        else:
            await self.say(message, "There's already a game here. It moves down the chat with every clue.")

    async def would_you_rather(self, message: discord.Message, topic: str) -> None:
        """Handle "?wouldyourather" and "?wouldyourather food"."""
        channel = message.channel
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        if channel.id in self.vote_channels:
            await self.say(message, "There's already a vote open. Finish that one first.")
            return
        self.vote_channels.add(channel.id)
        try:
            pair = await self.while_typing(
                message, lambda: self.dilemmas.next(self.brain, topic)
            )
            if pair is None:
                return
            vote = wouldyourather.Vote(pair)
            sent = await message.reply(
                vote.asking(),
                view=vote,
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            await asyncio.sleep(wouldyourather.VOTE_SECONDS)
            vote.over = True
            await sent.edit(content=vote.result(), view=None)
            vote.stop()
        except wouldyourather.TopicError as error:
            await self.say(message, str(error))
        except discord.HTTPException as error:
            log.warning("Vote stopped in #%s: %s", channel, error)
        finally:
            self.vote_channels.discard(channel.id)

    async def ask_trivia(self, message: discord.Message, topic: str) -> None:
        """Handle "?trivia", "?trivia history" and "?trivia list"."""
        channel = message.channel
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        if topic.lower() in ("list", "categories"):
            await self.say(message, category_list())
            return
        if topic.lower() in ("random", "any"):
            topic = ""
        category = find_category(topic)
        if topic and category is None:
            await self.say(message, "I don't have that category. Type `?trivia list` to see them all.")
            return
        if channel.id in self.trivia_channels:
            await self.say(message, "One question at a time. Answer that one first.")
            return
        self.trivia_channels.add(channel.id)
        try:
            question = await self.while_typing(message, lambda: self.trivia.next(category))
            if question is None:
                return
            game = Round(question)
            sent = await message.reply(
                game.asking(),
                view=game,
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            await asyncio.sleep(ANSWER_SECONDS)
            game.over = True
            await sent.edit(content=game.result(), view=None)
            game.stop()
        except TriviaError as error:
            await self.say(message, str(error))
        except discord.HTTPException as error:
            log.warning("Trivia stopped in #%s: %s", channel, error)
        finally:
            self.trivia_channels.discard(channel.id)

    async def text_react(self, message: "discord.Message | slash.Request", subject: str) -> None:
        """Handle "?textreact animals", which can also be a reply to a message."""
        channel = message.channel
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        problem = textreact.why_not(channel, message.guild.me)
        if not subject:
            problem = textreact.USAGE
        elif len(subject) > textreact.MAX_SUBJECT:
            problem = f"Keep the subject under {textreact.MAX_SUBJECT} characters."
        if problem:
            await self.say(message, problem)
            return
        # Leave out the command itself, and a slash command's "thinking" message.
        start = message.interaction.id if isinstance(message, slash.Request) else message.id
        # The reactions are the answer, so only speak up if something went wrong.
        problem = await self.while_typing(
            message, lambda: textreact.run(self.brain, message, subject, discord.Object(start))
        )
        if problem:
            await self.say(message, problem)

    async def ship(self, message: discord.Message, rest: str) -> None:
        """Handle "?ship @someone" and "?ship @someone @someone else"."""
        allowed = message.channel.permissions_for(message.guild.me)
        if not allowed.send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        known = {person.id: person for person in message.mentions}
        typed = [known[i] for i in map(int, re.findall(r"<@!?(\d+)>", rest)) if i in known]
        if len(typed) >= 2:
            first, second = typed[:2]
        else:
            first, second = message.author, find_target(message, rest)
        if second is None:
            await self.say(message, "Ship who? Try `?ship @someone` or `?ship @someone @someone else`")
            return

        percent = ship.score(first.id, second.id)
        if first.id == second.id:
            remark = random.choice(ship.ALONE)
        elif self.user.id in (first.id, second.id):
            remark = random.choice(ship.WITH_REDWOOD)
        else:
            remark = ship.comment(percent)
        names = [discord.utils.escape_markdown(p.display_name) for p in (first, second)]
        couple = discord.utils.escape_markdown(
            ship.couple_name(first.display_name, second.display_name)
        )
        text = f"💘 **{names[0]}** x **{names[1]}** = **{couple}**\n"
        if not allowed.attach_files:
            await self.say(message, f"{text}{ship.bar(percent)} **{percent}%**\n{remark}")
            return

        async def draw() -> bytes:
            avatars = await asyncio.gather(avatar_of(first), avatar_of(second))
            # In another thread, so the rest of the bot isn't held up.
            return await asyncio.to_thread(shipimage.draw_card, percent, list(avatars))

        card = await self.while_typing(message, draw)
        text += f"**{percent}%** {remark}"
        if card is None:
            await self.say(message, text)
        else:
            await self.say(message, text, file=discord.File(io.BytesIO(card), "ship.png"))

    async def clean_up(self, message: "discord.Message | slash.Request", rest: str) -> None:
        """Handle "?cleanup @someone"."""
        channel = message.channel
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        problem = cleanup.why_not(channel, message.author, message.guild.me)
        # Deleting can't be undone, so don't guess who was meant: take one
        # mention and nothing else, or a reply.
        target = find_target(message, rest) if re.fullmatch(r"(<@!?\d+>)?", rest) else None
        if problem is None and target is None:
            problem = "Whose messages? `?cleanup @someone`"
        elif problem is None and channel.id in self.cleaning:
            problem = "I'm already cleaning up in here. Give me a moment."
        if problem:
            await self.say(message, problem)
            return
        # Leave the command itself alone, and a slash command's "thinking" message.
        start = message.interaction.id if isinstance(message, slash.Request) else message.id
        self.cleaning.add(channel.id)
        try:
            result = await self.while_typing(
                message,
                lambda: cleanup.clean(channel, target, message.author, discord.Object(start)),
            )
        finally:
            self.cleaning.discard(channel.id)
        await self.say(message, result or "Discord isn't cooperating. Try again later.")

    def moderating(self, action: str, message: "discord.Message | slash.Request") -> bool:
        """Whether this is a moderator using a moderation command. The reply limit
        would get in the way when several people need to go at once."""
        return action in moderation.COMMANDS and moderation.allowed(
            action, message.channel, message.author
        )

    async def moderate(
        self, message: "discord.Message | slash.Request", action: str, rest: str
    ) -> None:
        """Handle ?mute, ?kick, ?ban and the others in moderation.py."""
        if not message.channel.permissions_for(message.guild.me).send_messages:
            return
        if (
            not self.moderating(action, message)
            and self.quip_limit.get_bucket(message).update_rate_limit()
        ):
            return
        text, ping = await self.moderation.command(
            message, action, rest, isinstance(message, slash.Request)
        )
        if ping is None:
            await self.say(message, text)
        else:
            only = discord.AllowedMentions(everyone=False, roles=False, users=[ping])
            await self.say(message, text, allowed_mentions=only)

    async def judge(self, message: discord.Message, rest: str) -> None:
        """Handle "?judge @someone"."""
        channel = message.channel
        allowed = channel.permissions_for(message.guild.me)
        if not allowed.send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        target = find_target(message, rest)
        key = (channel.id, target.id) if target else None
        last = self.judged.get(key)
        problem = None
        if target is None:
            problem = "Who's on trial? `?judge @someone`"
        elif target.id == self.user.id:
            problem = "I'm the judge. I find myself magnificent. Case dismissed. ⚖️"
        elif target.bot:
            problem = "I don't judge other bots. They know what they did."
        elif self.brain is None:
            problem = "The judge isn't in today."
        elif not allowed.read_message_history:
            problem = "I need the **Read Message History** permission here."
        elif self.brain.used_up():
            problem = "Court is closed for the day. Try again tomorrow."
        elif (
            last is not None and time.monotonic() - last < judge.RECESS_SECONDS
            and not self.is_manager(message.author.id)
        ):
            problem = "They were only just judged. Let them recover for a few minutes."
        if problem:
            await self.say(message, problem)
            return

        async def hold_court() -> str:
            messages = await judge.collect(channel, target.id)
            if len(messages) < judge.FEWEST:
                return "Not enough evidence. They've barely said anything in here lately."
            self.judged[key] = time.monotonic()
            return await judge.verdict(self.brain, target.display_name, messages)

        result = await self.while_typing(message, hold_court)
        await self.say(message, result or "I couldn't read the evidence. Try again later.")

    async def pvp(self, message: discord.Message, rest: str) -> None:
        """Handle "?pvp" with one to four people."""
        channel = message.channel
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        people = named_people(message, rest)
        ids = [person.id for person in people]
        problem = None
        if not people:
            problem = (
                "Pick a fight: `?pvp @someone`. Or name 2 people to make them fight, "
                "or 4 for teams: the first two against the last two."
            )
        elif len(people) > 4:
            problem = "That's a riot, not a fight. 4 people at most."
        elif ids == [message.author.id]:
            problem = "You can't fight yourself. Pick on someone else."
        elif len(people) == 3 and message.author.id in ids:
            problem = "You need even teams. Name 2 or 4 people."
        elif len(people) % 2:
            people.insert(0, message.author)  # an odd number means you're fighting too
        if problem:
            pass
        elif channel.id in self.pvp_channels:
            problem = "One fight at a time in here. Wait your turn."
        if problem:
            await self.say(message, problem)
            return

        self.pvp_channels.add(channel.id)
        try:
            names = [discord.utils.escape_markdown(p.display_name) for p in people]
            half = len(names) // 2
            rounds = pvp.fight(names[:half], names[half:])
            arena = await message.reply(
                next(rounds),
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            for page in rounds:
                await asyncio.sleep(PVP_SECONDS)
                await arena.edit(
                    content=page, allowed_mentions=discord.AllowedMentions.none()
                )
        except discord.HTTPException as error:
            log.warning("Fight stopped in #%s: %s", channel, error)
        finally:
            self.pvp_channels.discard(channel.id)

    async def board_game(
        self, message: discord.Message, rest: str, kind: type[connect4.Match]
    ) -> None:
        """Handle "?connect4", "?connect4 @someone" and "?connect4 stop", and
        ?tictactoe the same way."""
        channel, author = message.channel, message.author
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        key = (kind.COMMAND, channel.id)
        match = self.matches.get(key)

        if rest.strip().lower() == "stop":
            if match is None:
                await self.say(message, f"There's no {kind.NAME} game here.")
            elif (
                author.id not in [player.id for player in match.players]
                and not channel.permissions_for(author).manage_messages
            ):
                await self.say(message, "Only the players, or a moderator, can stop it.")
            else:
                await match.stop(display_name(message))
            return

        target = find_target(message, rest)
        if match is not None:
            if target is None:
                await match.show()  # bring it back to the bottom of the chat
            else:
                await self.say(
                    message, f"There's already a game here. Finish it or `?{kind.COMMAND} stop`."
                )
            return
        problem = None
        if target is None and rest.strip():
            problem = f"Try `?{kind.COMMAND} @someone`, or just `?{kind.COMMAND}` to play me."
        elif target is not None and target.id == author.id:
            problem = f"You can't play yourself. Type `?{kind.COMMAND}` to play me."
        elif target is not None and target.bot and target.id != self.user.id:
            problem = f"That bot doesn't know how to play. I do, though: `?{kind.COMMAND}`"
        if problem:
            await self.say(message, problem)
            return

        if target is None or target.id == self.user.id:
            opponent = connect4.Player(self.user.id, "Redwood", is_bot=True)
        else:
            name = discord.utils.escape_markdown(target.display_name)
            opponent = connect4.Player(target.id, name)
        match = kind(
            channel,
            [connect4.Player(author.id, display_name(message)), opponent],
            on_close=lambda: self.matches.pop(key, None),
        )
        self.matches[key] = match
        await match.show()
        match.start_turn()

    async def hangman(self, message: discord.Message, option: str) -> None:
        """Handle "?hangman" and "?hangman stop"."""
        channel, author = message.channel, message.author
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        board = self.hangman_boards.get(channel.id)

        if option not in ("", "stop"):
            await self.say(message, "Try `?hangman` or `?hangman stop`. To guess, just type a letter.")
        elif option == "stop":
            if board is None:
                await self.say(message, "There's no hangman game here. Type `?hangman` to start one.")
            elif author.id != board.host_id and not channel.permissions_for(author).manage_messages:
                await self.say(message, "Only whoever started the game, or a moderator, can stop it.")
            else:
                await board.stop("Game stopped.")
        elif board is not None:
            await board.show()  # bring it back to the bottom of the chat
        else:
            board = Board(
                channel, author.id, on_close=lambda: self.hangman_boards.pop(channel.id, None)
            )
            self.hangman_boards[channel.id] = board
            await board.open()

    async def uno(self, message: discord.Message, option: str) -> None:
        """Handle "?uno", "?uno quit" and "?uno stop"."""
        channel, author = message.channel, message.author
        if not channel.permissions_for(message.guild.me).send_messages:
            return
        if self.quip_limit.get_bucket(message).update_rate_limit():
            return
        table = self.uno_tables.get(channel.id)

        if option not in ("", "quit", "stop"):
            await self.say(message, "Try `?uno`, `?uno quit` or `?uno stop`.")
        elif table is None:
            if option:
                await self.say(message, "There's no UNO game here. Type `?uno` to start one.")
                return
            table = Table(
                channel,
                host=Player(author.id, display_name(message)),
                redwood=Player(self.user.id, "Redwood", is_bot=True),
                on_close=lambda: self.uno_tables.pop(channel.id, None),
            )
            self.uno_tables[channel.id] = table
            await table.open()
        elif option == "stop":
            if author.id != table.host_id and not channel.permissions_for(author).manage_messages:
                await self.say(message, "Only whoever started the game, or a moderator, can stop it.")
                return
            table.close()
            await table.post("🃏 UNO stopped. Nobody wins.", None)
        elif table.game is None:
            await self.say(message, "There's already a lobby open here. Use its buttons.")
        elif option == "quit":
            player = table.find(author.id)
            if player is None:
                await self.say(message, "You're not in this game.")
            else:
                await table.leave(player)
        else:
            # Bring the running game back to the bottom of the chat.
            await table.show()

    async def while_typing(self, message: discord.Message, ask):
        """Show "Redwood is typing" while waiting for `ask()`, and return its result."""
        try:
            async with message.channel.typing():
                return await ask()
        except discord.HTTPException as error:
            log.warning("Could not type in #%s: %s", message.channel, error)
            return None

    async def say(
        self, message: discord.Message, text: str | None, **extras
    ) -> None:
        """Reply to `message`, without pinging anyone unless told to."""
        extras.setdefault("allowed_mentions", discord.AllowedMentions.none())
        try:
            await message.reply(
                text,
                mention_author=False,
                **extras,
            )
        except discord.HTTPException as error:
            log.warning("Could not reply in #%s: %s", message.channel, error)

    def is_manager(self, user_id: int) -> bool:
        return limits.is_manager(user_id)

    def not_manager(self, user_id: int) -> str | None:
        """What to tell someone who isn't the manager, or None if they are."""
        if not self.manager_id:
            return "I don't have a manager yet. Set `MANAGER_ID` in redwood.env."
        return None if self.is_manager(user_id) else "Only my manager can do that."

    def is_mentioned(self, message: discord.Message) -> bool:
        # mentions covers a typed @mention and a reply to the bot with the ping
        # left on, but not @everyone. Discord also gives the bot a role with the
        # same name, which people often pick from the autocomplete by accident.
        if self.user in message.mentions:
            return True
        role = message.guild.self_role if message.guild else None
        return role is not None and role in message.role_mentions


def display_name(message: discord.Message) -> str:
    return discord.utils.escape_markdown(message.author.display_name)


def find_target(message: discord.Message, rest: str):
    """Return the first person typed in `rest`, the text after the command, or
    else the person being replied to, or None."""
    # Discord doesn't keep `mentions` in typed order.
    people = {person.id: person for person in message.mentions}
    typed = [int(i) for i in re.findall(r"<@!?(\d+)>", rest)]
    target = next((people[i] for i in typed if i in people), None)
    if target is None and not typed and message.mentions:
        target = message.mentions[0]
    return target


def named_people(message: discord.Message, rest: str) -> list:
    """Return everyone typed in `rest`, in order and once each, or else the
    person being replied to."""
    known = {person.id: person for person in message.mentions}
    typed = dict.fromkeys(int(i) for i in re.findall(r"<@!?(\d+)>", rest))
    people = [known[i] for i in typed if i in known]
    if not typed and message.mentions:
        people = [message.mentions[0]]
    return people


async def avatar_of(person) -> bytes | None:
    """Fetch someone's avatar as a PNG, or None if that fails."""
    try:
        return await person.display_avatar.replace(size=256, format="png").read()
    except (discord.DiscordException, aiohttp.ClientError, TimeoutError, ValueError) as error:
        log.warning("Could not fetch an avatar: %s: %s", type(error).__name__, error)
        return None


def stop_reason() -> str:
    """Why the service is stopping the bot, as left by the service script."""
    try:
        # Ignore a note left over from some earlier stop.
        if time.time() - REASON_FILE.stat().st_mtime < 60:
            reason = REASON_FILE.read_text().strip()
            if reason in ("restarting", "shutting down"):
                return reason
    except (OSError, ValueError):
        pass
    return "stopping"


def has_picture(message) -> bool:
    """Whether a message has a picture in it, attached or in a card."""
    return any(
        (file.content_type or "").startswith("image/")
        for file in getattr(message, "attachments", [])
    ) or any(embed.image or embed.thumbnail for embed in getattr(message, "embeds", []))


def daily_limit(setting: str, default: int) -> int:
    value = os.environ.get(setting, "").strip() or str(default)
    if not value.isdecimal():
        sys.exit(f"{setting} must be a whole number")
    return int(value)


@app_commands.command(description="Check that Redwood is alive")
async def ping(interaction: discord.Interaction) -> None:
    latency = interaction.client.latency * 1000
    await interaction.response.send_message(f"Pong! {latency:.0f} ms")


@app_commands.command(description="What Redwood is running on")
async def about(interaction: discord.Interaction) -> None:
    await interaction.response.send_message(
        f"**Codename Redwood**\n"
        f"{platform.system()} {platform.release()}, "
        f"Python {platform.python_version()}, "
        f"discord.py {discord.__version__}",
        ephemeral=True,  # only the person who ran it sees the reply
    )


def main() -> None:
    token = os.environ.get("DISCORD_TOKEN", "").strip()
    guild_id = os.environ.get("DISCORD_GUILD_ID", "").strip()
    if not token:
        sys.exit("DISCORD_TOKEN is not set")
    if not guild_id.isdecimal():
        sys.exit("DISCORD_GUILD_ID must be your server's numeric ID")

    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    brain = None
    if api_key:
        brain = Brain(
            api_key, limit=daily_limit("CLAUDE_DAILY_LIMIT", 200), file=DATA_DIR / "claude.json"
        )

    flux_key = os.environ.get("BFL_API_KEY", "").strip()
    artist = None
    if flux_key:
        artist = Artist(
            flux_key,
            server_limit=daily_limit("DRAW_DAILY_LIMIT", 30),
            person_limit=daily_limit("DRAW_PERSON_LIMIT", 5),
            usage_file=DATA_DIR / "draws.json",
        )

    filmer = None
    films = daily_limit("VIDEO_DAILY_LIMIT", 5)
    if flux_key and films:  # a limit of 0 switches it off
        filmer = Filmer(
            flux_key,
            server_limit=films,
            person_limit=daily_limit("VIDEO_PERSON_LIMIT", 2),
            usage_file=DATA_DIR / "videos.json",
        )

    yomama.daily_limit = daily_limit("YOMAMA_DAILY_LIMIT", 100)
    textreact.daily_limit = daily_limit("TEXTREACT_DAILY_LIMIT", 100)
    memories.daily_limit = daily_limit("MEMORY_DAILY_LIMIT", 50)

    news = None
    if api_key:
        news = News(
            api_key,
            server_limit=daily_limit("NEWS_DAILY_LIMIT", 20),
            person_limit=daily_limit("NEWS_PERSON_LIMIT", 5),
            file=DATA_DIR / "news.json",
        )

    brave_key = os.environ.get("BRAVE_API_KEY", "").strip()
    images = None
    if brave_key:
        images = ImageSearch(
            brave_key,
            server_limit=daily_limit("IMAGE_DAILY_LIMIT", 30),
            person_limit=daily_limit("IMAGE_PERSON_LIMIT", 10),
            file=DATA_DIR / "images.json",
        )
    else:
        print("BRAVE_API_KEY is not set: ?imagesearch is switched off", file=sys.stderr)

    costs.start(DATA_DIR / "costs.json")
    bot = Redwood(int(guild_id), brain, artist, news, images, filmer)
    channel_id = os.environ.get("STATUS_CHANNEL_ID", "").strip()
    if channel_id and not channel_id.isdecimal():
        sys.exit("STATUS_CHANNEL_ID must be a channel's numeric ID")
    if channel_id:
        bot.status_channel = int(channel_id)
    else:
        print("STATUS_CHANNEL_ID is not set: not announcing starts and stops", file=sys.stderr)
    board_id = os.environ.get("STARBOARD_CHANNEL_ID", "").strip()
    if board_id and not board_id.isdecimal():
        sys.exit("STARBOARD_CHANNEL_ID must be a channel's numeric ID")
    if board_id:
        bot.starboard = Starboard(bot, int(board_id), DATA_DIR / "starboard.json")
    else:
        print("STARBOARD_CHANNEL_ID is not set: the starboard is switched off", file=sys.stderr)
    if not bot.levels.channel_id:
        print("LEVEL_UP_CHANNEL_ID is not set: not announcing new levels", file=sys.stderr)
    if not bot.manager_id:
        print("MANAGER_ID is not set: nobody can use ?costs, ?addxp and the like", file=sys.stderr)
    bot.tree.add_command(ping)
    bot.tree.add_command(about)
    bot.tree.add_command(textreact.menu)
    for command in slash.build(COMMANDS):
        bot.tree.add_command(command)
    if brain is not None:
        # Lets Redwood answer "what can you do?" correctly when mentioned.
        brain_module.PERSONA += (
            "\n\nIf someone asks what you can do, tell them in your own voice using "
            "only this list, and point them to ?help. People have to type the "
            "commands themselves; you can't run them.\n" + bot.menu.everything()
        )
    if brain is None:
        print("ANTHROPIC_API_KEY is not set: using quips.py for mentions", file=sys.stderr)
    if artist is None:
        print("BFL_API_KEY is not set: ?draw and ?videogen are switched off", file=sys.stderr)
    if not bot.locations.contact:
        print("CONTACT is not set: ?locationshow shows maps without photos", file=sys.stderr)
    try:
        bot.run(token, root_logger=True)
    except discord.PrivilegedIntentsRequired:
        sys.exit(
            "Turn on Message Content Intent in the Developer Portal: "
            "your application > Bot > Privileged Gateway Intents."
        )
    except discord.LoginFailure:
        sys.exit("Discord rejected DISCORD_TOKEN. Reset it in the Developer Portal.")


if __name__ == "__main__":
    main()
