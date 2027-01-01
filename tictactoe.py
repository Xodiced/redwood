# SPDX-License-Identifier: BSD-2-Clause
"""Tic-tac-toe for ?tictactoe. The turns, timeouts and buttons' rules come
from connect4.Match; this file adds the 3x3 board, which is made of buttons.
"""

import functools
import random

import discord

import connect4

MISTAKES = 0.25  # how often Redwood moves without thinking; at 0 he never loses

MARKS = ["❌", "⭕"]
LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),  # rows
    (0, 3, 6), (1, 4, 7), (2, 5, 8),  # columns
    (0, 4, 8), (2, 4, 6),  # diagonals
]


class Board:
    """The rules. Squares are 0 to 8 and players are 0 and 1."""

    def __init__(self):
        self.squares: list[int | None] = [None] * 9

    def copy(self) -> "Board":
        board = Board()
        board.squares = list(self.squares)
        return board

    def open_moves(self) -> list[int]:
        return [i for i, mark in enumerate(self.squares) if mark is None]

    def drop(self, square: int, player: int) -> None:
        if self.squares[square] is not None:
            raise ValueError("that square is taken")
        self.squares[square] = player

    def winning_line(self, player: int) -> tuple[int, ...] | None:
        for line in LINES:
            if all(self.squares[i] == player for i in line):
                return line
        return None

    def wins_at(self, square: int, player: int) -> bool:
        return self.winning_line(player) is not None

    def best_move(self, player: int) -> int:
        """Choose a square for Redwood."""
        moves = self.open_moves()
        if random.random() < MISTAKES:
            return random.choice(moves)
        scores = {}
        for move in moves:
            after = self.copy()
            after.drop(move, player)
            scores[move] = -outlook(tuple(after.squares), 1 - player)
        best = max(scores.values())
        return random.choice([move for move in moves if scores[move] == best])


@functools.cache
def outlook(squares: tuple[int | None, ...], player: int) -> int:
    """Score a position for `player`, who moves next, with perfect play: above
    zero wins, below zero loses. There are few enough positions to remember
    them all."""
    if any(all(squares[i] == 1 - player for i in line) for line in LINES):
        return -1 - squares.count(None)  # losing sooner is worse
    moves = [i for i, mark in enumerate(squares) if mark is None]
    if not moves:
        return 0
    return max(
        -outlook(squares[:i] + (player,) + squares[i + 1:], 1 - player) for i in moves
    )


class Match(connect4.Match):
    COMMAND = "tictactoe"
    NAME = "tic-tac-toe"
    BOARD = Board
    BOT_WINS = [
        "Beaten at tic-tac-toe. By a tree. 🌲",
        "They teach this one to toddlers, you know.",
        "Three in a row. Would you like a sticker for trying?",
    ]
    BOT_LOSES = [
        "I blinked. Trees blink very slowly.",
        "Enjoy it. That was a gift. 😤",
        "Tic-tac-toe is a stupid game anyway.",
    ]
    TAKEN = "That square is taken."

    def text(self) -> str:
        one, two = self.players
        lines = [f"{MARKS[0]} **{one.name}** vs {MARKS[1]} **{two.name}**"]
        if self.result:
            lines.append(self.result)
        elif self.current.is_bot:
            lines.append(f"{MARKS[self.turn]} Redwood is thinking… 🌲")
        else:
            lines.append(f"{MARKS[self.turn]} <@{self.current.id}>, pick a square.")
        return "\n".join(lines)

    def _view(self) -> discord.ui.View:
        return GridView(self)  # kept after the game, since the buttons are the board


class GridView(discord.ui.View):
    """The board: one button per square."""

    def __init__(self, match: Match):
        super().__init__(timeout=None)
        board = match.board
        line = board.winning_line(0) or board.winning_line(1) or ()
        for square, player in enumerate(board.squares):
            button = discord.ui.Button(
                style=(
                    discord.ButtonStyle.success if square in line
                    else discord.ButtonStyle.secondary
                ),
                # Discord needs a label or an emoji, so empty squares get an
                # invisible character.
                label="\u200b" if player is None else None,
                emoji=None if player is None else MARKS[player],
                disabled=match.closed or player is not None,
                row=square // 3,
            )
            button.callback = self._presser(match, square)
            self.add_item(button)

    @staticmethod
    def _presser(match: Match, square: int):
        async def press(interaction: discord.Interaction) -> None:
            await match.pressed(interaction, square)

        return press
