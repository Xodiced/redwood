# SPDX-License-Identifier: BSD-2-Clause
"""?figlet: turn text into big letters, with figlet itself or ones drawn here.

Uses the real figlet if it's installed (pkg install figlet). If it isn't, or it
breaks, the letters at the bottom of this file are used instead.
"""

import logging
import re
import shutil
import unicodedata

from fastfetch import MAX_LENGTH, PATH, _run, to_message

log = logging.getLogger("redwood.figlet")

# Tried in order: the next one is only used if the text is too big for Discord.
# "figlist" on the server shows the others, such as slant, big and shadow.
FONTS = ["standard", "small"]
WIDTH = 60  # characters across before starting a new row
MAX_TEXT = 100  # characters someone can ask for

USAGE = "What should I write? Try `?figlet hello`"
TOO_LONG = "That's too big for one Discord message. Try something shorter."
UNKNOWN = "I can only write ordinary letters, numbers and punctuation that way."


async def report(text: str) -> str:
    """The text in big letters, as a Discord message."""
    text = tidy(text)
    if not text:
        return UNKNOWN
    if len(text) > MAX_TEXT:
        return TOO_LONG
    drawn = False
    if shutil.which("figlet", path=PATH):
        for font in FONTS:
            art = trim(await draw(font, text))
            if art and len(art) <= MAX_LENGTH:
                return to_message(art)
            drawn = drawn or bool(art)
    if drawn:
        return TOO_LONG
    art = trim(built_in(text))
    if not art:
        return UNKNOWN
    return to_message(art) if len(art) <= MAX_LENGTH else TOO_LONG


async def draw(font: str, text: str) -> str:
    """Ask figlet. The "--" stops text like "-f" being read as an option."""
    try:
        return await _run("figlet", "-w", str(WIDTH), "-f", font, "--", text)
    except OSError as error:
        log.warning("Could not run figlet: %s", error)
        return ""


def tidy(text: str) -> str:
    """Keep what figlet can draw: plain letters, without accents or emoji."""
    text = re.sub(r"<a?:\w+:\d+>", " ", text)  # the server's own emoji
    text = text.translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"',
                           0x2013: "-", 0x2014: "-", 0x2026: "..."})
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if " " <= c <= "~" or c.isspace())
    return " ".join(text.split())


def trim(art: str) -> str:
    """Drop the empty rows around the letters, and the spaces after them."""
    return "\n".join(line.rstrip() for line in art.split("\n")).strip("\n")


# The built-in version


def built_in(text: str) -> str:
    """The same idea as figlet, drawn in "#"s. Anything it can't draw is skipped.

    Stick to plain characters: Discord's font has no solid blocks, and the ones
    it borrows from another font are wider than a space, so nothing lines up."""
    lines, line = [], []
    for word in text.upper().split():
        letters = [LETTERS[c] for c in word if c in LETTERS]
        while letters:
            space = [SPACE] if line else []
            if across(line + space + letters) <= WIDTH:
                line += space + letters
                break
            if line:
                lines.append(line)
                line = []
                continue
            # One word that's wider than a whole row has to be split
            fits = max(n for n in range(1, len(letters) + 1) if across(letters[:n]) <= WIDTH)
            lines.append(letters[:fits])
            letters = letters[fits:]
    if line:
        lines.append(line)
    return "\n\n".join(
        "\n".join(" ".join(letter[row] for letter in line) for row in range(5)) for line in lines
    ).replace(".", " ")


def across(letters: list[list[str]]) -> int:
    return sum(len(letter[0]) + 1 for letter in letters) - 1


SPACE = [".."] * 5
# Each letter is five rows from top to bottom.
LETTERS = {
    letter: rows.split() for letter, rows in {
        "A": ".##. #..# #### #..# #..#",
        "B": "###. #..# ###. #..# ###.",
        "C": ".### #... #... #... .###",
        "D": "###. #..# #..# #..# ###.",
        "E": "#### #... ###. #... ####",
        "F": "#### #... ###. #... #...",
        "G": ".### #... #.## #..# .###",
        "H": "#..# #..# #### #..# #..#",
        "I": "### .#. .#. .#. ###",
        "J": "..## ...# ...# #..# .##.",
        "K": "#..# #.#. ##.. #.#. #..#",
        "L": "#... #... #... #... ####",
        "M": "#...# ##.## #.#.# #...# #...#",
        "N": "#...# ##..# #.#.# #..## #...#",
        "O": ".##. #..# #..# #..# .##.",
        "P": "###. #..# ###. #... #...",
        "Q": ".##.. #..#. #..#. #.##. .##.#",
        "R": "###. #..# ###. #.#. #..#",
        "S": ".### #... .##. ...# ###.",
        "T": "##### ..#.. ..#.. ..#.. ..#..",
        "U": "#..# #..# #..# #..# .##.",
        "V": "#...# #...# #...# .#.#. ..#..",
        "W": "#...# #...# #.#.# ##.## #...#",
        "X": "#...# .#.#. ..#.. .#.#. #...#",
        "Y": "#...# .#.#. ..#.. ..#.. ..#..",
        "Z": "##### ...#. ..#.. .#... #####",
        "0": ".##. #.## #### ##.# .##.",
        "1": ".#. ##. .#. .#. ###",
        "2": "###. ...# .##. #... ####",
        "3": "###. ...# .##. ...# ###.",
        "4": "#..# #..# #### ...# ...#",
        "5": "#### #... ###. ...# ###.",
        "6": ".##. #... ###. #..# .##.",
        "7": "#### ...# ..#. .#.. .#..",
        "8": ".##. #..# .##. #..# .##.",
        "9": ".##. #..# .### ...# .##.",
        "!": "# # # . #",
        "?": "###. ...# .##. .... .#..",
        ".": ". . . . #",
        ",": ".. .. .. .# #.",
        ":": ". # . # .",
        ";": ".. .# .. .# #.",
        "'": "# # . . .",
        '"': "#.# #.# ... ... ...",
        "-": "... ... ### ... ...",
        "_": "... ... ... ... ###",
        "+": "... .#. ### .#. ...",
        "=": "... ### ... ### ...",
        "*": "... #.# .#. #.# ...",
        "/": "..# ..# .#. #.. #..",
        "\\": "#.. #.. .#. ..# ..#",
        "(": ".# #. #. #. .#",
        ")": "#. .# .# .# #.",
        "<": "..# .#. #.. .#. ..#",
        ">": "#.. .#. ..# .#. #..",
        "#": ".#.#. ##### .#.#. ##### .#.#.",
        "$": ".#### #.#.. .###. ..#.# ####.",
        "%": "#...# ...#. ..#.. .#... #...#",
        "&": ".##.. #.... .#.#. #..#. .##.#",
        "@": ".###. #.### #.### #.... .###.",
    }.items()
}
