# SPDX-License-Identifier: BSD-2-Clause
"""Videos for ?videogen, made by FLUX 3.1 Video (Black Forest Labs)."""

import asyncio
import base64
import logging
from datetime import date

import aiohttp

import costs
import limits
from artist import Artist, DrawError, Rejected

log = logging.getLogger("redwood.filmer")

API_URL = "https://api.bfl.ai/v1/flux-3.1-video"
# These decide the price, which is per second of video.
MODE = "fast"  # or "quality", which costs more
USUAL_PRICE = 0.10  # dollars a second, for ?costs if FLUX doesn't say
SECONDS = 5  # from 5 to 20
RESOLUTION = "hd"  # or "fhd", "qhd" or "uhd", which cost more and make bigger files
SHAPE = "16:9"  # or "9:16", "1:1" and so on

MAX_PROMPT = 1000  # characters
# Used when someone brings a picture to life without saying how.
JUST_MOVE = "Bring this picture to life, with natural movement and fitting sound."
POLL_SECONDS = 3
# Slash commands can only be answered for 15 minutes, so stop before that.
GIVE_UP_SECONDS = 12 * 60
DOWNLOAD_SECONDS = 120


class Filmer(Artist):
    """Like Artist, with its own daily limits. Making a video takes two steps,
    start() and finish(), so the bot can say something in between."""

    async def start(self, user_id: int, prompt: str, picture: bytes | None = None) -> str:
        """Order a video, which opens on `picture` if there is one. Returns
        the address to pass to finish()."""
        self._take_slot(user_id)
        try:
            return await self._submit(prompt[:MAX_PROMPT] or JUST_MOVE, picture)
        except Rejected:
            self._return_slot(user_id)
            raise

    async def finish(self, user_id: int, polling_url: str, limit: int) -> tuple[str, bytes | None]:
        """Wait for a video. Returns its address, which works for about an
        hour, and the MP4 itself unless it's over `limit` bytes."""
        try:
            async with asyncio.timeout(GIVE_UP_SECONDS):
                url = await self._wait(polling_url)
        except Rejected:  # refused or failed, which FLUX doesn't charge for
            self._return_slot(user_id)
            raise
        except TimeoutError:
            # It may still get made and billed, so the slot stays used.
            log.error("Gave up waiting for a video")
            raise DrawError("That one took too long, so the studio pulled the plug.")
        self._check_url(url)
        return url, await self._fetch(url, limit)

    async def _submit(self, prompt: str, picture: bytes | None = None) -> str:
        if self.session is None:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
        body = {
            "prompt": prompt,
            "mode": MODE,
            "duration": SECONDS,
            "resolution": RESOLUTION,
            "safety_tolerance": 2,  # FLUX's default; 0 is strictest
        }
        if picture is None:
            body["aspect_ratio"] = SHAPE
        else:  # leave the shape for FLUX to match to the picture
            body["start_frame"] = base64.b64encode(picture).decode()
        try:
            async with self.session.post(
                API_URL, headers={"x-key": self.api_key}, json=body
            ) as response:
                if response.status != 200:
                    log.error("FLUX returned %s: %s", response.status, (await response.text())[:300])
                    if response.status == 402:
                        raise Rejected("The film budget has run out.")
                    if response.status == 429:
                        raise Rejected("Too many videos at once. Try again in a few minutes.")
                    raise Rejected("My camera is broken. Try again later.")
                data = await response.json()
                url = data["polling_url"]
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError) as error:
            log.error("FLUX request failed: %s: %s", type(error).__name__, error)
            raise DrawError("My camera is broken. Try again later.")
        costs.tally.flux("Videos", url, data.get("cost"), USUAL_PRICE * SECONDS)
        self._check_url(url)
        log.info("Filming %d seconds, for %s credits", SECONDS, data.get("cost") or "unknown")
        return url

    async def _wait(self, polling_url: str) -> str:
        while True:
            await asyncio.sleep(POLL_SECONDS)
            try:
                async with self.session.get(
                    polling_url, headers={"x-key": self.api_key}, allow_redirects=False
                ) as response:
                    response.raise_for_status()
                    data = await response.json()
                status = data.get("status")
                if status == "Ready":
                    return data["result"]["sample"]
            except (
                aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError, AttributeError
            ) as error:
                # A brief hiccup shouldn't lose a video: keep trying.
                log.warning("FLUX check failed: %s: %s", type(error).__name__, error)
                continue
            if status in ("Request Moderated", "Content Moderated"):
                costs.tally.refund(polling_url)
                log.info("FLUX refused a video: %s", data.get("details"))
                raise Rejected("The censors burned that one. Try a different idea.")
            if status in ("Error", "Failed", "Task not found"):
                costs.tally.refund(polling_url)
                log.error("FLUX failed: %s %s", status, data.get("details"))
                raise Rejected("The film jammed. Try again.")

    async def _fetch(self, url: str, limit: int) -> bytes | None:
        """Download a video, or return None if it's too big or won't come."""
        try:
            async with self.session.get(  # no key needed
                url, timeout=aiohttp.ClientTimeout(total=DOWNLOAD_SECONDS)
            ) as response:
                response.raise_for_status()
                video = bytearray()
                async for piece in response.content.iter_chunked(256 * 1024):
                    video += piece
                    if len(video) > limit:
                        log.warning("Video was over Discord's limit of %d bytes", limit)
                        return None
                return bytes(video)
        except (aiohttp.ClientError, TimeoutError) as error:
            log.error("Video download failed: %s: %s", type(error).__name__, error)
            return None

    def _take_slot(self, user_id: int) -> None:
        if limits.is_manager(user_id):
            return
        today = date.today().isoformat()
        if self.day != today:
            self.day, self.used = today, {}
        mine = self.used.get(str(user_id), 0)
        if sum(self.used.values()) >= self.server_limit:
            raise DrawError("The movie theater is closed: no more videos until tomorrow.")
        if mine >= self.person_limit:
            raise DrawError("You've used up your videos for today.")
        self.used[str(user_id)] = mine + 1
        self._save()
