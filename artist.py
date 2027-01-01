# SPDX-License-Identifier: BSD-2-Clause
"""Pictures for ?draw, made by FLUX 3.1 Image (Black Forest Labs)."""

import asyncio
import json
import logging
from datetime import date
from pathlib import Path

import aiohttp
from yarl import URL

import costs
import limits

log = logging.getLogger("redwood.artist")

API_URL = "https://api.bfl.ai/v1/flux-3.1-image"
TRUSTED_DOMAIN = ".bfl.ai"  # the API key is only ever sent here
MODE = "fast"  # or "quality", which costs twice as much
USUAL_PRICE = 0.015  # dollars, for ?costs if FLUX doesn't say. "quality" is 0.03
SIZE = 1024  # pixels per side; bigger pictures cost more
MAX_PROMPT = 1000  # characters
MAX_BYTES = 10 * 1024 * 1024  # Discord's basic upload limit
POLL_SECONDS = 1
GIVE_UP_SECONDS = 90


class DrawError(Exception):
    """A picture couldn't be made. The text is safe to show in chat."""


class Rejected(DrawError):
    """FLUX turned the request down, so nothing was made or billed."""


class Artist:
    def __init__(
        self, api_key: str, server_limit: int, person_limit: int, usage_file: Path
    ):
        self.api_key = api_key
        self.server_limit = server_limit
        self.person_limit = person_limit
        self.usage_file = usage_file
        self.session: aiohttp.ClientSession | None = None
        self.day = ""
        self.used: dict[str, int] = {}  # user ID -> pictures today
        self._load()

    async def close(self) -> None:
        if self.session is not None:
            await self.session.close()

    async def draw(self, user_id: int, prompt: str) -> bytes:
        """Return a JPEG of `prompt`, or raise DrawError."""
        self._take_slot(user_id)
        try:
            polling_url = await self._submit(prompt[:MAX_PROMPT])
        except Rejected:
            self._return_slot(user_id)
            raise
        # After any other failure the picture may still be billed, so the slot
        # stays used. That keeps the daily limit a firm cap on spending.
        try:
            async with asyncio.timeout(GIVE_UP_SECONDS):
                return await self._download(await self._wait(polling_url))
        except TimeoutError:
            log.error("Gave up waiting for a picture")
            raise DrawError("That one took too long, so I threw the canvas out.")

    # Talking to FLUX

    async def _submit(self, prompt: str) -> str:
        if self.session is None:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30)
            )
        body = {
            "prompt": prompt,
            "mode": MODE,
            "width": SIZE,
            "height": SIZE,
            "output_format": "jpeg",
            "safety_tolerance": 2,  # FLUX's default; 0 is strictest
        }
        try:
            async with self.session.post(
                API_URL, headers={"x-key": self.api_key}, json=body
            ) as response:
                if response.status != 200:
                    detail = (await response.text())[:300]
                    log.error("FLUX returned %s: %s", response.status, detail)
                    if response.status == 402:
                        raise Rejected("The art budget has run out.")
                    if response.status == 429:
                        raise Rejected("Too many pictures at once. Try again shortly.")
                    raise Rejected("My paintbrush is broken. Try again later.")
                data = await response.json()
                url = data["polling_url"]
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError) as error:
            log.error("FLUX request failed: %s: %s", type(error).__name__, error)
            raise DrawError("My paintbrush is broken. Try again later.")
        costs.tally.flux("Pictures", url, data.get("cost"), USUAL_PRICE)
        self._check_url(url)
        return url

    async def _wait(self, polling_url: str) -> str:
        """Wait for the picture and return its address."""
        while True:
            await asyncio.sleep(POLL_SECONDS)
            try:
                async with self.session.get(
                    polling_url,
                    headers={"x-key": self.api_key},
                    allow_redirects=False,
                ) as response:
                    response.raise_for_status()
                    data = await response.json()
            except (aiohttp.ClientError, TimeoutError, ValueError) as error:
                # A brief hiccup shouldn't lose a picture: keep trying.
                log.warning("FLUX check failed: %s: %s", type(error).__name__, error)
                continue

            status = data.get("status")
            if status == "Ready":
                return data["result"]["sample"]
            if status in ("Request Moderated", "Content Moderated"):
                costs.tally.refund(polling_url)
                log.info("FLUX refused a picture: %s", data.get("details"))
                raise DrawError("The art critics refused to let me show that one.")
            if status in ("Error", "Failed", "Task not found"):
                costs.tally.refund(polling_url)
                log.error("FLUX failed: %s %s", status, data.get("details"))
                raise DrawError("I dropped the paint. Try again.")

    async def _download(self, url: str) -> bytes:
        self._check_url(url)
        try:
            async with self.session.get(url) as response:  # no key needed
                response.raise_for_status()
                picture = await response.read()
        except aiohttp.ClientError as error:
            log.error("Picture download failed: %s: %s", type(error).__name__, error)
            raise DrawError("I finished it, then lost it. Try again.")
        if len(picture) > MAX_BYTES:
            log.error("Picture was too big for Discord: %d bytes", len(picture))
            raise DrawError("It came out too big to hang on this wall.")
        return picture

    def _check_url(self, url: str) -> None:
        parsed = URL(url)
        if parsed.scheme != "https" or not (parsed.host or "").endswith(TRUSTED_DOMAIN):
            log.error("FLUX sent an unexpected address: %s", parsed.host)
            raise DrawError("My paintbrush is broken. Try again later.")

    # Daily limits, which reset at midnight on the server's clock

    def _take_slot(self, user_id: int) -> None:
        if limits.is_manager(user_id):
            return
        today = date.today().isoformat()
        if self.day != today:
            self.day, self.used = today, {}
        mine = self.used.get(str(user_id), 0)
        if sum(self.used.values()) >= self.server_limit:
            raise DrawError("The studio is closed: no more pictures until tomorrow.")
        if mine >= self.person_limit:
            raise DrawError("You've used up your pictures for today.")
        self.used[str(user_id)] = mine + 1
        self._save()

    def _return_slot(self, user_id: int) -> None:
        if not limits.is_manager(user_id) and self.used.get(str(user_id), 0) > 0:
            self.used[str(user_id)] -= 1
            self._save()

    def _load(self) -> None:
        try:
            data = json.loads(self.usage_file.read_text())
            self.day = str(data["day"])
            self.used = {str(k): int(v) for k, v in data["used"].items()}
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            log.error("Could not read today's picture count: %s", error)

    def _save(self) -> None:
        temporary = self.usage_file.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps({"day": self.day, "used": self.used}))
            temporary.replace(self.usage_file)
        except OSError as error:
            log.error("Could not save the picture count: %s", error)
