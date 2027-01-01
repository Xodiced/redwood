# SPDX-License-Identifier: BSD-2-Clause
"""?showavatar: someone's profile picture, as large as Discord has it.

Discord loads the picture itself, so nothing is downloaded here.
"""

import discord

SIZE = 4096  # the largest Discord offers. Smaller pictures come at their own size


def link(person) -> str:
    """The address of the picture people see in this server. Animated ones stay animated."""
    return person.display_avatar.replace(size=SIZE, static_format="png").url


def card(person, color: discord.Color) -> discord.Embed:
    url = link(person)
    name = discord.utils.escape_markdown(person.display_name)
    embed = discord.Embed(description=f"🖼️ **{name}** ([full size]({url}))", color=color)
    return embed.set_image(url=url)
