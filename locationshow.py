# SPDX-License-Identifier: BSD-2-Clause
"""Maps and photos for ?locationshow.

The map and place search come from OpenStreetMap, and the photo from Wikimedia
Commons. All are free with no key, but shared by everyone, so this follows
their rules: say who is asking, search at most once a second, keep map tiles
instead of fetching them again, and credit the sources.
"""

import asyncio
import html
import io
import json
import logging
import random
import re
import time
from pathlib import Path

import aiohttp
import discord

import mapimage

log = logging.getLogger("redwood.locationshow")

SEARCH_URL = "https://nominatim.openstreetmap.org/search"
REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
WIKIPEDIA_URL = "https://{language}.wikipedia.org/w/api.php"
COMMONS_URL = "https://commons.wikimedia.org/w/api.php"

SEARCH_GAP = 1.1  # seconds between place searches
KEEP_TILES = 7 * 24 * 3600  # seconds, if the server doesn't say how long
MOST_TILES = 3000  # stored on disk, about 60 MB
PHOTO_WIDTH = 960
# Files that aren't really photos of the place.
NOT_PHOTOS = re.compile(
    r"\b(map|maps|logo|flag|seal|coat of arms|diagram|chart|plan|portrait|signature|locator)\b",
    re.IGNORECASE,
)
# Snapshots that say little about a place, going by their names.
SNAPSHOTS = re.compile(
    r"\b(restaurant|bar|cafe|menu|food|lunch|dinner|breakfast|beer|interior|inside|indoors|"
    r"selfie|party|wedding|meeting|conference|meetup|hackathon|speaker|cat|dog)\b",
    re.IGNORECASE,
)
LANDMARK_METRES = 1000  # how far away a landmark named in the address can be
NEARBY_METRES = 400  # how far away any other landmark can be
SNAPSHOT_METRES = 150  # how far away an ordinary photo can be
# Wikipedia's words for whole areas, which aren't landmarks.
AREAS = {"city", "country", "state", "adm1st", "adm2nd", "adm3rd", "satellite"}


class LocationError(Exception):
    """The place couldn't be shown. The text is safe to show in chat."""


def coordinates(text: str) -> tuple[float, float] | None:
    """Read "33.749, -84.388" or "33.749° N, 84.388° W"."""
    match = re.fullmatch(
        r"\s*([+-]?\d{1,2}(?:\.\d+)?)\s*°?\s*([NS])?\s*[, ]\s*"
        r"([+-]?\d{1,3}(?:\.\d+)?)\s*°?\s*([EW])?\s*",
        text, re.IGNORECASE,
    )
    if not match:
        return None
    lat, lon = float(match[1]), float(match[3])
    if (match[2] or "").upper() == "S":
        lat = -abs(lat)
    if (match[4] or "").upper() == "W":
        lon = -abs(lon)
    return (lat, lon) if abs(lat) <= 90 and abs(lon) <= 180 else None


class Place:
    def __init__(self, lat: float, lon: float, name: str, zoom: int, tags: dict, exact: bool):
        self.lat = lat
        self.lon = lon
        self.name = name
        self.zoom = zoom
        self.tags = tags
        self.exact = exact  # an address or point, rather than a town or bigger
        self.typed = ""  # the first part of what was searched for


def read_place(data: dict) -> Place:
    """Turn a search result into a Place, choosing how close to zoom."""
    lat, lon = float(data["lat"]), float(data["lon"])
    south, north, west, east = (float(x) for x in data["boundingbox"])
    rank = int(data.get("place_rank", 30))
    if rank >= 26:  # streets and buildings
        zoom = 17
    elif rank >= 17:  # neighborhoods
        zoom = 15
    elif rank >= 13:  # cities and towns: show the middle, not the whole thing
        zoom = 14
    else:  # counties, states and countries
        zoom = mapimage.zoom_to_fit(south, north, west, east)
        lat, lon = (south + north) / 2, (west + east) / 2
    return Place(lat, lon, data["display_name"], zoom, data.get("extratags") or {}, rank >= 26)


class Locations:
    def __init__(self, contact: str, folder: Path):
        # Both services ask to be told which app this is and how to reach you.
        self.contact = contact
        self.agent = f"CodenameRedwood/1.0 (Discord bot; {contact or 'private server'})"
        self.folder = folder
        self.session: aiohttp.ClientSession | None = None
        self.known: dict[str, Place] = {}
        self._searching = asyncio.Lock()
        self._last_search = -SEARCH_GAP
        self._tiles_at_once = asyncio.Semaphore(2)

    async def close(self) -> None:
        if self.session is not None:
            await self.session.close()

    async def show(self, query: str) -> tuple[list[discord.Embed], discord.File]:
        """Return a map and maybe a photo, or raise LocationError."""
        if self.session is None:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=20), headers={"User-Agent": self.agent}
            )
        place = await self._find(" ".join(query.split())[:200])
        picture, photo = await asyncio.gather(self._map(place), self._photo(place))
        return build(place, photo), discord.File(picture, filename="map.png")

    # Finding the place

    async def _find(self, query: str) -> Place:
        key = query.casefold()
        async with self._searching:  # one at a time, for everyone together
            if key not in self.known:
                spot = coordinates(query)
                place = await (self._name(*spot) if spot else self._search(query))
                if not spot:
                    place.typed = query.split(",")[0]
                if len(self.known) >= 500:
                    self.known.pop(next(iter(self.known)))
                self.known[key] = place
            return self.known[key]

    async def _search(self, query: str) -> Place:
        results = await self._ask(SEARCH_URL, q=query, limit=1, extratags=1)
        if not isinstance(results, list) or not results:
            raise LocationError(
                "I can't find that place. Try `Atlanta, Georgia`, a street address, "
                "or coordinates like `33.749, -84.388`."
            )
        try:
            return read_place(results[0])
        except (KeyError, TypeError, ValueError) as error:
            log.error("Unexpected place: %s: %s", type(error).__name__, error)
            raise LocationError("The map people sent back nonsense. Try again later.")

    async def _name(self, lat: float, lon: float) -> Place:
        """Name the area around some coordinates, but not the exact address."""
        name = "Somewhere remote"
        data = await self._ask(REVERSE_URL, lat=lat, lon=lon, zoom=14)
        if isinstance(data, dict) and isinstance(data.get("display_name"), str):
            name = data["display_name"]
        return Place(lat, lon, name, 16, {}, True)

    async def _ask(self, url: str, **params):
        wait = self._last_search + SEARCH_GAP - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_search = time.monotonic()
        params = {"format": "jsonv2", "accept-language": "en", **params}
        try:
            async with self.session.get(url, params=params) as response:
                if response.status != 200:
                    log.error("Nominatim returned %s: %s", response.status,
                              (await response.text())[:200])
                    raise LocationError("The map search is refusing me. Try again later.")
                return await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            log.error("Place search failed: %s: %s", type(error).__name__, error)
            raise LocationError("I couldn't reach the map search. Try again later.")

    # Drawing the map

    async def _map(self, place: Place) -> io.BytesIO:
        spots = mapimage.tiles_for(place.lat, place.lon, place.zoom)
        found = await asyncio.gather(*(self._tile(place.zoom, x, y) for x, y in spots))
        tiles = {spot: data for spot, data in zip(spots, found) if data}
        if not tiles:
            raise LocationError("I couldn't fetch the map. Try again later.")
        # In another thread, so the rest of the bot isn't held up.
        png = await asyncio.to_thread(
            mapimage.draw_map, place.lat, place.lon, place.zoom, tiles
        )
        return io.BytesIO(png)

    async def _tile(self, zoom: int, x: int, y: int) -> bytes | None:
        """Get one tile, from disk if it's still fresh."""
        across = 2 ** zoom
        if not 0 <= y < across:
            return None  # past the top or bottom of the world
        x %= across
        image = self.folder / f"{zoom}-{x}-{y}.png"
        notes = image.with_suffix(".json")
        saved, info = None, {}
        try:
            saved, info = image.read_bytes(), json.loads(notes.read_text())
            if time.time() < info["until"]:
                return saved
        except (OSError, ValueError, KeyError, TypeError):
            pass
        headers = {"If-None-Match": info["etag"]} if saved and info.get("etag") else {}
        try:
            async with self._tiles_at_once, self.session.get(
                TILE_URL.format(z=zoom, x=x, y=y), headers=headers
            ) as response:
                if response.status == 304 and saved:
                    data = saved
                elif response.status == 200:
                    data = await response.read()
                else:
                    log.error("Map tile returned %s", response.status)
                    return saved
                age = re.search(r"max-age=(\d+)", response.headers.get("Cache-Control", ""))
                info = {
                    "until": time.time() + (int(age[1]) if age else KEEP_TILES),
                    "etag": response.headers.get("ETag") or info.get("etag"),
                }
        except (aiohttp.ClientError, TimeoutError) as error:
            log.error("Map tile failed: %s: %s", type(error).__name__, error)
            return saved
        try:
            self.folder.mkdir(exist_ok=True)
            image.write_bytes(data)
            notes.write_text(json.dumps(info))
            self._tidy()
        except OSError as error:
            log.error("Could not save a map tile: %s", error)
        return data

    def _tidy(self) -> None:
        """Now and then, delete the oldest tiles if there are too many."""
        if random.random() > 0.02:
            return
        images = sorted(self.folder.glob("*.png"), key=lambda f: f.stat().st_mtime)
        for image in images[:-MOST_TILES]:
            image.unlink(missing_ok=True)
            image.with_suffix(".json").unlink(missing_ok=True)

    # Finding a photo

    async def _photo(self, place: Place) -> dict | None:
        """Find a freely licensed photo, or None. The map works without one."""
        if not self.contact:
            return None  # Wikimedia requires a way to reach you
        try:
            if not place.exact:
                photo = await self._lead_photo(place.tags.get("wikipedia", ""))
                if photo or place.zoom < 12:
                    return photo
            return await self._nearby_photo(place)
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError,
                AttributeError) as error:
            log.warning("No photo: %s: %s", type(error).__name__, error)
            return None

    async def _wiki(self, url: str, **params) -> list[dict]:
        params = {"action": "query", "format": "json", "formatversion": 2, **params}
        async with self.session.get(url, params=params) as response:
            response.raise_for_status()
            data = await response.json()
        return (data.get("query") or {}).get("pages") or []

    async def _lead_photo(self, article: str) -> dict | None:
        """The main picture of a town's Wikipedia article, such as "en:Atlanta"."""
        language, _, title = article.partition(":")
        if not title or not re.fullmatch(r"[a-z][a-z-]{1,11}", language):
            return None
        pages = await self._wiki(
            WIKIPEDIA_URL.format(language=language), prop="pageimages", titles=title,
            piprop="name", pilicense="free", redirects=1,
        )
        names = [page["pageimage"] for page in pages if page.get("pageimage")]
        return (await self._photos_named(names)).get(tidy(names[0])) if names else None

    async def _photos_named(self, names: list[str]) -> dict[str, dict]:
        """Look up files on Commons. Returns name -> photo, for the usable ones."""
        pages = await self._wiki(
            COMMONS_URL, titles="|".join(f"File:{name}" for name in names), **PHOTO_DETAILS
        )
        found = {}
        for page in pages:
            if photo := read_photo(page):
                found[tidy(page["title"].partition(":")[2])] = photo
        return found

    async def _nearby_photo(self, place: Place) -> dict | None:
        """The best photo for an address or point: a landmark if there is one,
        or else an ordinary photo taken right there."""
        return await self._landmark(place) or await self._snapshot(place)

    async def _landmark(self, place: Place) -> dict | None:
        """The picture of a place nearby that has its own Wikipedia article."""
        spot = f"{place.lat}|{place.lon}"
        pages = await self._wiki(
            WIKIPEDIA_URL.format(language="en"), generator="geosearch", ggscoord=spot,
            ggsradius=LANDMARK_METRES, ggslimit=50, ggsnamespace=0,
            prop="pageimages|coordinates", piprop="name", pilicense="free", pilimit=50,
            coprop="type", codistancefrompoint=spot, colimit=50,
        )
        options = []
        for page in pages:
            where = (page.get("coordinates") or [{}])[0]
            distance, name = where.get("dist"), page.get("pageimage")
            if distance is None or not name or where.get("type") in AREAS:
                continue
            # "Apple Park" is in "1 Apple Park Way", so that's the best choice.
            named = is_named(page["title"], place.typed)
            if named or distance <= NEARBY_METRES:
                options.append((not named, distance, page["title"], name))
        options.sort()
        options = options[:5]
        if not options:
            return None
        photos = await self._photos_named([name for *_, name in options])
        for unnamed, distance, title, name in options:
            if photo := photos.get(tidy(name)):
                about = "Nearby landmark, about" if unnamed else "About"
                return {**photo, "title": title,
                        "caption": f"{about} {round(distance)} m from the pin"}
        return None

    async def _snapshot(self, place: Place) -> dict | None:
        """The closest ordinary photo, if one was taken at the spot itself."""
        spot = f"{place.lat}|{place.lon}"
        pages = await self._wiki(
            COMMONS_URL, generator="geosearch", ggscoord=spot, ggsnamespace=6,
            ggsradius=SNAPSHOT_METRES if place.exact else 1000, ggslimit=30,
            **{**PHOTO_DETAILS, "prop": "imageinfo|coordinates"},
            codistancefrompoint=spot, colimit=50,
        )
        photos = []
        for page in pages:
            photo = read_photo(page)
            distance = (page.get("coordinates") or [{}])[0].get("dist")
            if photo and distance is not None and not SNAPSHOTS.search(photo["title"]):
                photo["caption"] = f"Taken about {round(distance)} m from the pin"
                photos.append((distance, photo["source"], photo))
        return min(photos)[2] if photos else None


def tidy(name: str) -> str:
    """File names come with either underscores or spaces."""
    return name.replace("_", " ")


def is_named(title: str, typed: str) -> bool:
    """Whether every word of an article's title is in what someone typed."""
    words = re.findall(r"\w+", title.partition("(")[0].casefold())
    given = re.findall(r"\w+", typed.casefold())
    return len("".join(words)) >= 4 and all(word in given for word in words)


PHOTO_DETAILS = {
    "prop": "imageinfo",
    "iiprop": "url|mime|size|extmetadata",
    "iiurlwidth": PHOTO_WIDTH,
    "iiextmetadatafilter": "Artist|LicenseShortName",
}


def read_photo(page: dict) -> dict | None:
    """Pick out what's needed to show and credit a photo, if it's usable."""
    info = (page.get("imageinfo") or [None])[0]
    title = page.get("title", "").partition(":")[2].rpartition(".")[0].replace("_", " ")
    if not info or info.get("mime") != "image/jpeg" or info.get("width", 0) < 640:
        return None
    if NOT_PHOTOS.search(title):
        return None
    picture, source = info.get("thumburl"), info.get("descriptionurl")
    if not all(isinstance(u, str) and u.startswith("https://") for u in (picture, source)):
        return None
    extra = info.get("extmetadata") or {}
    return {
        "title": title[:200] or "Photo",
        "picture": picture,
        "source": source,
        "artist": plain((extra.get("Artist") or {}).get("value")) or "Unknown",
        "license": plain((extra.get("LicenseShortName") or {}).get("value")),
        "caption": "",
    }


def plain(value: object) -> str:
    """Turn Wikimedia's HTML into plain text."""
    if not isinstance(value, str):
        return ""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", value)).split())[:100]


def build(place: Place, photo: dict | None) -> list[discord.Embed]:
    link = (
        f"https://www.openstreetmap.org/?mlat={place.lat:.5f}&mlon={place.lon:.5f}"
        f"#map={place.zoom}/{place.lat:.5f}/{place.lon:.5f}"
    )
    embed = discord.Embed(
        title=f"📍 {place.name}"[:250],
        url=link,
        description=f"**Latitude, longitude:** `{place.lat:.5f}, {place.lon:.5f}`",
        color=discord.Color.dark_green(),
    )
    embed.set_image(url="attachment://map.png")
    embed.set_footer(text="Map © OpenStreetMap contributors · openstreetmap.org/copyright")
    if photo is None:
        return [embed]
    second = discord.Embed(
        title=photo["title"], url=photo["source"], color=discord.Color.dark_green()
    )
    if photo["caption"]:
        second.description = photo["caption"]
    second.set_image(url=photo["picture"])
    credit = " · ".join(x for x in (f"Photo: {photo['artist']}", photo["license"]) if x)
    second.set_footer(text=f"{credit} · Wikimedia Commons")
    return [embed, second]
