# SPDX-License-Identifier: BSD-2-Clause
"""UNO for ?uno. Game holds the rules; Table and the views run it in Discord.

Hands are shown in ephemeral messages, which only the player can see. Games
live in memory, so restarting the bot ends them.
"""

import asyncio
import logging
import random
from collections import Counter, deque
from typing import NamedTuple

import discord

log = logging.getLogger("redwood.uno")

MAX_PLAYERS = 10
HAND_SIZE = 7
TURN_SECONDS = 120  # then a card is drawn for you and you lose the turn
MISSES_ALLOWED = 2  # miss this many turns in a row and you're out
LOBBY_SECONDS = 600
BOT_SECONDS = 4  # Redwood's thinking time, which is also time to call UNO

COLORS = {"R": ("🔴", "Red"), "Y": ("🟡", "Yellow"), "G": ("🟢", "Green"), "B": ("🔵", "Blue")}
RULES = (
    "Match the top card's color, number or symbol, or play a Wild. A Wild +4 only "
    "works if you have none of the current color. If you can't play, draw a card. "
    "Down to one card? Press **UNO!** before someone else does, or you draw 2."
)
BOT_WINS = [
    "Beaten by a tree. Frame it. 🌲",
    "I have been shuffling for 2,000 years. You never stood a chance.",
    "Don't feel bad. Actually, do. 🃏",
]
BOT_LOSES = [
    "I let you win. The cards are made of my relatives.",
    "Beginner's luck. I demand a rematch. 😤",
    "I'll remember this. My rings record everything.",
]


class Card(NamedTuple):
    color: str  # R, Y, G or B, or W for a wild
    value: str  # 0-9, Skip, Reverse, +2, Wild or Wild +4

    @property
    def emoji(self) -> str:
        return "🌈" if self.color == "W" else COLORS[self.color][0]

    @property
    def label(self) -> str:
        return self.value if self.color == "W" else f"{COLORS[self.color][1]} {self.value}"

    def __str__(self) -> str:
        return f"{self.emoji} {self.label}"


def new_deck() -> list[Card]:
    """The standard 108 cards."""
    deck = []
    for color in COLORS:
        deck.append(Card(color, "0"))
        for value in [*"123456789", "Skip", "Reverse", "+2"]:
            deck += [Card(color, value)] * 2
    return deck + [Card("W", "Wild")] * 4 + [Card("W", "Wild +4")] * 4


class Player:
    def __init__(self, id: int, name: str, is_bot: bool = False):
        self.id = id
        self.name = name
        self.is_bot = is_bot
        self.hand: list[Card] = []
        self.missed = 0


class Game:
    """The rules. Nothing here waits, so each move is all-or-nothing."""

    def __init__(self, players: list[Player]):
        self.players = players
        self.pile = new_deck()
        random.shuffle(self.pile)
        self.direction = 1
        self.turn = random.randrange(len(players))
        self.turn_number = 0  # changes every turn, so old buttons can be spotted
        self.drawn: Card | None = None  # drawn this turn and playable
        self.exposed: Player | None = None  # has one card and hasn't called UNO
        self.winner: Player | None = None
        self.events: deque[str] = deque(maxlen=4)
        for player in players:
            player.hand = [self.pile.pop() for _ in range(HAND_SIZE)]
        # Start on a number card, to keep the opening simple.
        first = next(i for i, card in enumerate(self.pile) if card.value.isdigit())
        self.discard = [self.pile.pop(first)]
        self.color = self.discard[0].color

    @property
    def current(self) -> Player:
        return self.players[self.turn]

    @property
    def top(self) -> Card:
        return self.discard[-1]

    def playable(self, player: Player) -> list[Card]:
        """The different cards `player` may play now, in hand order."""
        options = [self.drawn] if self.drawn else sorted(set(player.hand))
        return [card for card in options if self._fits(player, card)]

    def _fits(self, player: Player, card: Card) -> bool:
        if card.value == "Wild +4":
            return all(other.color != self.color for other in player.hand)
        return card.color in ("W", self.color) or card.value == self.top.value

    def play(self, card: Card, color: str | None = None) -> None:
        """Play a card for the current player. `color` is needed for wilds."""
        player = self.current
        if card not in self.playable(player):
            raise ValueError("that card can't be played")
        if card.color == "W" and color not in COLORS:
            raise ValueError("a wild needs a color")
        self.exposed = None
        player.hand.remove(card)
        self.discard.append(card)
        self.color = color if card.color == "W" else card.color
        event = f"**{player.name}** played {card}"
        if card.color == "W":
            event += f" and chose {COLORS[color][0]} {COLORS[color][1]}"

        if not player.hand:
            self.winner = player
            self.events.append(event)
            return
        if len(player.hand) == 1:
            self.exposed = player

        steps = 1
        if card.value == "Reverse":
            self.direction = -self.direction
            if len(self.players) == 2:
                steps = 2  # with two players it works like a Skip
        victim = self.players[(self.turn + self.direction) % len(self.players)]
        if card.value == "Skip":
            steps = 2
            event += f". **{victim.name}** is skipped"
        elif card.value in ("+2", "Wild +4"):
            steps = 2
            count = self._deal(victim, int(card.value[-1]))
            event += f". **{victim.name}** draws {count} and is skipped"
        self.events.append(event)
        self._advance(steps)

    def draw(self) -> Card | None:
        """Draw for the current player. The turn ends unless the card fits."""
        player = self.current
        self.exposed = None
        if not self._deal(player, 1):
            self.events.append(f"**{player.name}** passed: no cards left to draw")
            self._advance(1)
            return None
        card = player.hand[-1]
        if self._fits(player, card):
            self.drawn = card
        else:
            self.events.append(f"**{player.name}** drew a card")
            self._advance(1)
        return card

    def keep(self) -> None:
        """End the turn, keeping the card just drawn."""
        self.events.append(f"**{self.current.name}** drew a card")
        self._advance(1)

    def call_uno(self, caller: Player) -> str:
        """Call UNO for yourself, or catch someone who forgot."""
        exposed = self.exposed
        if exposed is None:
            return "Nobody to call right now."
        self.exposed = None
        if exposed is caller:
            self.events.append(f"**{caller.name}** called **UNO!**")
            return "UNO called. You're safe."
        count = self._deal(exposed, 2)
        self.events.append(
            f"**{caller.name}** caught **{exposed.name}** not calling UNO: draw {count}"
        )
        return f"Got them! {exposed.name} draws {count}."

    def remove(self, player: Player) -> None:
        """Take a player out and put their cards under the pile."""
        index = self.players.index(player)
        was_current = index == self.turn
        self.pile[:0] = player.hand
        player.hand = []
        if self.exposed is player:
            self.exposed = None
        self.players.pop(index)
        if len(self.players) == 1:
            self.turn = 0
            self.winner = self.players[0]
            return
        if index < self.turn:
            self.turn -= 1
        elif was_current:
            if self.direction == -1:
                self.turn -= 1
            self.turn %= len(self.players)
            self.turn_number += 1
            self.drawn = None

    def bot_move(self) -> None:
        """Play one turn for Redwood."""
        player = self.current
        if not self.playable(player):
            self.draw()
            if self.current is not player or self.drawn is None:
                return
        options = self.playable(player)
        # Save wilds for when nothing else fits, and hit anyone close to winning.
        rival = self.players[(self.turn + self.direction) % len(self.players)]
        nasty = ("Skip", "+2", "Reverse") if len(rival.hand) <= 2 else ()
        colors = Counter(card.color for card in player.hand if card.color != "W")
        card = max(
            options,
            key=lambda c: (c.color != "W", c.value in nasty, colors[c.color]),
        )
        best = colors.most_common(1)[0][0] if colors else random.choice(list(COLORS))
        self.play(card, best if card.color == "W" else None)

    def _deal(self, player: Player, count: int) -> int:
        """Give cards from the pile, reshuffling if needed. Returns how many."""
        dealt = 0
        while dealt < count:
            if not self.pile:
                self.pile, self.discard = self.discard[:-1], self.discard[-1:]
                random.shuffle(self.pile)
                if not self.pile:
                    break
            player.hand.append(self.pile.pop())
            dealt += 1
        return dealt

    def _advance(self, steps: int) -> None:
        self.turn = (self.turn + self.direction * steps) % len(self.players)
        self.turn_number += 1
        self.drawn = None


class Table:
    """One channel's game, from lobby to finish."""

    def __init__(self, channel, host: Player, redwood: Player, on_close):
        self.channel = channel
        self.host_id = host.id
        self.redwood = redwood
        self.players = [host]
        self.game: Game | None = None
        self.message: discord.Message | None = None
        self.on_close = on_close
        self.closed = False
        self._posting = asyncio.Lock()
        self._tasks: set[asyncio.Task] = set()

    def find(self, user_id: int) -> Player | None:
        players = self.game.players if self.game else self.players
        return next((p for p in players if p.id == user_id), None)

    # Lobby

    async def open(self) -> bool:
        """Post the lobby. Returns False if the channel didn't accept it."""
        try:
            self.message = await self.channel.send(self.lobby_text(), view=LobbyView(self))
        except discord.HTTPException as error:
            log.warning("Could not open a lobby in #%s: %s", self.channel, error)
            self.close()
            return False
        return True

    def lobby_text(self) -> str:
        names = "\n".join(f"• {p.name}" for p in self.players)
        return (
            f"🃏 **UNO!** Started by **{self.players[0].name}**\n{names}\n\n{RULES}\n"
            "-# Start on your own and you'll play against Redwood."
        )

    def deal(self) -> None:
        if len(self.players) == 1:
            self.players.append(self.redwood)
        self.game = Game(list(self.players))

    # Playing

    def table_text(self) -> str:
        game = self.game
        top = str(game.top)
        if game.top.color == "W":
            emoji, name = COLORS[game.color]
            top += f" (color is {emoji} **{name}**)"
        lines = ["🃏 **UNO**", *(f"> {event}" for event in game.events), f"## {top}"]
        # List players in playing order, starting with whoever's turn it is.
        for step in range(len(game.players)):
            player = game.players[(game.turn + game.direction * step) % len(game.players)]
            count = len(player.hand)
            cards = "1 card" if count == 1 else f"{count} cards"
            lines.append(f"{'➡️' if step == 0 else '▫️'} {player.name}: {cards}")
        if game.current.is_bot:
            lines.append("\nRedwood is thinking… 🌲")
        else:
            lines.append(f"\n<@{game.current.id}>, your turn! Press **My cards**.")
        return "\n".join(lines)

    async def next_turn(self) -> None:
        """Show the table after a move and wait for the next one."""
        if self.closed:
            return
        if self.game.winner:
            await self.finish()
            return
        turn = self.game.turn_number
        await self.post(self.table_text(), TableView(self))
        if not self.closed:
            task = asyncio.create_task(self._wait_for_turn(turn))
            self._tasks.add(task)  # keeps the task from being thrown away early
            task.add_done_callback(self._tasks.discard)

    async def _wait_for_turn(self, turn: int) -> None:
        """Play Redwood's turn, or step in if a person takes too long."""
        try:
            player = self.game.current
            await asyncio.sleep(BOT_SECONDS if player.is_bot else TURN_SECONDS)
            if self.closed or self.game.turn_number != turn:
                return  # they moved in time
            if player.is_bot:
                self._redwood_turn(player)
            else:
                self._skip_sleeper(player)
            await self.next_turn()
        except Exception:
            log.exception("UNO game failed in #%s", self.channel)
            self.close()

    def _redwood_turn(self, redwood: Player) -> None:
        exposed = self.game.exposed
        if exposed and exposed is not redwood and random.random() < 0.6:
            self.game.call_uno(redwood)
        self.game.bot_move()
        # He sometimes forgets to call UNO, so people can catch him.
        if self.game.exposed is redwood and random.random() < 0.75:
            self.game.call_uno(redwood)

    def _skip_sleeper(self, player: Player) -> None:
        player.missed += 1
        if player.missed >= MISSES_ALLOWED:
            self.game.events.append(f"**{player.name}** fell asleep and was removed 💤")
            self.game.remove(player)
            return
        self.game.events.append(f"**{player.name}** took too long 💤")
        if self.game.drawn is None:
            self.game.draw()
        if self.game.drawn is not None:
            self.game.keep()

    async def leave(self, player: Player) -> None:
        was_current = self.game.current is player
        self.game.events.append(f"**{player.name}** left the game")
        self.game.remove(player)
        if was_current or self.game.winner:
            await self.next_turn()
        else:
            await self.refresh()

    async def finish(self) -> None:
        winner = self.game.winner
        lines = ["🃏 **UNO**", *(f"> {event}" for event in self.game.events)]
        if winner.is_bot and len(self.game.players) == 1:
            lines.append("\nEveryone left, so nobody wins.")
        else:
            lines.append(f"\n🏆 **{winner.name}** wins!")
            if self.redwood in self.players:
                lines.append(random.choice(BOT_WINS if winner.is_bot else BOT_LOSES))
        self.close()
        await self.post("\n".join(lines), None)

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.on_close()

    # Showing the table

    async def post(self, text: str, view: discord.ui.View | None) -> None:
        """Put the table at the bottom of the channel, replacing the old one."""
        async with self._posting:
            old = self.message
            extras = {"view": view} if view else {}
            try:
                self.message = await self.channel.send(
                    text,
                    allowed_mentions=discord.AllowedMentions(
                        everyone=False, roles=False, users=True
                    ),
                    **extras,
                )
            except discord.HTTPException as error:
                log.warning("Could not post UNO in #%s: %s", self.channel, error)
                self.close()
                return
            if old is not None:
                try:
                    await old.delete()
                except discord.HTTPException:
                    pass  # someone already deleted it

    async def show(self) -> None:
        """Move the running game to the bottom without affecting the turn."""
        await self.post(self.table_text(), TableView(self))

    async def refresh(self) -> None:
        """Update the table where it is."""
        async with self._posting:
            if self.closed or self.message is None:
                return
            try:
                await self.message.edit(content=self.table_text())
            except discord.HTTPException as error:
                log.warning("Could not update UNO in #%s: %s", self.channel, error)


async def whisper(interaction: discord.Interaction, text: str, **extras) -> None:
    """Answer a button press so that only that person sees it."""
    await interaction.response.send_message(text, ephemeral=True, **extras)


class LobbyView(discord.ui.View):
    def __init__(self, table: Table):
        super().__init__(timeout=LOBBY_SECONDS)
        self.table = table

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.table.closed or self.table.game:
            await whisper(interaction, "This lobby is closed. Type `?uno` for a new one.")
            return False
        return True

    async def _update(self, interaction: discord.Interaction) -> None:
        await interaction.response.edit_message(content=self.table.lobby_text())

    async def _host_only(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.table.host_id:
            return True
        await whisper(interaction, "Only the person who started the game can do that.")
        return False

    @discord.ui.button(label="Join", style=discord.ButtonStyle.success)
    async def join(self, interaction: discord.Interaction, _) -> None:
        if self.table.find(interaction.user.id):
            await whisper(interaction, "You're already in.")
        elif len(self.table.players) >= MAX_PLAYERS:
            await whisper(interaction, "The table is full.")
        else:
            name = discord.utils.escape_markdown(interaction.user.display_name)
            self.table.players.append(Player(interaction.user.id, name))
            await self._update(interaction)

    @discord.ui.button(label="Leave", style=discord.ButtonStyle.secondary)
    async def leave(self, interaction: discord.Interaction, _) -> None:
        player = self.table.find(interaction.user.id)
        if player is None:
            await whisper(interaction, "You're not in this game.")
        elif player.id == self.table.host_id:
            await whisper(interaction, "You started it. Use **Cancel** instead.")
        else:
            self.table.players.remove(player)
            await self._update(interaction)

    @discord.ui.button(label="Redwood in/out", style=discord.ButtonStyle.secondary, emoji="🌲")
    async def redwood(self, interaction: discord.Interaction, _) -> None:
        if not await self._host_only(interaction):
            return
        players = self.table.players
        if self.table.redwood in players:
            players.remove(self.table.redwood)
        elif len(players) >= MAX_PLAYERS:
            await whisper(interaction, "The table is full.")
            return
        else:
            players.append(self.table.redwood)
        await self._update(interaction)

    @discord.ui.button(label="Start", style=discord.ButtonStyle.primary)
    async def start(self, interaction: discord.Interaction, _) -> None:
        if await self._host_only(interaction):
            self.stop()
            # Deal before waiting on Discord, so a double click can't deal twice.
            self.table.deal()
            await interaction.response.defer()
            await self.table.next_turn()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.danger)
    async def cancel(self, interaction: discord.Interaction, _) -> None:
        if await self._host_only(interaction):
            self.stop()
            self.table.close()
            await interaction.response.edit_message(content="🃏 UNO canceled.", view=None)

    async def on_timeout(self) -> None:
        if self.table.game or self.table.closed:
            return
        self.table.close()
        try:
            await self.table.message.edit(
                content="🃏 Nobody started this UNO game, so I put the cards away.", view=None
            )
        except discord.HTTPException:
            pass


class TableView(discord.ui.View):
    """The public buttons under the table."""

    def __init__(self, table: Table):
        super().__init__(timeout=None)
        self.table = table

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.table.closed:
            await whisper(interaction, "This game is over. Type `?uno` for a new one.")
            return False
        if self.table.find(interaction.user.id) is None:
            await whisper(interaction, "You're not in this game.")
            return False
        return True

    @discord.ui.button(label="My cards", style=discord.ButtonStyle.primary, emoji="🃏")
    async def cards(self, interaction: discord.Interaction, _) -> None:
        player = self.table.find(interaction.user.id)
        await whisper(interaction, hand_text(self.table, player), **hand_view(self.table, player))

    @discord.ui.button(label="UNO!", style=discord.ButtonStyle.danger)
    async def uno(self, interaction: discord.Interaction, _) -> None:
        result = self.table.game.call_uno(self.table.find(interaction.user.id))
        await whisper(interaction, result)
        await self.table.refresh()


def hand_text(table: Table, player: Player, note: str = "") -> str:
    cards = " · ".join(str(card) for card in sorted(player.hand))
    lines = [note] if note else []
    lines.append(f"**Your cards ({len(player.hand)}):** {cards}"[:1700])
    game = table.game
    if game.current is not player:
        lines.append("It's not your turn yet.")
    elif game.drawn:
        lines.append(f"You drew {game.drawn}. Play it or keep it?")
    elif not game.playable(player):
        lines.append("Nothing fits. Draw a card.")
    return "\n".join(lines)


def hand_view(table: Table, player: Player) -> dict:
    """The buttons that go with a hand, as arguments for sending a message."""
    if table.game.current is player and not table.game.winner:
        return {"view": HandView(table, player)}
    return {}


class PrivateView(discord.ui.View):
    """Buttons in a player's private message, good for one turn only."""

    def __init__(self, table: Table, player: Player):
        super().__init__(timeout=TURN_SECONDS + 30)
        self.table = table
        self.player = player
        self.turn = table.game.turn_number

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        game = self.table.game
        if self.table.closed or game.turn_number != self.turn or game.current is not self.player:
            await interaction.response.edit_message(
                content="That turn is over. Press **My cards** on the table again.", view=None
            )
            return False
        self.player.missed = 0
        return True

    async def moved(self, interaction: discord.Interaction, note: str) -> None:
        """Show the result privately, then move the table on."""
        game, player = self.table.game, self.player
        if game.winner is player:
            text, view = "🏆 That was your last card. You win!", None
        else:
            text = f"{note}\n**Cards left:** {len(player.hand)}"
            view = UnoView(self.table, player) if game.exposed is player else None
            if view:
                text += "\n**One card left! Call it, quick!**"
        await interaction.response.edit_message(content=text, view=view)
        await self.table.next_turn()


class HandView(PrivateView):
    def __init__(self, table: Table, player: Player):
        super().__init__(table, player)
        options = [
            discord.SelectOption(label=card.label, emoji=card.emoji, value="|".join(card))
            for card in table.game.playable(player)[:25]  # Discord's limit
        ]
        if options:
            self.pick.options = options
        else:
            self.remove_item(self.pick)
        if table.game.drawn:
            self.draw.label = "Keep it"

    @discord.ui.select(placeholder="Play a card…", options=[discord.SelectOption(label="-")])
    async def pick(self, interaction: discord.Interaction, select: discord.ui.Select) -> None:
        card = Card(*select.values[0].split("|"))
        if card not in self.table.game.playable(self.player):
            await self._show_hand(interaction, "You can't play that now.")
        elif card.color == "W":
            await interaction.response.edit_message(
                content=f"{card}: pick a color.", view=ColorView(self.table, self.player, card)
            )
        else:
            self.table.game.play(card)
            await self.moved(interaction, f"You played {card}.")

    @discord.ui.button(label="Draw a card", style=discord.ButtonStyle.secondary, row=1)
    async def draw(self, interaction: discord.Interaction, _) -> None:
        game = self.table.game
        if game.drawn:
            card = game.drawn
            game.keep()
            await self.moved(interaction, f"You kept {card}.")
            return
        card = game.draw()
        if game.drawn:
            await self._show_hand(interaction)
        elif card:
            await self.moved(interaction, f"You drew {card}. It doesn't fit, so your turn is over.")
        else:
            await self.moved(interaction, "There were no cards left to draw.")

    async def _show_hand(self, interaction: discord.Interaction, note: str = "") -> None:
        await interaction.response.edit_message(
            content=hand_text(self.table, self.player, note),
            view=HandView(self.table, self.player),
        )


class ColorView(PrivateView):
    def __init__(self, table: Table, player: Player, card: Card):
        super().__init__(table, player)
        self.card = card
        for color, (emoji, name) in COLORS.items():
            button = discord.ui.Button(label=name, emoji=emoji)
            button.callback = self._chooser(color)
            self.add_item(button)
        back = discord.ui.Button(label="Back", row=1)
        back.callback = self._back
        self.add_item(back)

    def _chooser(self, color: str):
        async def choose(interaction: discord.Interaction) -> None:
            self.table.game.play(self.card, color)
            await self.moved(interaction, f"You played {self.card}.")

        return choose

    async def _back(self, interaction: discord.Interaction) -> None:
        await interaction.response.edit_message(
            content=hand_text(self.table, self.player), view=HandView(self.table, self.player)
        )


class UnoView(discord.ui.View):
    """A private UNO! button for someone who just got down to one card."""

    def __init__(self, table: Table, player: Player):
        super().__init__(timeout=TURN_SECONDS)
        self.table = table
        self.player = player

    @discord.ui.button(label="UNO!", style=discord.ButtonStyle.danger)
    async def uno(self, interaction: discord.Interaction, _) -> None:
        game = self.table.game
        if self.table.closed or game.exposed is not self.player:
            await interaction.response.edit_message(content="Too late!", view=None)
            return
        result = game.call_uno(self.player)
        await interaction.response.edit_message(content=result, view=None)
        await self.table.refresh()
