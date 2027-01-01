# SPDX-License-Identifier: BSD-2-Clause
"""The ?help menu: an overview, with a button for each category.

Every entry in bot.COMMANDS ends with one of the categories below, so a new
command always has a place in here.
"""

import re

import discord

# name -> (emoji, title, what it's about, other words people might type)
CATEGORIES = {
    "games": ("🎮", "Games", "Play together, or against me", ["game", "play"]),
    "people": ("🎭", "People", "Things to do to your friends", ["fun", "friends", "social", "person"]),
    "levels": ("📈", "Levels", "Earn XP by chatting", ["xp", "leveling", "rank", "ranks"]),
    "tools": ("🧰", "Utilities", "Look things up and make things", ["utilities", "utility", "utils", "tool"]),
    "moderation": ("🛡️", "Moderation", "Keep the server tidy", ["mod", "mods", "moderator", "moderators", "admin"]),
    "settings": ("⚙️", "Settings", "Help, and checking up on me", ["setting", "options", "config"]),
}
COLOR = discord.Color.dark_green()
NOTE = "-# [Brackets] mean optional. To pick someone, you can also reply to their message with the ping on."


class Menu:
    def __init__(self, bot, commands: dict[str, tuple]):
        self.bot = bot
        self.commands = commands
        for name, entry in commands.items():
            if entry[3] not in CATEGORIES:
                raise ValueError(f"{name} has an unknown category: {entry[3]}")

    def available(self, category: str | None = None) -> list[str]:
        """The commands that are switched on, in one category or all of them."""
        off = {name for name, tool in self._limited().items() if tool is None}
        return [
            name for name, entry in self.commands.items()
            if name not in off and category in (None, entry[3])
        ]

    def _limited(self) -> dict[str, object]:
        """Commands with a daily limit, which need a key to be switched on."""
        return {
            "draw": self.bot.artist, "videogen": self.bot.filmer,
            "imagesearch": self.bot.images, "news": self.bot.news,
        }

    def line(self, name: str) -> str:
        """One command, and what it does."""
        usage, does, *_ = self.commands[name]
        if tool := self._limited().get(name):
            does += f" ({tool.person_limit} a day each)"
        return f"`{usage}`: {does}"

    def extras(self) -> list[str]:
        """Slash commands that don't have a "?" version."""
        return [
            f"`/{command.name}`: {command.description}"
            for command in sorted(
                self.bot.tree.get_commands(type=discord.AppCommandType.chat_input),
                key=lambda c: c.name,
            )
            if command.name not in self.commands
        ]

    # What people see

    def overview(self) -> str:
        lines = ["🌲 **Codename Redwood**", "Press a button for the details. Only you will see them.", ""]
        for name, (emoji, title, about, _) in CATEGORIES.items():
            commands = " ".join(f"`{command}`" for command in self.available(name))
            lines += [f"{emoji} **{title}**: {about}", commands, ""]
        lines.append("Type `?` or `/` before any of them. For more on one, try `?help pvp`.")
        lines.append("You can also just mention me or reply to me, and I'll answer back.")
        return "\n".join(lines)

    def page(self, category: str) -> str:
        emoji, title, about, _ = CATEGORIES[category]
        lines = [f"{emoji} **{title}**", about, ""]
        lines += [self.line(name) for name in self.available(category)]
        if category == "settings":
            lines += self.extras()
        return "\n".join([*lines, "", NOTE])

    def details(self, name: str) -> str:
        emoji, title, *_ = CATEGORIES[self.commands[name][3]]
        return f"{self.line(name)}\n\nAlso works as `/{name}`. {emoji} {title}\n{NOTE}"

    def find(self, topic: str) -> tuple[str, str | None]:
        """Work out what to show for "?help topic", as text and a category.
        The text is empty if there's no such topic."""
        wanted = re.sub(r"[^a-z0-9]", "", topic.lower())
        for name, (_, title, _, others) in CATEGORIES.items():
            if wanted in (name, title.lower(), *others):
                return self.page(name), name
        if wanted in self.available():
            return self.details(wanted), self.commands[wanted][3]
        return "", None

    def everything(self) -> str:
        """Every command in one list, which Claude uses to answer questions."""
        lines = [self.line(name) for name in self.available()] + self.extras()
        lines += ["Every ? command also works with a slash, like /kill.",
                  "Mentioning or replying to the bot gets an answer."]
        return "\n".join(lines)


class Buttons(discord.ui.View):
    """One button per category. The names in custom_id let these keep working
    on old messages after the bot restarts."""

    def __init__(self, current: str | None = None):
        super().__init__(timeout=None)
        for name, (emoji, title, *_) in CATEGORIES.items():
            button = discord.ui.Button(
                label=title, emoji=emoji, custom_id=f"redwood:help:{name}",
                disabled=name == current,
                style=discord.ButtonStyle.primary if name == current else discord.ButtonStyle.secondary,
            )
            button.callback = self._opener(name)
            self.add_item(button)

    def _opener(self, name: str):
        async def show(interaction: discord.Interaction) -> None:
            embed = discord.Embed(description=interaction.client.menu.page(name), color=COLOR)
            view = Buttons(name)
            if interaction.message.flags.ephemeral:
                # Already looking at a private page, so turn it over.
                await interaction.response.edit_message(embed=embed, view=view)
            else:
                await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        return show
