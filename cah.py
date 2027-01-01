# SPDX-License-Identifier: BSD-2-Clause
"""A fill-in-the-blank party game for ?cah. The cards are in cah_cards.py.

Party runs one channel's game from a single task, run(). Hands are shown in
ephemeral messages, which only the player can see. Games live in memory, so
restarting the bot ends them.
"""

import asyncio
import logging
import random
import time

import discord

import cah_cards

log = logging.getLogger("redwood.cah")

MAX_PLAYERS = 10
HAND_SIZE = 7
WIN_SCORE = 5
PLAY_SECONDS = 90
JUDGE_SECONDS = 60
RESULT_SECONDS = 8
LOBBY_SECONDS = 600
REFRESH_SECONDS = 1  # wait this long so one update can cover several plays
MISSES_ALLOWED = 2  # miss this many turns in a row and you're out
GAP = "____"


class Player:
    def __init__(self, id: int, name: str, is_bot: bool = False):
        self.id = id
        self.name = name
        self.is_bot = is_bot
        self.hand: list[str] = []
        self.score = 0
        self.missed = 0


class Deck:
    """Deals cards, reshuffling the used ones when it runs out."""

    def __init__(self, cards: list[str]):
        self.cards = random.sample(cards, len(cards))
        self.used: list[str] = []

    def draw(self) -> str:
        if not self.cards:
            self.cards, self.used = random.sample(self.used, len(self.used)), []
        return self.cards.pop()


def gaps(black: str) -> int:
    """How many white cards a black card needs."""
    return max(1, black.count(GAP))


def show(text: str) -> str:
    """Show a card without Discord formatting it."""
    return discord.utils.escape_markdown(text)


def listed(cards: list[str], limit: int, mark: str = "") -> str:
    """Show someone's cards in a list, each cut to `limit` characters."""
    short = (c if len(c) <= limit else c[: limit - 1] + "…" for c in cards)
    return " / ".join(f"{mark}{show(card)}{mark}" for card in short)


def fitting(write) -> str:
    """Call write(limit) with shorter cards until the text fits Discord."""
    for limit in (100, 60, 30):
        text = write(limit)
        if len(text) <= 1950:
            break
    return text


def fill(black: str, whites: list[str]) -> str:
    """Put white cards into a black card's gaps, in bold."""
    if GAP not in black:
        return f"{show(black)} **{show(whites[0])}**"
    pieces = black.split(GAP)
    text = show(pieces[0])
    for white, piece in zip(whites, pieces[1:]):
        text += f"**{show(white)}**{show(piece)}"
    return text


class Party:
    """One channel's game."""

    def __init__(self, channel, host: Player, redwood: Player, on_close):
        self.channel = channel
        self.host_id = host.id
        self.redwood = redwood
        self.players = [host]
        self.on_close = on_close
        self.closed = False
        self.started = False
        self.message: discord.Message | None = None
        black, white = cah_cards.load()
        self.black_deck, self.white_deck = Deck(black), Deck(white)
        self.round = 0  # also lets old buttons know they're out of date
        self.phase = ""  # "play" or "judge" while waiting for people
        self.black = ""
        self.judge: Player | None = None
        self.played: dict[int, list[str]] = {}  # player ID -> white cards
        self.order: list[int] = []  # player IDs in the order shown to the judge
        self.choice: int | None = None  # the winning player's ID
        self.ends = 0
        self._moved = asyncio.Event()
        self._task: asyncio.Task | None = None
        self._refreshing = False
        self._showing_result = False

    def find(self, user_id: int) -> Player | None:
        return next((p for p in self.players if p.id == user_id), None)

    @property
    def people(self) -> list[Player]:
        return [p for p in self.players if not p.is_bot]

    def join(self, player: Player) -> None:
        self.players.append(player)
        if self.started:
            self._fill_hand(player)

    def _fill_hand(self, player: Player) -> None:
        while len(player.hand) < HAND_SIZE:
            player.hand.append(self.white_deck.draw())

    # Lobby

    def lobby_text(self) -> str:
        people = "\n".join(f"• {p.name}" for p in self.players)
        return (
            f"🃏 **CARDS AGAINST REDWOOD** Started by **{self.players[0].name}**\n{people}\n\n"
            "Each round, everyone fills in the blank with their funniest card, and the judge "
            f"picks a winner. First to {WIN_SCORE} points wins.\n"
            "-# You need 3 players. With only 2, Redwood joins in and plays cards at random."
        )

    async def open(self) -> None:
        try:
            self.message = await self.channel.send(self.lobby_text(), view=LobbyView(self))
        except discord.HTTPException as error:
            log.warning("Could not open a lobby in #%s: %s", self.channel, error)
            self.close()

    def begin(self) -> None:
        self.started = True
        self._task = asyncio.create_task(self._run_safely())

    # The game

    async def _run_safely(self) -> None:
        try:
            await self.run()
        except discord.HTTPException as error:
            log.warning("Card game stopped in #%s: %s", self.channel, error)
            self.close()
        except Exception:
            log.exception("Card game failed in #%s", self.channel)
            self.close()

    async def run(self) -> None:
        random.shuffle(self.players)
        turn = 0
        while True:
            if len(self.people) == 2 and self.redwood not in self.players:
                self.players.append(self.redwood)  # so the judge has a choice
            if len(self.people) < 2:
                await self.finish("Not enough people left to play.")
                return
            for player in self.players:
                self._fill_hand(player)
            # The judge's job goes round everyone except Redwood.
            self.judge = self.people[turn % len(self.people)]
            turn = self.people.index(self.judge) + 1
            winner = await self.play_round()
            if winner and winner.score >= WIN_SCORE:
                await self.finish()
                return
            await asyncio.sleep(RESULT_SECONDS)

    async def play_round(self) -> Player | None:
        """Play one round and return its winner, if there was one."""
        self.round += 1
        self.black = self.black_deck.draw()
        self.played, self.order, self.choice = {}, [], None
        if self.redwood in self.players:
            self.play(self.redwood, random.sample(self.redwood.hand, gaps(self.black)))

        await self._wait("play", PLAY_SECONDS, self.play_text, TableView)
        for player in self.people:
            if player.id not in self.played and player is not self.judge:
                self._missed(player)
        result, winner = "", None
        self.played = {i: cards for i, cards in self.played.items() if self.find(i)}
        if self.judge not in self.players:
            result = "The judge left, so nobody wins this round."
        elif not any(not self.find(i).is_bot for i in self.played):
            result = "Nobody played a card. Cowards."
        elif len(self.played) == 1:
            winner = self.find(next(iter(self.played)))
            result = "Only one person played, so they win by default."
        else:
            self.order = random.sample(list(self.played), len(self.played))
            await self._wait("judge", JUDGE_SECONDS, self.judge_text, JudgeView)
            winner = self.find(self.choice) if self.choice else None
            if self.judge not in self.players:
                result = "The judge left, so nobody wins this round."
            elif self.choice is None:
                self._missed(self.judge)
                result = "The judge fell asleep, so nobody wins this round. 💤"
            elif winner is None:
                result = "The winner left before collecting their point."
        if winner:
            winner.score += 1
        await self._edit(self.result_text(winner, result))
        self._showing_result = True
        for cards in self.played.values():
            self.white_deck.used += cards
        self.black_deck.used.append(self.black)
        return winner

    async def _wait(self, phase: str, seconds: float, text, view) -> None:
        """Show something, then wait until everyone needed has acted."""
        self.ends = int(time.time() + seconds)
        self._moved.clear()
        self.phase = phase
        try:
            await self._repost(text(), view(self))
            self._check()
            await asyncio.wait_for(self._moved.wait(), seconds)
        except TimeoutError:
            pass
        finally:
            self.phase = ""

    def waiting_on(self) -> list[Player]:
        return [p for p in self.players if p is not self.judge and p.id not in self.played]

    def _check(self) -> None:
        """Move on if there's nobody left to wait for."""
        judge_left = self.judge not in self.players
        if self.phase == "play" and (judge_left or not self.waiting_on()):
            self._moved.set()
        elif self.phase == "judge" and (judge_left or self.choice is not None):
            self._moved.set()

    def play(self, player: Player, cards: list[str]) -> None:
        for card in cards:
            player.hand.remove(card)
        self.played[player.id] = cards
        player.missed = 0
        self._check()

    def pick(self, player_id: int) -> None:
        self.choice = player_id
        self.judge.missed = 0
        self._check()

    def _missed(self, player: Player) -> None:
        player.missed += 1
        if player.missed >= MISSES_ALLOWED:
            self.remove(player)

    def remove(self, player: Player) -> None:
        self.players.remove(player)
        self.white_deck.used += player.hand
        player.hand = []
        self._check()

    async def finish(self, note: str = "") -> None:
        self.close()
        ranked = sorted(self.players, key=lambda p: -p.score)
        lines = ["🃏 **CARDS AGAINST REDWOOD: Final scores**"]
        if note:
            lines.append(note)
        lines += [f"{i}. **{p.name}**: {p.score}" for i, p in enumerate(ranked, 1)]
        if ranked and ranked[0].score >= WIN_SCORE:
            if ranked[0].is_bot:
                lines.append("\n🌲 I played cards AT RANDOM and I still beat you all.")
            else:
                lines.append(f"\n🏆 **{ranked[0].name}** wins! What a terrible person.")
        await self._repost("\n".join(lines), None)

    async def stop(self, note: str) -> None:
        if self._task is not None and self._task is not asyncio.current_task():
            self._task.cancel()
        if self.started:
            await self.finish(note)
        else:
            self.close()
            await self._edit(f"🃏 {note}")

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.phase = ""
            self.on_close()

    # Showing the game

    def scores(self) -> str:
        ranked = sorted(self.players, key=lambda p: -p.score)
        return "-# " + " · ".join(f"{p.name} {p.score}" for p in ranked)

    def _black_card(self) -> str:
        return f"## ⬛ {show(self.black)}"

    def play_text(self) -> str:
        waiting = self.waiting_on()
        need = "2 cards, in order" if gaps(self.black) == 2 else "a card"
        lines = [
            f"🃏 **Round {self.round}** · Judge: **{self.judge.name}**", self._black_card(),
            f"Press **My cards** and play {need}. Closes <t:{self.ends}:R>.",
        ]
        if waiting:
            lines.append("Waiting for " + " ".join(f"<@{p.id}>" for p in waiting))
        return "\n".join([*lines, self.scores()])

    def judge_text(self) -> str:
        return fitting(self._judge_text)

    def _judge_text(self, limit: int) -> str:
        lines = [f"🃏 **Round {self.round}** · The cards are in!", self._black_card()]
        for number, player_id in enumerate(self.order, 1):
            lines.append(f"{number}. {listed(self.played[player_id], limit, '**')}")
        lines.append(f"\n<@{self.judge.id}>, pick the winner. Closes <t:{self.ends}:R>.")
        return "\n".join(lines)

    def result_text(self, winner: Player | None, note: str) -> str:
        return fitting(lambda limit: self._result_text(winner, note, limit))

    def _result_text(self, winner: Player | None, note: str, limit: int) -> str:
        lines = [f"🃏 **Round {self.round}** · Judge: **{self.judge.name}**"]
        if winner:
            lines += [f"## {fill(self.black, self.played[winner.id])}",
                      f"🏆 **{winner.name}** gets the point!"]
        else:
            lines.append(self._black_card())
        if note:
            lines.append(note)
        others = [i for i in (self.order or self.played) if not winner or i != winner.id]
        for player_id in others:
            player = self.find(player_id)
            cards = listed(self.played[player_id], limit)
            lines.append(f"-# {player.name if player else 'Someone'}: {cards}")
        return "\n".join([*lines, self.scores()])

    async def refresh(self) -> None:
        """Update who's still to play. One update can cover several plays."""
        if self._refreshing:
            return
        self._refreshing = True
        try:
            await asyncio.sleep(REFRESH_SECONDS)
            if self.phase == "play" and not self._moved.is_set():
                await self.message.edit(content=self.play_text()[:2000])
        except discord.HTTPException as error:
            log.warning("Could not update the card game: %s", error)
        finally:
            self._refreshing = False

    async def _edit(self, text: str) -> None:
        try:
            await self.message.edit(content=text[:2000], view=None)
        except discord.NotFound:  # someone deleted it
            self.message = await self._send(text, None)

    async def _repost(self, text: str, view: discord.ui.View | None) -> None:
        """Post at the bottom of the channel. Results stay, other posts go."""
        old, keep = self.message, self._showing_result
        self._showing_result = False
        self.message = await self._send(text, view)
        if old is not None and not keep:
            try:
                await old.delete()
            except discord.HTTPException:
                pass  # someone already deleted it

    async def _send(self, text: str, view: discord.ui.View | None) -> discord.Message:
        return await self.channel.send(
            text[:2000],
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=True),
            **({"view": view} if view else {}),
        )


async def whisper(interaction: discord.Interaction, text: str, **extras) -> None:
    """Answer a button press so that only that person sees it."""
    await interaction.response.send_message(text, ephemeral=True, **extras)


def new_player(user) -> Player:
    return Player(user.id, discord.utils.escape_markdown(user.display_name))


class TableView(discord.ui.View):
    """The public buttons while people choose cards."""

    def __init__(self, party: Party):
        super().__init__(timeout=None)
        self.party = party
        self.round = party.round

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.party.closed or self.party.phase != "play" or self.party.round != self.round:
            await whisper(interaction, "Too late for this round.")
            return False
        return True

    @discord.ui.button(label="My cards", style=discord.ButtonStyle.primary, emoji="🃏")
    async def cards(self, interaction: discord.Interaction, _) -> None:
        party, player = self.party, self.party.find(interaction.user.id)
        if player is None:
            await whisper(interaction, "You're not in this game. Press **Join** to get in.")
        elif player is party.judge:
            await whisper(interaction, "You're the judge this round. Sit back and feel powerful.")
        elif player.id in party.played:
            cards = " / ".join(show(card) for card in party.played[player.id])
            await whisper(interaction, f"You already played **{cards}**.")
        else:
            await whisper(interaction, hand_text(party, []), view=HandView(party, player, []))

    @discord.ui.button(label="Join", style=discord.ButtonStyle.success)
    async def join(self, interaction: discord.Interaction, _) -> None:
        if self.party.find(interaction.user.id):
            await whisper(interaction, "You're already in.")
        elif len(self.party.players) >= MAX_PLAYERS:
            await whisper(interaction, "The game is full.")
        else:
            self.party.join(new_player(interaction.user))
            await whisper(interaction, "You're in! Press **My cards** to play this round.")
            await self.party.refresh()


def hand_text(party: Party, chosen: list[str]) -> str:
    text = f"⬛ {show(party.black)}\n"
    if gaps(party.black) == 1:
        return text + "Pick your funniest card."
    if not chosen:
        return text + "Pick a card for the **first** gap."
    return text + f"First: **{show(chosen[0])}**\nNow pick one for the **second** gap."


class HandView(discord.ui.View):
    """A player's private hand, good for one round."""

    def __init__(self, party: Party, player: Player, chosen: list[str]):
        super().__init__(timeout=PLAY_SECONDS + 30)
        self.party = party
        self.player = player
        self.chosen = chosen
        self.round = party.round
        self.pick.options = [
            discord.SelectOption(label=card, value=str(i))
            for i, card in enumerate(player.hand) if card not in chosen
        ]

    @discord.ui.select(placeholder="Your cards…", options=[discord.SelectOption(label="-")])
    async def pick(self, interaction: discord.Interaction, select: discord.ui.Select) -> None:
        party, player = self.party, self.player
        problem = None
        if party.closed or party.phase != "play" or party.round != self.round:
            problem = "Too late for this round."
        elif player not in party.players:
            problem = "You're not in this game anymore."
        elif player.id in party.played:
            problem = "You already played this round."
        if problem:
            await interaction.response.edit_message(content=problem, view=None)
            return
        chosen = [*self.chosen, player.hand[int(select.values[0])]]
        if len(chosen) < gaps(party.black):
            await interaction.response.edit_message(
                content=hand_text(party, chosen), view=HandView(party, player, chosen)
            )
            return
        party.play(player, chosen)
        await interaction.response.edit_message(
            content=f"You played: {fill(party.black, chosen)}", view=None
        )
        await party.refresh()


class JudgeView(discord.ui.View):
    """One button per answer, for the judge."""

    def __init__(self, party: Party):
        super().__init__(timeout=None)
        self.party = party
        self.round = party.round
        for number, player_id in enumerate(party.order, 1):
            button = discord.ui.Button(label=str(number), style=discord.ButtonStyle.primary)
            button.callback = self._chooser(player_id)
            self.add_item(button)

    def _chooser(self, player_id: int):
        async def choose(interaction: discord.Interaction) -> None:
            party = self.party
            if interaction.user.id != party.judge.id:
                await whisper(interaction, f"Only the judge, {party.judge.name}, can pick.")
            elif party.phase != "judge" or party.round != self.round or party.choice is not None:
                await whisper(interaction, "Too late for this round.")
            else:
                party.pick(player_id)
                await interaction.response.defer()

        return choose


class LobbyView(discord.ui.View):
    def __init__(self, party: Party):
        super().__init__(timeout=LOBBY_SECONDS)
        self.party = party

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.party.closed or self.party.started:
            await whisper(interaction, "This lobby is closed.")
            return False
        return True

    async def _host_only(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.party.host_id:
            return True
        await whisper(interaction, "Only the person who started the game can do that.")
        return False

    async def _update(self, interaction: discord.Interaction) -> None:
        await interaction.response.edit_message(content=self.party.lobby_text())

    @discord.ui.button(label="Join", style=discord.ButtonStyle.success)
    async def join(self, interaction: discord.Interaction, _) -> None:
        if self.party.find(interaction.user.id):
            await whisper(interaction, "You're already in.")
        elif len(self.party.players) >= MAX_PLAYERS:
            await whisper(interaction, "The game is full.")
        else:
            self.party.join(new_player(interaction.user))
            await self._update(interaction)

    @discord.ui.button(label="Leave", style=discord.ButtonStyle.secondary)
    async def leave(self, interaction: discord.Interaction, _) -> None:
        player = self.party.find(interaction.user.id)
        if player is None:
            await whisper(interaction, "You're not in this game.")
        elif player.id == self.party.host_id:
            await whisper(interaction, "You started it. Use **Cancel** instead.")
        else:
            self.party.players.remove(player)
            await self._update(interaction)

    @discord.ui.button(label="Redwood in/out", style=discord.ButtonStyle.secondary, emoji="🌲")
    async def toggle_redwood(self, interaction: discord.Interaction, _) -> None:
        if not await self._host_only(interaction):
            return
        players, redwood = self.party.players, self.party.redwood
        if redwood in players:
            players.remove(redwood)
        elif len(players) >= MAX_PLAYERS:
            await whisper(interaction, "The game is full.")
            return
        else:
            players.append(redwood)
        await self._update(interaction)

    @discord.ui.button(label="Start", style=discord.ButtonStyle.primary)
    async def start(self, interaction: discord.Interaction, _) -> None:
        if not await self._host_only(interaction):
            return
        if len(self.party.people) < 2:
            await whisper(interaction, "You need at least one other person.")
            return
        self.stop()
        self.party.begin()
        await interaction.response.defer()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.danger)
    async def cancel(self, interaction: discord.Interaction, _) -> None:
        if await self._host_only(interaction):
            self.stop()
            self.party.close()
            await interaction.response.edit_message(content="🃏 Game canceled.", view=None)

    async def on_timeout(self) -> None:
        if not self.party.started and not self.party.closed:
            self.party.close()
            try:
                await self.party._edit("🃏 Nobody started this game, so I ate the cards.")
            except discord.HTTPException:
                pass
