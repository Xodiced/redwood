# SPDX-License-Identifier: BSD-2-Clause
"""Claude's current prices, for ?costs.

There's no price list made for programs, so this reads the table on Anthropic's
public pricing page, which needs no key and costs nothing. It's read at startup,
every few hours, and each time ?costs is used. If that fails or the page has
changed too much to understand, the last prices it read are kept, and the ones
below are used if it has never managed to.
"""

import asyncio
import json
import logging
import re
import time
from pathlib import Path
from typing import NamedTuple

import aiohttp

log = logging.getLogger("redwood.prices")

URL = "https://platform.claude.com/docs/en/about-claude/pricing.md"
CHECK_HOURS = 6
GIVE_UP_SECONDS = 6
MAX_BYTES = 1024 * 1024


class Price(NamedTuple):
    """Dollars per million tokens."""

    plain: float  # going in
    stored: float  # going in, and kept for the next few minutes
    reused: float  # going in, and already kept
    out: float


# As of January 2, 2027. Only used until the page has been read.
# model -> prices, in order, each for prompts over that many tokens
Table = dict[str, list[tuple[int, Price]]]
BUILT_IN: Table = {
    "claude-haiku-5-5": [
        (0, Price(0.10, 0.125, 0.01, 0.50)), (100_000, Price(0.50, 0.625, 0.05, 2.50)),
    ],
    "claude-sonnet-5-6": [(0, Price(2, 2.50, 0.10, 10))],
    "claude-opus-5-6": [(0, Price(4, 5, 0.20, 20))],
    "claude-fable-5-2": [(0, Price(8, 10, 0.20, 40))],
}
BUILT_IN_SEARCH = 0.01  # each web search Claude does

# What each column of the page's table is called, in the order of Price
COLUMNS = ("Base input tokens", "5m cache writes", "Cache hits and refreshes", "Output tokens")


class Prices:
    def __init__(self, file: Path | None = None):
        self.file = file
        self.claude: Table = dict(BUILT_IN)
        self.search = BUILT_IN_SEARCH
        self.checked = 0.0  # when the page was last read. 0: never
        if file is not None:
            self._load()

    def find(self, model: str, tokens_in: int) -> Price | None:
        """The price of one request, or None if the model isn't known."""
        chosen = None
        for over, price in self.claude.get(model, ()):
            if over == 0 or tokens_in > over:
                chosen = price
        return chosen

    async def refresh(self) -> bool:
        """Read the page again. Returns whether that worked."""
        try:
            async with asyncio.timeout(GIVE_UP_SECONDS):
                table, search = parse(await download())
        except (aiohttp.ClientError, TimeoutError, ValueError, OSError) as error:
            log.warning("Could not check Claude's prices: %s: %s", type(error).__name__, error)
            return False
        for model, rows in table.items():
            if model in self.claude and self.claude[model] != rows:
                log.info("New price for %s: %s, was %s", model, rows, self.claude[model])
        self.claude = {**self.claude, **table}
        self.search = search
        self.checked = time.time()
        self._save()
        return True

    async def keep_fresh(self) -> None:
        """Check now and then, for as long as the bot runs."""
        while True:
            try:
                await self.refresh()
            except Exception:
                log.exception("Could not check Claude's prices")
            await asyncio.sleep(CHECK_HOURS * 3600)

    def _load(self) -> None:
        try:
            data = json.loads(self.file.read_text())
            table = {
                str(model): [(int(over), Price(*map(float, price))) for over, price in rows]
                for model, rows in data["claude"].items()
            }
            search, checked = float(data["search"]), float(data["checked"])
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            log.warning("Could not read the saved prices: %s", error)
            return
        self.claude, self.search, self.checked = {**BUILT_IN, **table}, search, checked

    def _save(self) -> None:
        if self.file is None:
            return
        temporary = self.file.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps({
                "checked": self.checked, "search": self.search, "claude": self.claude,
            }))
            temporary.replace(self.file)
        except OSError as error:
            log.error("Could not save the prices: %s", error)


async def download() -> str:
    async with aiohttp.ClientSession() as session, session.get(URL) as response:
        response.raise_for_status()
        page = bytearray()
        async for piece in response.content.iter_chunked(64 * 1024):
            page += piece
            if len(page) > MAX_BYTES:
                raise ValueError("the page is far too big")
    return page.decode("utf-8", "replace")


def parse(page: str) -> tuple[Table, float]:
    """Find every model's prices, and the price of a web search, in the page.
    Raises ValueError rather than guess if it doesn't look as expected."""
    section = re.search(r"^## Model pricing$(.*?)(?=^## |\Z)", page, re.MULTILINE | re.DOTALL)
    lines = [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in (section[1] if section else "").splitlines() if line.startswith("|")
    ]
    if not lines or not set(COLUMNS) <= set(lines[0]):
        raise ValueError("the table of prices isn't there")
    places = [lines[0].index(name) for name in COLUMNS]
    table: Table = {}
    for cells in lines[2:]:
        # Such as "Claude Haiku 5.5 (for prompts over 100,000 tokens)"
        name = re.match(r"Claude [A-Z][a-z]+ [0-9.]+", cells[0])
        if name is None or len(cells) != len(lines[0]):
            continue
        found = [re.match(r"\$([0-9]+(?:\.[0-9]+)?) / MTok", cells[place]) for place in places]
        if not all(found):
            raise ValueError(f"can't read the prices for {name[0]}")
        price = Price(*(float(match[1]) for match in found))
        if not 0 < price.reused <= price.plain <= price.out < 1000:
            raise ValueError(f"the prices for {name[0]} make no sense")
        over = re.search(r"prompts over ([0-9,]+) tokens", cells[0])
        model = re.sub(r"[ .]", "-", name[0].lower())
        table.setdefault(model, []).append((int(over[1].replace(",", "")) if over else 0, price))
    search = re.search(r"web search costs \W*([0-9.]+)(?: USD)? per 1,000 searches", page)
    if not table or search is None:
        raise ValueError("some of the prices aren't there")
    return {model: sorted(rows) for model, rows in table.items()}, float(search[1]) / 1000


# The one everything uses. costs.start() swaps in one with a file.
current = Prices()


def start(file: Path) -> None:
    global current
    current = Prices(file)
