# SPDX-License-Identifier: BSD-2-Clause
"""Draws the map for ?locationshow from OpenStreetMap tiles.

This reads and writes PNG files with only Python's standard library, because
the usual image library has to be compiled on FreeBSD.
"""

import base64
import math
import struct
import zlib

TILE = 256  # pixels per side of a map tile
WIDTH, HEIGHT = 768, 512
GREY = bytes((221, 221, 221))

# "© OpenStreetMap contributors" as a black and white picture. OpenStreetMap
# asks for this credit on the map itself.
CREDIT_SIZE = (192, 13)
CREDIT_BITS = zlib.decompress(base64.b85decode(
    'c-muNKnE;flD|O)NZL3sFt~7l1sYTsKn#fkN<h*HDDEZ!5oZC5n?G>0lZ$cqI?v{tMCAuQo1IUWA'
    'F;F9+@PW0Xl$J1;AWiWs?j<_GVMs4T8c*65eJ~SqN0<Hi=vaO1}levQ%j4AiiT4Q14!K7iOI#j&g'
    'DccT)epfXuhHXP+Y;m<wPr7yuktJ9%Dl%Cl|vc7mi+_`7JGKDH&-k4nX(Y$vN4S$k~)|lmgw;@<j'
    'dcI-BMOpi>oKK4nDpI7#9FqW(LY'
))


def position(lat: float, lon: float, zoom: int) -> tuple[float, float]:
    """Where a place is on the world map at this zoom, in pixels."""
    lat = max(-85.0511, min(85.0511, lat))
    size = TILE * 2 ** zoom
    x = (lon + 180) / 360 * size
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * size
    return x, y


def corner(lat: float, lon: float, zoom: int) -> tuple[int, int]:
    """The top left pixel of a map centred on a place."""
    x, y = position(lat, lon, zoom)
    return round(x - WIDTH / 2), round(y - HEIGHT / 2)


def tiles_for(lat: float, lon: float, zoom: int) -> list[tuple[int, int]]:
    """The tiles needed, as (column, row). They may lie past the map's edges."""
    left, top = corner(lat, lon, zoom)
    return [
        (column, row)
        for row in range(top // TILE, (top + HEIGHT - 1) // TILE + 1)
        for column in range(left // TILE, (left + WIDTH - 1) // TILE + 1)
    ]


def zoom_to_fit(south: float, north: float, west: float, east: float) -> int:
    """The closest zoom that shows a whole area."""
    for zoom in range(12, 2, -1):
        x1, y1 = position(north, west, zoom)
        x2, y2 = position(south, east, zoom)
        if abs(x2 - x1) <= WIDTH and abs(y2 - y1) <= HEIGHT:
            return zoom
    return 2


def draw_map(lat: float, lon: float, zoom: int, tiles: dict[tuple[int, int], bytes]) -> bytes:
    """Join tiles into one PNG with a pin in the middle. Missing or unreadable
    tiles are left grey."""
    left, top = corner(lat, lon, zoom)
    canvas = [bytearray(GREY * WIDTH) for _ in range(HEIGHT)]
    for (column, row), data in tiles.items():
        try:
            rows = read_png(data)
        except (ValueError, IndexError, struct.error, zlib.error):
            continue
        x, y = column * TILE - left, row * TILE - top
        first, last = max(0, -x), min(TILE, WIDTH - x)
        for i, pixels in enumerate(rows):
            if 0 <= y + i < HEIGHT and first < last:
                canvas[y + i][(x + first) * 3:(x + last) * 3] = pixels[first * 3:last * 3]
    draw_pin(canvas, WIDTH // 2, HEIGHT // 2)
    draw_credit(canvas)
    return write_png(canvas)


def draw_pin(canvas: list[bytearray], tip_x: int, tip_y: int) -> None:
    """Draw a red pin whose point touches the place."""
    radius, centre_y = 13, tip_y - 30
    for y in range(centre_y - radius - 2, tip_y + 1):
        for x in range(tip_x - radius - 2, tip_x + radius + 3):
            away = math.hypot(x - tip_x, y - centre_y)
            # Below the round part, the pin narrows to its point.
            edge = away - radius
            if y > centre_y + 4:
                narrow = radius * (tip_y - y) / (tip_y - centre_y - 4)
                edge = min(edge, abs(x - tip_x) - narrow)
            if away <= 5:
                color = (255, 255, 255)
            elif edge <= 0:
                color = (214, 40, 40)
            elif edge <= 1.8:
                color = (110, 10, 10)
            else:
                continue
            canvas[y][x * 3:x * 3 + 3] = bytes(color)


def draw_credit(canvas: list[bytearray]) -> None:
    width, height = CREDIT_SIZE
    left, top = WIDTH - width - 5, HEIGHT - height - 4
    for y in range(top - 4, HEIGHT):
        canvas[y][(left - 5) * 3:] = b"\xff" * ((WIDTH - left + 5) * 3)
    for y in range(height):
        for x in range(width):
            if CREDIT_BITS[y * (width // 8) + x // 8] >> (7 - x % 8) & 1:
                canvas[top + y][(left + x) * 3:(left + x) * 3 + 3] = b"\x22\x22\x22"


def read_png(data: bytes) -> list[bytes]:
    """Read a map tile into rows of red, green and blue bytes."""
    width, height, rows = read_pixels(data)
    if (width, height) != (TILE, TILE):
        raise ValueError("not a tile")
    return rows


def read_pixels(data: bytes, behind: tuple[int, ...] | None = None) -> tuple[int, int, list[bytes]]:
    """Read a PNG into its width, height and rows of red, green and blue bytes.
    See-through parts show the color `behind`, if it's given."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    at, palette, packed, header = 8, b"", b"", None
    while at < len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + length]
        at += length + 12
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            palette = body
        elif kind == b"IDAT":
            packed += body
        elif kind == b"IEND":
            break
    if header is None:
        raise ValueError("no header")
    width, height, depth, color, _, _, interlace = header
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color)
    if not (0 < width <= 1024 and 0 < height <= 1024) or interlace or not channels:
        raise ValueError("not a picture this can read")
    if depth != 8 and not (channels == 1 and depth in (1, 2, 4)):
        raise ValueError("unusual color depth")
    stride = (width * channels * depth + 7) // 8
    size = (stride + 1) * height
    unpacker = zlib.decompressobj()
    raw = unpacker.decompress(packed, size)  # never unpack more than expected
    if len(raw) != size:
        raise ValueError("cut short")

    # Tables that turn palette or grey values into each of the three colors.
    if color == 3:
        palette = palette[:768].ljust(768, b"\0")
        tables = [palette[i::3] for i in range(3)]
    elif channels == 1:
        top_value = 2 ** depth - 1
        ramp = bytes(min(255, v * 255 // top_value) for v in range(256))
        tables = [ramp] * 3

    rows, above, step = [], bytes(stride), max(1, channels * depth // 8)
    for y in range(height):
        start = y * (stride + 1)
        line = unfilter(raw[start], bytearray(raw[start + 1:start + 1 + stride]), above, step)
        above = line
        if depth < 8:
            mask = 2 ** depth - 1
            line = bytes(
                byte >> shift & mask for byte in line for shift in range(8 - depth, -1, -depth)
            )[:width]
        pixels = bytearray(width * 3)
        for i in range(3):
            if channels == 1:
                pixels[i::3] = line.translate(tables[i])
            elif channels == 2:
                pixels[i::3] = line[0::2]
            else:
                pixels[i::3] = line[i::channels]
        if behind and channels == 4:
            for x, solid in enumerate(line[3::4]):
                if solid < 255:
                    for i in range(3):
                        at = x * 3 + i
                        pixels[at] = (pixels[at] * solid + behind[i] * (255 - solid)) // 255
        rows.append(bytes(pixels))
    return width, height, rows


def unfilter(kind: int, line: bytearray, above: bytes, step: int) -> bytes:
    """Undo the PNG format's row filters."""
    if kind == 1:
        for i in range(step, len(line)):
            line[i] = line[i] + line[i - step] & 255
    elif kind == 2:
        for i, up in enumerate(above):
            line[i] = line[i] + up & 255
    elif kind == 3:
        for i, up in enumerate(above):
            before = line[i - step] if i >= step else 0
            line[i] = line[i] + (before + up) // 2 & 255
    elif kind == 4:
        for i, up in enumerate(above):
            a = line[i - step] if i >= step else 0
            c = above[i - step] if i >= step else 0
            p = a + up - c
            pa, pb, pc = abs(p - a), abs(p - up), abs(p - c)
            line[i] = line[i] + (a if pa <= pb and pa <= pc else up if pb <= pc else c) & 255
    elif kind != 0:
        raise ValueError("unknown row filter")
    return bytes(line)


def write_png(rows: list[bytearray]) -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    header = struct.pack(">IIBBBBB", len(rows[0]) // 3, len(rows), 8, 2, 0, 0, 0)
    pixels = zlib.compress(b"".join(b"\0" + bytes(row) for row in rows), 6)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")
