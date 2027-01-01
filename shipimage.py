# SPDX-License-Identifier: BSD-2-Clause
"""Draws the card for ?ship: two avatars and a heart that fills up.

Like the map, this uses only Python's standard library.
"""

import base64
import functools
import math
import struct
import zlib

from mapimage import read_pixels, write_png

WIDTH, HEIGHT = 600, 220
AVATAR = 164  # pixels across
HEART = 150
BACKGROUND = (43, 24, 41)
EDGE = (92, 35, 70)
FULL, EMPTY = (237, 41, 87), (92, 52, 76)
SPARE = [(88, 101, 242), (87, 172, 110)]  # circles for avatars that won't load

# Numbers and a percent sign, as pictures: widths, height, and how solid each
# pixel is.
GLYPH_WIDTHS = {'0': 25, '1': 25, '2': 25, '3': 25, '4': 25, '5': 25, '6': 25, '7': 25, '8': 25, '9': 25, '%': 36}
GLYPH_HEIGHT = 26
GLYPHS = zlib.decompress(base64.b85decode(
    'c-rk*Ta_ds3@r(ffCMCz1SB8<2}nQ!5|DrdBp{(AY(1bz2$|VEXSVle>#MtO5kej}3B7I4V?wD%EzxY`G3Dq'
    '_#gISn6NKN7!?)k{F+ckQ<R(FFDm)(xUhqh6h(<f88vyiHMyt22jBn37sR8l%dVW$=`5{<S-QBzU{(N#2*uM'
    'ZoQR3#Jy7B>oWRkXfWJVOtE<1|3HhdclXZX~0_(%Z<+J;oQoK4!`CxMcK+aYrRN9upzV?bu17(NG_nc(6Xp-'
    '0VOM@s2X(aR&KL6XCO&Jr9r;00>fVFTOuvJI%6VW8mDh6p3CD1V^bk^n_HYCIM*2FVmb(nD4i=HJs=kSdg6`'
    'qS97&hIz&ENU%2!CL%$ux6oSBBV}ZOuXWbsviSR$oO;x;u(q20<%VcMhLiBkP?8mmN<#@UG_$w%VCc+c)8hl'
    '_-Guvixrcd-#r40Sx(jn2x?mcM*smJp*7_p(<&S|)fNXlHX#vaSrgzLtVNwWCaVE&UT_KLWWs^Gt%05-;3|m'
    '(>?M5$+-0N^9nbxtYh2R;2VN!OGS4|s1>m+`<-ncME;9h?Z3zyf#|aFuEnsH=`qvpqo$n^Vy-7p?H3FFed88'
    'u&3?fbf*kkqB&j7qkN2#R$4S+SN@#BD&^5V~dl<!6ubGw#W?OCe=lDb)(yxa>Ecd`uVKr4=ldd^TSaX2UUU8'
    ')oNHwEMtrPIDGH`iBBWE5AIpRW~m4#aOfyX}eC7B>iBp24Ihzw-{trhAwPw53oHRUEhCJ!(TMB$}2oun}&y>'
    'Q?Xt%<LR*@B%OOhM+>ZjyMX_BdLTrc-S=fwuA8yTI#f*5`}@X1MCGYNw_TrR0t#STNtI2_9AX9H!A>%C88?U'
    '7uZ{dt80X5qDU>|n^3wghwZzmN4BM%gmU?wOuXVXcHZP?03`rLnkK9?97wUpc_HATh%ew#?1Tkd73zwW+B9j'
    'vG3$Y)dp=8~XSVf7^bgG!{-XJ=+nxN3ER+&08J^wT7Bfb+Qt>LnxYV0@cTLYYb~Rp(2U~>`QsWa<<Oz$d-wb'
    '8P9-dC3Gbdhagp-SRWSSna=ymaUgRAqSIkoDywlK79Lpju8hD1yqhr)RQ<gtQ^N_cd}n+Ksfx9mw$0fCuCGp'
    'sKf{ci-^HOyQ<Np7Ohv>Kgf^S+}qJIH&<QG{c($jI02a9JE2Q1B&mF&Vb`Et=te$XWtk5*5&7g*Sg39Y;}n@'
    'BEYG!6cQOunE5P%!8p&W(0TjSH&xkXvkxZHGZZc^M1ST&d#1J(-LK+8f=&O!~w+mIGY32)WmYk?fhlzyR#y<'
    '-B$vYZE>M90{(W(zP$6vIAZ53lXJ><Q=?ett0QQRD#N;FDp2XId2bG+x$1>CYgGS9ef^GO<%;bEyf!kO6Q4`'
    'wvzt|&n`~HDMRmmK<%`gqu*b_|K`(r&pFD!JB&Wd?K$=9q(yh<kzIA|#Hwd}eHTPWiyt(LqCAl6(nbmIJO=k'
    'L$i6!3n{NkMvpW<FSy=`CWjN;Qig4o$fe6DS%NPMn+F~=wN=`Xay=p_'
))


def draw_card(percent: int, avatars: list[bytes | None]) -> bytes:
    """Return a PNG. Avatars are PNG files, or None to leave a plain circle."""
    canvas = []
    for y in range(HEIGHT):
        row = bytearray()
        for x in range(WIDTH):
            away = min(1.0, abs(x - WIDTH / 2) / (WIDTH / 2))
            row += bytes(round(a + (b - a) * away * 0.6) for a, b in zip(BACKGROUND, EDGE))
        canvas.append(row)
    for side, data in enumerate(avatars):
        centre = 112 if side == 0 else WIDTH - 112
        draw_avatar(canvas, centre, HEIGHT // 2, data, SPARE[side])
    draw_heart(canvas, percent)
    draw_number(canvas, f"{percent}%")
    return write_png(canvas)


def blend(row: bytearray, x: int, color, amount: float) -> None:
    if amount >= 1:
        row[x * 3:x * 3 + 3] = bytes(color)
    elif amount > 0:
        for i in range(3):
            at = x * 3 + i
            row[at] = round(row[at] + (color[i] - row[at]) * amount)


def draw_avatar(canvas, centre_x: int, centre_y: int, data: bytes | None, spare) -> None:
    """Draw an avatar in a circle with a white ring."""
    width = height = 0
    rows: list[bytes] = []
    if data:
        try:
            width, height, rows = read_pixels(data, BACKGROUND)
        except (ValueError, IndexError, struct.error, zlib.error):
            rows = []
    radius = AVATAR / 2
    for y in range(-int(radius) - 5, int(radius) + 6):
        for x in range(-int(radius) - 5, int(radius) + 6):
            away = math.hypot(x, y)
            ring = radius + 4.5 - away
            if ring <= 0:
                continue
            row = canvas[centre_y + y]
            blend(row, centre_x + x, (255, 255, 255), min(1.0, ring))
            inside = radius + 0.5 - away
            if inside > 0:
                color = spare
                if rows:
                    color = sample(rows, width, height, (x + radius) / AVATAR, (y + radius) / AVATAR)
                blend(row, centre_x + x, color, min(1.0, inside))


def sample(rows, width: int, height: int, u: float, v: float) -> tuple[int, ...]:
    """Read a smooth color from a picture. u and v run from 0 to 1."""
    x = min(max(u * width - 0.5, 0), width - 1)
    y = min(max(v * height - 0.5, 0), height - 1)
    x0, y0 = int(x), int(y)
    x1, y1 = min(x0 + 1, width - 1), min(y0 + 1, height - 1)
    fx, fy = x - x0, y - y0
    top, bottom = rows[y0], rows[y1]
    return tuple(
        round(
            (top[x0 * 3 + i] * (1 - fx) + top[x1 * 3 + i] * fx) * (1 - fy)
            + (bottom[x0 * 3 + i] * (1 - fx) + bottom[x1 * 3 + i] * fx) * fy
        )
        for i in range(3)
    )


@functools.cache
def heart_shape() -> list[list[float]]:
    """How much of each pixel the heart covers. Worked out once, then kept."""
    shape = []
    for y in range(HEART):
        line = []
        for x in range(HEART):
            hits = 0
            for i in (1, 3, 5):
                for j in (1, 3, 5):
                    a = ((x + i / 6) / HEART - 0.5) * 2.5
                    b = (0.52 - (y + j / 6) / HEART) * 2.5
                    hits += (a * a + b * b - 1) ** 3 - a * a * b ** 3 <= 0
            line.append(hits / 9)
        shape.append(line)
    return shape


def draw_heart(canvas, percent: int) -> None:
    shape = heart_shape()
    used = [y for y, line in enumerate(shape) if any(line)]
    first, last = used[0], used[-1]
    level = last + 1 - (last + 1 - first) * percent / 100
    left, top = (WIDTH - HEART) // 2, (HEIGHT - HEART) // 2
    for y, line in enumerate(shape):
        color = FULL if y >= level else EMPTY
        for x, cover in enumerate(line):
            if cover:
                blend(canvas[top + y], left + x, color, cover)


def draw_number(canvas, text: str) -> None:
    x = (WIDTH - sum(GLYPH_WIDTHS[c] for c in text)) // 2
    top = (HEIGHT - GLYPH_HEIGHT) // 2 - 4
    starts, at = {}, 0
    for c, width in GLYPH_WIDTHS.items():
        starts[c] = at
        at += width * GLYPH_HEIGHT
    for c in text:
        width = GLYPH_WIDTHS[c]
        for row in range(GLYPH_HEIGHT):
            for column in range(width):
                solid = GLYPHS[starts[c] + row * width + column]
                blend(canvas[top + row], x + column, (255, 255, 255), solid / 240)
        x += width
