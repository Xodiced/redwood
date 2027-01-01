# Codename Redwood

**This is a private Discord bot for a private server.** It is built for one
group of friends and runs only in their server. It isn't offered for public
use: there is no invite link and no support for running it elsewhere.

Redwood is written in Python with discord.py. It runs on FreeBSD as the
`redwood` service. Every command works as `?command` and `/command`, and
`?help` lists them all by category: games, people, levels, utilities,
moderation and settings.

## Install or update on FreeBSD

Run these as root from a copy of this repository. They assume the `redwood`
user and the Python environment in `/usr/local/redwood/venv` already exist.

```sh
install -m 644 *.py requirements.txt /usr/local/redwood/
install -m 555 redwood.rc /usr/local/etc/rc.d/redwood
/usr/local/redwood/venv/bin/pip install -r /usr/local/redwood/requirements.txt
service redwood restart
```

This replaces the installed files, so save any edits made on the server first.

For a first install, also run these before starting it, and fill in the keys:

```sh
install -m 600 redwood.env.example /usr/local/etc/redwood.env
sysrc redwood_enable=YES
```

## Settings

Keys and settings live in `/usr/local/etc/redwood.env`. See
`redwood.env.example` for the list. **Never commit the real file.**
`DISCORD_TOKEN` and `DISCORD_GUILD_ID` are required. Features without their
key are switched off.

The Claude model behind each feature is set in `models.py`, not in the
environment file.

The log is `/var/log/redwood.log`, and saved data is in `/var/db/redwood`.

## Adding a command

Give it its own file where practical, then add it to `COMMANDS` in `bot.py`
with its usage and category. That entry also creates the slash command and
puts it in `?help`.

## License

Redwood's code is under the [BSD 2-Clause License](LICENSE). Start each new
file with `# SPDX-License-Identifier: BSD-2-Clause`.

The license doesn't cover what Redwood fetches while running, which keeps its
own terms and credits: quiz questions from Open Trivia DB (CC BY-SA 4.0), maps
from OpenStreetMap, photos from Wikimedia Commons and weather from Open-Meteo.
The outlines on the `?risk` map come from Natural Earth, which is public domain.
