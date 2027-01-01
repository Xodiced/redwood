# SPDX-License-Identifier: BSD-2-Clause
"""Moderation: ?mute, ?kick, ?ban, warnings, slow mode and locking channels.

Each command needs the Discord permission for doing the same thing by hand, and
so does Redwood. Nobody can act on someone whose highest role is level with or
above their own, on the server's owner, on themselves or on Redwood. Being
MANAGER_ID doesn't get anyone past that.
"""

import json
import logging
import re
from datetime import timedelta
from pathlib import Path

import aiohttp
import discord

import context

log = logging.getLogger("redwood.moderation")

# command -> (the permission it needs, whether Redwood needs it too)
COMMANDS = {
    "mute": ("moderate_members", True),
    "unmute": ("moderate_members", True),
    "kick": ("kick_members", True),
    "ban": ("ban_members", True),
    "unban": ("ban_members", True),
    "warn": ("moderate_members", False),
    "warnings": ("moderate_members", False),  # only to see someone else's
    "unwarn": ("moderate_members", False),
    "slowmode": ("manage_channels", True),
    "lock": ("manage_roles", True),
    "unlock": ("manage_roles", True),
}
# What Discord calls them in its settings
NAMES = {
    "moderate_members": "Timeout Members",
    "kick_members": "Kick Members",
    "ban_members": "Ban Members",
    "manage_channels": "Manage Channels",
    "manage_roles": "Manage Roles",
    "manage_threads": "Manage Threads",
}
USAGE = {
    "mute": "Mute who? `?mute @someone 10m spamming`",
    "unmute": "Unmute who? `?unmute @someone`",
    "kick": "Kick who? `?kick @someone spamming`",
    "ban": "Ban who? `?ban @someone spamming`. A user ID works too, even if they've left.",
    "unban": "Unban who? `?unban username`, or their user ID.",
    "warn": "Warn who? `?warn @someone spamming`",
    "unwarn": "Whose warning? `?unwarn @someone 2`, or `?unwarn @someone everything`",
    "warnings": "Try `?warnings` or `?warnings @someone`.",
}

UNITS = {
    "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1,
    "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
    "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600,
    "d": 86400, "day": 86400, "days": 86400,
    "w": 604800, "week": 604800, "weeks": 604800,
    "mo": 2592000, "month": 2592000, "months": 2592000,
    "y": 31536000, "year": 31536000, "years": 31536000,
}
LENGTH = re.compile(rf"([0-9]{{1,9}})\s*({'|'.join(sorted(UNITS, key=len, reverse=True))})(?![a-z])\s*", re.I)
USUAL_MUTE = 3600
LONGEST_MUTE = 28 * 86400  # Discord's limits
LONGEST_SLOWMODE = 6 * 3600
MAX_REASON = 300

# What ?lock takes away from @everyone
TALKING = (
    "send_messages", "send_messages_in_threads", "create_public_threads", "create_private_threads",
)


class Refused(Exception):
    """Something can't be done. The message says why."""


class Moderation:
    def __init__(self, bot, folder: Path):
        self.bot = bot
        self.warnings_file = folder / "warnings.json"
        self.locks_file = folder / "locks.json"
        # user ID -> [{"reason", "by", "when"}], oldest first
        self.warned: dict[str, list[dict]] = load(self.warnings_file)
        # channel ID -> what its permissions were before ?lock
        self.locks: dict[str, dict] = load(self.locks_file)
        self.busy: set[int] = set()  # channels being locked or unlocked

    async def command(self, message, action: str, rest: str, slash: bool) -> tuple[str, object]:
        """Run a command. Returns what to say, and whoever should be pinged."""
        rest = " ".join(rest.split())
        try:
            if action == "warnings":
                return await self.show_warnings(message, rest), None
            check_permission(action, message)
            if action == "slowmode":
                return await self.slowmode(message, rest), None
            if action in ("lock", "unlock"):
                return await self.lock_or_unlock(message, action), None
            if action == "unban":
                return await self.unban(message, rest), None
            return await self.act(message, action, rest, slash)
        except Refused as problem:
            return str(problem), None
        except discord.Forbidden as error:
            log.warning("?%s was refused: %s", action, error)
            return "Discord won't let me do that. Check my role's permissions and how high it is.", None
        except (discord.DiscordException, aiohttp.ClientError, TimeoutError) as error:
            log.warning("?%s failed: %s: %s", action, type(error).__name__, error)
            return "Discord isn't cooperating, so that may not have worked. Check, then try again.", None

    # People

    async def act(self, message, action: str, rest: str, slash: bool) -> tuple[str, object]:
        """Handle the commands that are done to one person."""
        guild, author = message.guild, message.author
        user_id, rest = await pick(message, rest)
        if user_id is None:
            raise Refused(USAGE[action])
        if not slash and re.match(r"<@!?\d+>", rest):
            raise Refused("One person at a time, please.")
        person, here = await find_person(self.bot, guild, user_id)
        check_rank(guild, author, person, here, needs_me=COMMANDS[action][1])
        if not here and action not in ("ban", "unwarn"):
            raise Refused(f"{bold(person)} isn't in this server.")

        if action == "unwarn":
            return self.unwarn(person, rest, author), None
        if action == "unmute":
            if not person.is_timed_out():
                raise Refused(f"{bold(person)} isn't muted.")
            await person.timeout(None, reason=audit(author, ""))
            return self.done(author, action, person, f"🔊 Unmuted {bold(person)}."), None

        if action == "mute":
            seconds, rest = read_length(rest)
            rest = rest.lstrip(" ,:-")
            seconds = USUAL_MUTE if seconds is None else seconds
            if not 1 <= seconds <= LONGEST_MUTE:
                raise Refused("A mute can last from 1 second to 28 days.")
            if person.guild_permissions.administrator:
                raise Refused("Discord doesn't let anyone mute an administrator.")
        reason = context.shorten(rest, MAX_REASON)
        because = f"\nReason: {reason}" if reason else ""

        if action == "mute":
            # Just under the limit, in case the clocks here and at Discord differ
            length = timedelta(seconds=min(seconds, LONGEST_MUTE - 60))
            await person.timeout(length, reason=audit(author, reason))
            text = f"🔇 Muted {bold(person)} for {in_words(seconds)}.{because}"
        elif action == "kick":
            await guild.kick(person, reason=audit(author, reason))
            text = f"👢 Kicked {bold(person)}. They can come back with an invite.{because}"
        elif action == "ban":
            if not here and await is_banned(guild, person):
                raise Refused(f"{bold(person)} is already banned.")
            # discord.py deletes a day of their messages unless told not to
            await guild.ban(person, reason=audit(author, reason), delete_message_seconds=0)
            text = f"🔨 Banned {bold(person)}. To undo it: `?unban {person.id}`{because}"
        else:
            if person.bot:
                raise Refused("Bots don't listen to warnings.")
            total = self.warn(person, reason, author)
            text = f"⚠️ {person.mention}, this is a warning. You have {count(total)}.{because}"
            return self.done(author, action, person, text), person
        return self.done(author, action, person, text), None

    def done(self, author, action: str, person, text: str) -> str:
        log.info("%s (%s) used ?%s on %s (%s)", author, author.id, action, person, person.id)
        return text

    async def unban(self, message, rest: str) -> str:
        """Handle "?unban username" and "?unban 123456789012345678"."""
        guild = message.guild
        if not rest:
            raise Refused(USAGE["unban"])
        if found := re.fullmatch(r"<@!?([0-9]{15,20})>|([0-9]{15,20})", rest):
            user = discord.Object(int(found[1] or found[2]))
            try:
                user = (await guild.fetch_ban(user)).user
            except discord.NotFound:
                raise Refused("That person isn't banned.") from None
        else:
            wanted = rest.lstrip("@").lower()
            matches, by_name = [], []
            async for entry in guild.bans(limit=None):
                # Usernames are unique, but anyone can copy a display name.
                if wanted in (entry.user.name.lower(), str(entry.user).lower()):
                    matches.append(entry.user)
                elif wanted == (entry.user.global_name or "").lower():
                    by_name.append(entry.user)
            matches = matches or by_name
            if not matches:
                raise Refused("I can't find anyone banned by that name. Try their user ID.")
            if len(matches) > 1:
                some = ", ".join(f"`{user.id}` ({user.name})" for user in matches[:10])
                raise Refused(f"More than one banned person goes by that. Use an ID: {some}")
            user = matches[0]
        await guild.unban(user, reason=audit(message.author, ""))
        return self.done(
            message.author, "unban", user,
            f"🕊️ Unbanned {bold(user)}. They'll need a new invite to come back.",
        )

    # Warnings

    def warn(self, person, reason: str, author) -> int:
        """Write down a warning, and return how many they have now."""
        before = self.warned.get(str(person.id), [])
        entry = {
            "reason": reason, "by": author.id,
            "when": int(discord.utils.utcnow().timestamp()),
        }
        self._set_warnings(person, [*before, entry])
        return len(before) + 1

    def unwarn(self, person, rest: str, author) -> str:
        """Handle "?unwarn @someone 2" and "?unwarn @someone everything"."""
        before = self.warned.get(str(person.id), [])
        if not before:
            raise Refused(f"{bold(person)} has no warnings.")
        if rest.lower() in ("everything", "all"):
            self._set_warnings(person, [])
            text = f"Took back every warning {bold(person)} had."
        elif re.fullmatch(r"[0-9]{1,6}", rest):
            number = int(rest)
            if not 1 <= number <= len(before):
                raise Refused(f"There's no warning {number}. {bold(person)} has {count(len(before))}.")
            after = before[:number - 1] + before[number:]
            self._set_warnings(person, after)
            text = f"Took back warning {number}. {bold(person)} now has {count(len(after))}."
        else:
            raise Refused(USAGE["unwarn"])
        return self.done(author, "unwarn", person, text)

    def _set_warnings(self, person, entries: list[dict]) -> None:
        changed = {**self.warned, str(person.id): entries}
        if not entries:
            del changed[str(person.id)]
        if not save(self.warnings_file, changed):
            raise Refused("I couldn't save that, so nothing changed. My log says why.")
        self.warned = changed

    async def show_warnings(self, message, rest: str) -> str:
        """Handle "?warnings" and "?warnings @someone"."""
        user_id, extra = await pick(message, rest)
        if extra:
            raise Refused(USAGE["warnings"])
        if user_id in (None, message.author.id):
            person = message.author
        else:
            # Ask before looking them up, so it gives nothing away.
            check_permission("warnings", message)
            person, _ = await find_person(self.bot, message.guild, user_id)
        entries = self.warned.get(str(person.id), [])
        if not entries:
            return f"{bold(person)} has no warnings."
        title = f"⚠️ {bold(person)} has {count(len(entries))}."
        lines, room = [], 1700
        for number, entry in reversed(list(enumerate(entries, 1))):  # newest first
            reason = context.shorten(entry["reason"], 150) or "No reason given"
            line = f"**{number}.** {reason} (<@{entry['by']}>, <t:{entry['when']}:d>)"
            room -= len(line) + 1
            if room < 0:
                lines.append(f"…and {number} older")
                break
            lines.append(line)
        return "\n".join([title, *lines])

    # Channels

    async def slowmode(self, message, rest: str) -> str:
        """Handle "?slowmode", "?slowmode 30s" and "?slowmode off"."""
        channel = message.channel
        if not hasattr(channel, "slowmode_delay"):
            raise Refused("This channel doesn't have a slow mode.")
        if not rest:
            now = channel.slowmode_delay
            state = f"People can post every {in_words(now)}." if now else "Slow mode is off."
            return f"{state} Change it with `?slowmode 30s` or `?slowmode off`."
        if rest.lower() in ("off", "stop", "none"):
            seconds = 0
        elif re.fullmatch(r"[0-9]{1,9}", rest):
            seconds = int(rest)
        else:
            seconds, extra = read_length(rest)
            if seconds is None or extra:
                raise Refused("How long? Try `?slowmode 30s`, `?slowmode 5m` or `?slowmode off`.")
        if seconds > LONGEST_SLOWMODE:
            raise Refused("Slow mode can be 6 hours at most.")
        await channel.edit(slowmode_delay=seconds, reason=audit(message.author, ""))
        log.info("%s (%s) set slow mode in #%s to %ds", message.author, message.author.id, channel, seconds)
        if not seconds:
            return "🐇 Slow mode is off."
        return f"🐌 Slow mode is on. Everyone can post once every {in_words(seconds)}."

    async def lock_or_unlock(self, message, action: str) -> str:
        channel = message.channel
        if isinstance(channel, discord.Thread):
            raise Refused(f"That's for whole channels, not threads. Use `?{action}` in the channel itself.")
        if channel.id in self.busy:
            raise Refused("I'm already working on this channel. Give me a moment.")
        self.busy.add(channel.id)
        try:
            return await (self.lock if action == "lock" else self.unlock)(message)
        finally:
            self.busy.discard(channel.id)

    async def lock(self, message) -> str:
        """Stop @everyone from posting here, and note how it was before."""
        channel, guild = await self.bot.fetch_channel(message.channel.id), message.guild
        everyone = channel.overwrites_for(guild.default_role)
        if everyone.send_messages is False:
            raise Refused("This channel is already locked.")
        # Redwood can only change permissions that he has himself.
        mine, here = guild.me.guild_permissions, channel.permissions_for(guild.me)
        names = [name for name in TALKING if getattr(mine, name) and getattr(here, name)]
        if "send_messages" not in names:
            raise Refused("My role needs the **Send Messages** permission for that.")
        own = channel.overwrites_for(guild.me)
        speak = not mine.administrator and own.send_messages is not True
        record = {
            "everyone": {name: getattr(everyone, name) for name in names},
            "me": {"send_messages": own.send_messages} if speak else {},
        }
        # After a lock that stopped partway, or was undone by hand, some of this
        # may still be Redwood's doing. Keep what was noted the first time.
        if old := self.locks.get(str(channel.id)):
            for name, value in record["everyone"].items():
                if value is False:
                    record["everyone"][name] = old["everyone"].get(name, value)
            record["me"] = old["me"] or record["me"]
        # Write it down first, since ?unlock needs it even after a restart.
        if not self._set_lock(channel, record):
            raise Refused("I couldn't save how this channel was set up, so I left it alone. My log says why.")
        reason = audit(message.author, "", "lock")
        # If this stops partway, the record stays, so ?unlock can tidy up.
        if speak:  # or Redwood would lock himself out too
            own.update(send_messages=True)
            await channel.set_permissions(guild.me, overwrite=own, reason=reason)
        everyone.update(**dict.fromkeys(names, False))
        await channel.set_permissions(guild.default_role, overwrite=everyone, reason=reason)
        log.info("%s (%s) locked #%s", message.author, message.author.id, channel)
        text = "🔒 Channel locked. `?unlock` opens it again, and `/unlock` works even if you can't type here."
        talkers = [
            role.name for role, overwrite in channel.overwrites.items()
            if isinstance(role, discord.Role) and not role.is_default()
            and not role.is_bot_managed() and overwrite.send_messages
        ]
        if talkers:
            shown = ", ".join(f"**{discord.utils.escape_markdown(name)}**" for name in talkers[:10])
            text += f"\nThis channel lets these roles post anyway: {shown}"
        return text

    async def unlock(self, message) -> str:
        """Put the channel back how it was before ?lock."""
        channel, guild = await self.bot.fetch_channel(message.channel.id), message.guild
        record = self.locks.get(str(channel.id))
        if record is None:
            raise Refused("I haven't locked this channel, so I don't know how it should be.")
        reason = audit(message.author, "", "unlock")
        # Only undo what's still how ?lock left it, in case somebody changed
        # the permissions by hand since.
        for target, before, locked in (
            (guild.default_role, record["everyone"], False), (guild.me, record["me"], True),
        ):
            overwrite = channel.overwrites_for(target)
            changes = {
                name: value for name, value in before.items()
                if getattr(overwrite, name) is locked and value is not locked
            }
            if changes:
                overwrite.update(**changes)
                await channel.set_permissions(
                    target, overwrite=None if overwrite.is_empty() else overwrite, reason=reason
                )
        self._set_lock(channel, None)
        log.info("%s (%s) unlocked #%s", message.author, message.author.id, channel)
        return "🔓 Channel unlocked."

    def _set_lock(self, channel, record: dict | None) -> bool:
        changed = {key: value for key, value in self.locks.items() if key != str(channel.id)}
        if record is not None:
            changed[str(channel.id)] = record
        if not save(self.locks_file, changed):
            return False
        self.locks = changed
        return True


# Who can do what

def allowed(action: str, channel, person) -> bool:
    """Whether someone has the permission that a command needs."""
    if not isinstance(person, discord.Member):
        return False  # a webhook, or somebody who just left
    name = needed(action, channel)
    # A channel can have its own rules, but not for things done to the whole
    # server, or anyone who can edit a channel could give themselves ?ban.
    if name in ("moderate_members", "kick_members", "ban_members"):
        return getattr(person.guild_permissions, name)
    return getattr(channel.permissions_for(person), name)


def needed(action: str, channel) -> str:
    if action == "slowmode" and isinstance(channel, discord.Thread):
        return "manage_threads"
    return COMMANDS[action][0]


def check_permission(action: str, message) -> None:
    name = NAMES[needed(action, message.channel)]
    if not allowed(action, message.channel, message.author):
        raise Refused(f"Only people with the **{name}** permission can do that.")
    if COMMANDS[action][1] and not allowed(action, message.channel, message.guild.me):
        raise Refused(f"I need the **{name}** permission for that.")


def check_rank(guild, author, person, here: bool, needs_me: bool) -> None:
    """Refuse unless `author` outranks `person`, and Redwood does if he has to."""
    if person.id == guild.me.id:
        raise Refused("Nice try. I'm not doing that to myself.")
    if person.id == author.id:
        raise Refused("You can't do that to yourself.")
    if person.id == guild.owner_id:
        raise Refused("That's the server's owner. Nobody can do that to them.")
    if not here:
        return  # they have no roles
    if author.id != guild.owner_id and person.top_role >= author.top_role:
        raise Refused(f"{bold(person)}'s highest role isn't below yours, so you can't do that to them.")
    if needs_me and person.top_role >= guild.me.top_role:
        raise Refused(
            f"{bold(person)}'s highest role isn't below mine, so Discord won't let me. "
            "Drag my role above theirs in Server Settings > Roles."
        )


async def pick(message, rest: str) -> tuple[int | None, str]:
    """Work out who a command is about. Returns their ID and the other words.

    It's whoever is named first thing, or else whoever wrote the message being
    replied to. Anyone mentioned later on is only part of the reason.
    """
    if found := re.match(r"(?:<@!?([0-9]{15,20})>|([0-9]{15,20})(?!\S))\s*", rest):
        return int(found[1] or found[2]), rest[found.end():]
    if message.reference is None:
        if rest and re.search(r"<@!?[0-9]+>", rest):
            raise Refused("Put the person first, right after the command.")
        return None, rest
    original = await context.fetch(message)
    if getattr(original, "author", None) is None:
        raise Refused("I can't find the message you replied to. Mention the person instead.")
    if original.webhook_id and original.interaction_metadata is None:
        raise Refused("That message wasn't posted by a person.")
    return original.author.id, rest


async def find_person(bot, guild, user_id: int) -> tuple[object, bool]:
    """Look someone up, and say whether they're in the server. Always asks
    Discord, so their roles are up to date."""
    try:
        return await guild.fetch_member(user_id), True
    except discord.NotFound:
        pass
    try:
        return await bot.fetch_user(user_id), False
    except discord.NotFound:
        raise Refused("I can't find anyone with that ID.") from None


async def is_banned(guild, person) -> bool:
    try:
        await guild.fetch_ban(person)
    except discord.NotFound:
        return False
    return True


# Words

def read_length(text: str) -> tuple[int | None, str]:
    """Read a length of time like "1h 30m" from the start of `text`. Returns it
    in seconds, or None if there isn't one, and the words after it."""
    seconds, rest = None, text
    while found := LENGTH.match(rest):
        seconds = (seconds or 0) + int(found[1]) * UNITS[found[2].lower()]
        rest = rest[found.end():]
    if seconds is None and (found := re.match(r"[0-9]+(?!\S)", rest)):
        number = found[0][:9]
        raise Refused(f"{number} what? Say `{number}m` for minutes, `{number}h` for hours or `{number}d` for days.")
    return seconds, rest


def in_words(seconds: int) -> str:
    """90 -> "1 minute and 30 seconds"."""
    parts = []
    for name, size in (("day", 86400), ("hour", 3600), ("minute", 60), ("second", 1)):
        number, seconds = divmod(seconds, size)
        if number:
            parts.append(f"{number} {name}{'' if number == 1 else 's'}")
    return " and ".join(filter(None, [", ".join(parts[:-1]), parts[-1]])) if parts else "0 seconds"


def count(number: int) -> str:
    return f"{number or 'no'} warning{'' if number == 1 else 's'}"


def bold(person) -> str:
    return f"**{discord.utils.escape_markdown(person.display_name)}**"


def audit(author, reason: str, action: str = "") -> str:
    """The reason for Discord's audit log, which names Redwood for everything."""
    start = f"?{action} by" if action else "By"
    return f"{start} {author} ({author.id}){f': {reason}' if reason else ''}"[:512]


# Files

def load(file: Path) -> dict:
    try:
        saved = json.loads(file.read_text())
        if isinstance(saved, dict):
            return saved
        raise ValueError("not a list of names")
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        log.error("Could not read %s: %s", file, error)
        # Keep it, rather than writing over it the next time something is saved.
        try:
            file.replace(file.with_suffix(".broken"))
        except OSError:
            pass
        return {}


def save(file: Path, data: dict) -> bool:
    # Write a new file and swap it in, so a crash can't leave half of one.
    temporary = file.with_suffix(".tmp")
    try:
        temporary.write_text(json.dumps(data, indent=1))
        temporary.replace(file)
    except OSError as error:
        log.error("Could not save %s: %s", file, error)
        return False
    return True
