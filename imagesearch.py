# SPDX-License-Identifier: BSD-2-Clause
"""Picture search for ?imagesearch, using the Brave Search API.

Google's image search API is closed to new users and ends on 1 January 2027.
Brave gives $5 of free credit a month, which is 1,000 searches. The default
limit of 30 a day stays under that.
"""

import json
import logging
import time
from datetime import date
from pathlib import Path
from urllib.parse import quote_plus

import aiohttp
import discord

import costs
import limits

log = logging.getLogger("redwood.imagesearch")

API_URL = "https://api.search.brave.com/res/v1/images/search"
PICTURES = 4  # Discord shows up to 4 together in a grid
REUSE_SECONDS = 60 * 60  # how long the same search gets the same pictures


class SearchError(Exception):
    """No pictures to show. The text is safe to show in chat."""


class ImageSearch:
    def __init__(self, api_key: str, server_limit: int, person_limit: int, file: Path):
        self.api_key = api_key
        self.server_limit = server_limit
        self.person_limit = person_limit
        self.file = file
        self.session: aiohttp.ClientSession | None = None
        self.recent: dict[str, tuple[float, list[dict]]] = {}  # search -> (time, pictures)
        self.day = ""
        self.used: dict[str, int] = {}  # user ID -> searches today
        self._load()

    async def close(self) -> None:
        if self.session is not None:
            await self.session.close()

    async def find(self, user_id: int, query: str) -> list[discord.Embed]:
        """Return pictures of `query` as embeds, or raise SearchError."""
        query = " ".join(query.split()[:50])[:200]
        key = query.casefold()
        now = time.monotonic()
        self.recent = {k: v for k, v in self.recent.items() if now - v[0] < REUSE_SECONDS}
        if key not in self.recent:
            self._take_slot(user_id)
            self.recent[key] = (now, await self._search(user_id, query))
        pictures = self.recent[key][1]
        if not pictures:
            raise SearchError("I found nothing I can show you for that.")
        return gallery(query, pictures)

    async def _search(self, user_id: int, query: str) -> list[dict]:
        if self.session is None:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15))
        params = {
            "q": query,
            "count": 20,  # some get filtered out; the price is the same
            "country": "ALL",
            "safesearch": "strict",
        }
        headers = {"X-Subscription-Token": self.api_key, "Accept": "application/json"}
        try:
            async with self.session.get(API_URL, params=params, headers=headers) as response:
                if response.status != 200:
                    log.error("Brave returned %s: %s", response.status,
                              (await response.text())[:300])
                    self._return_slot(user_id)
                    if response.status == 429:
                        raise SearchError("Too many searches right now. Try again shortly.")
                    raise SearchError("Image search is broken right now. Try again later.")
                costs.tally.brave()
                data = await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            log.error("Image search failed: %s: %s", type(error).__name__, error)
            raise SearchError("I couldn't reach the image search. Try again later.")
        return choose(data)

    # Daily limits, which reset at midnight on the server's clock

    def _take_slot(self, user_id: int) -> None:
        if limits.is_manager(user_id):
            return
        today = date.today().isoformat()
        if self.day != today:
            self.day, self.used = today, {}
        mine = self.used.get(str(user_id), 0)
        if sum(self.used.values()) >= self.server_limit:
            raise SearchError("That's all the image searches for today. Try tomorrow.")
        if mine >= self.person_limit:
            raise SearchError("You've used up your image searches for today.")
        self.used[str(user_id)] = mine + 1
        self._save()

    def _return_slot(self, user_id: int) -> None:
        if not limits.is_manager(user_id) and self.used.get(str(user_id), 0) > 0:
            self.used[str(user_id)] -= 1
            self._save()

    def _load(self) -> None:
        try:
            data = json.loads(self.file.read_text())
            self.used = {str(k): int(v) for k, v in data["used"].items()}
            self.day = str(data["day"])
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            log.error("Could not read today's image search count: %s", error)

    def _save(self) -> None:
        temporary = self.file.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps({"day": self.day, "used": self.used}))
            temporary.replace(self.file)
        except OSError as error:
            log.error("Could not save the image search count: %s", error)


def choose(data: dict) -> list[dict]:
    """Pick the pictures to show from Brave's answer."""
    if not isinstance(data, dict):
        return []
    if (data.get("extra") or {}).get("might_be_offensive"):
        return []
    chosen, seen = [], set()
    for result in data.get("results") or []:
        # Brave's own small copy loads reliably. Original sites often block it.
        picture = (result.get("thumbnail") or {}).get("src")
        page = result.get("url")
        if not usable(picture) or not usable(page) or picture in seen:
            continue
        if result.get("confidence") == "low":
            continue
        seen.add(picture)
        chosen.append({
            "picture": picture,
            "page": page,
            "title": clean(result.get("title")) or "Untitled",
            "source": clean(result.get("source")),
        })
        if len(chosen) == PICTURES:
            break
    return chosen


def usable(url: object) -> bool:
    return (
        isinstance(url, str) and url.startswith("https://") and len(url) <= 800
        and not any(c in url for c in " <>\n\t")
    )


def clean(value: object) -> str:
    """Make text safe to put inside a Discord link."""
    if not isinstance(value, str):
        return ""
    text = " ".join(value.split()).replace("[", "(").replace("]", ")")
    return discord.utils.escape_markdown(text[:80] + ("…" if len(text) > 80 else ""))


def gallery(query: str, pictures: list[dict]) -> list[discord.Embed]:
    """Build the reply. Discord joins embeds that share a link into one grid."""
    link = f"https://search.brave.com/images?q={quote_plus(query)}"
    lines = []
    for number, item in enumerate(pictures, 1):
        source = f" · {item['source']}" if item["source"] else ""
        lines.append(f"{number}. [{item['title']}](<{item['page']}>){source}")
    first = discord.Embed(
        title=f"🔎 {query}"[:250],
        url=link,
        description="\n".join(lines),
        color=discord.Color.dark_green(),
    )
    first.set_footer(text="Results from Brave Search. Pictures belong to their owners.")
    embeds = [first, *(discord.Embed(url=link) for _ in pictures[1:])]
    for embed, item in zip(embeds, pictures):
        embed.set_image(url=item["picture"])
    return embeds
