# SPDX-License-Identifier: BSD-2-Clause
"""Who the limits apply to: everyone except the manager.

The manager is MANAGER_ID in redwood.env. They skip every cooldown and daily
limit, except the wait to earn XP, which is the same for everyone. What they
use isn't taken from everyone else's daily share. It still costs money, so it
still counts in ?costs.
"""

from contextvars import ContextVar

from discord.ext import commands

manager_id = 0  # bot.py sets this. 0: nobody

# Who Redwood is answering right now. bot.py sets this for each message and
# command, for code that isn't told who asked.
asker: ContextVar[int] = ContextVar("asker", default=0)


def is_manager(user_id: int) -> bool:
    return bool(manager_id) and user_id == manager_id


def lifted() -> bool:
    """Whether whoever Redwood is answering right now has no limits."""
    return is_manager(asker.get())


class Cooldowns(commands.CooldownMapping):
    """Like discord.py's own, but the manager's never runs out."""

    def get_bucket(self, message, current=None):
        if is_manager(message.author.id):
            return self.create_bucket(message)  # a new one every time, so always full
        return super().get_bucket(message, current)
