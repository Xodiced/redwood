# SPDX-License-Identifier: BSD-2-Clause
"""?fastfetch: the server's specs, from fastfetch itself or worked out here.

Uses the real fastfetch if it's installed (pkg install fastfetch). If it isn't,
or it breaks, the same sort of list is put together from FreeBSD's own tools.
"""

import asyncio
import getpass
import json
import logging
import os
import platform
import re
import shutil
import time
from itertools import zip_longest
from pathlib import Path

log = logging.getLogger("redwood.fastfetch")

# What to show, in order. Add or remove lines to taste, but remember that the
# whole channel sees it: "localip" and "publicip" are left out on purpose.
# https://github.com/fastfetch-cli/fastfetch/wiki/Support+Status has them all.
MODULES = [
    "title",
    "separator",
    "os",
    "host",
    "kernel",
    "uptime",
    "packages",
    "cpu",
    "gpu",
    "memory",
    "swap",
    {"type": "disk", "folders": "/"},
    "loadavg",
]
CONFIG = {"logo": {"type": "small"}, "modules": MODULES}

# daemon(8) starts the bot with a short PATH that misses /usr/local. The rest
# of the bot's settings, like its token, are not passed on to other programs.
PATH = "/usr/local/bin:/usr/local/sbin:/usr/bin:/bin:/usr/sbin:/sbin"
TIMEOUT = 10  # seconds
MAX_LENGTH = 1900  # Discord allows 2000 in a message

# The little logo for the built-in version.
LOGO = r"""
 /\,-'''''-,/\
 \_)       (_/
 |           |
 |           |
  ;         ;
   '-_____-'
""".strip("\n").split("\n")
RED, RESET = "\x1b[1;31m", "\x1b[0m"


async def _run(*command: str) -> str:
    """Run a program and return what it printed, or "" if it didn't work."""
    program = shutil.which(command[0], path=PATH)
    if program is None:
        return ""
    process = await asyncio.create_subprocess_exec(
        program, *command[1:],
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env={"PATH": PATH, "HOME": os.environ.get("HOME", "/"), "LANG": "C.UTF-8"},
    )
    try:
        out, problem = await asyncio.wait_for(process.communicate(), TIMEOUT)
    except asyncio.TimeoutError:
        log.warning("%s took too long", command[0])
        return ""
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    if process.returncode != 0:
        log.warning("%s failed: %s", command[0], problem.decode(errors="replace").strip()[:300])
        return ""
    return out.decode(errors="replace")


async def report(folder: Path) -> str:
    """The specs as a Discord message. `folder` is somewhere the bot can write."""
    text = ""
    if shutil.which("fastfetch", path=PATH):
        config = folder / "fastfetch.json"
        try:
            config.write_text(json.dumps(CONFIG))
            text = await _run("fastfetch", "--config", str(config), "--pipe", "false")
        except OSError as error:
            log.warning("Could not run fastfetch: %s", error)
    if not text.strip():
        text = await built_in()
    return to_message(text)


# Fitting a terminal's colors into Discord

_CODE = re.compile(r"\x1b\[([0-9;]*)m")
_OTHER_CODE = re.compile(r"\x1b\[[0-9;?]*[A-Za-ln-z]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|[\r\x07]")


def tidy(text: str) -> str:
    """Keep only the colors Discord knows, and only where they change."""
    text = _OTHER_CODE.sub("", text)
    out, bold, color, shown = [], False, None, (False, None)
    at = 0
    for match in [*_CODE.finditer(text), None]:
        piece = text[at:match.start()] if match else text[at:]
        # Nobody can see the color of a space, so don't spend characters on it.
        if piece.strip() and (bold, color) != shown:
            lead = piece[: len(piece) - len(piece.lstrip())]
            codes = ";".join(["0", *(["1"] if bold else []), *([str(color)] if color else [])])
            piece = f"{lead}\x1b[{codes}m{piece[len(lead):]}"
            shown = (bold, color)
        out.append(piece)
        if match is None:
            break
        at = match.end()
        for code in match[1].split(";"):
            number = int(code or 0)
            if number == 0:
                bold, color = False, None
            elif number == 1:
                bold = True
            elif number == 39:
                color = None
            elif 30 <= number <= 37:
                color = number
            elif 90 <= number <= 97:  # bright colors, which Discord lacks
                color = number - 60
    return "\n".join(line.rstrip() for line in "".join(out).split("\n")).strip("\n")


def to_message(text: str) -> str:
    # Three backticks in a logo would end the code block early.
    text = tidy(text.replace("`", "'"))
    if len(text) > MAX_LENGTH:
        text = _CODE.sub("", text)
    if len(text) > MAX_LENGTH:
        text = text[:MAX_LENGTH].rsplit("\n", 1)[0]
    return f"```ansi\n{text}\n```"


# The built-in version


def size(count: float) -> str:
    for unit in ("B", "KiB", "MiB", "GiB"):
        if count < 1024:
            break
        count /= 1024
    else:
        unit = "TiB"
    return f"{count:.0f} B" if unit == "B" else f"{count:.2f} {unit}"


def usage(used: float, total: float) -> str:
    return f"{size(used)} / {size(total)} ({used / total:.0%})"


def duration(seconds: float) -> str:
    minutes = int(seconds) // 60
    days, hours, minutes = minutes // 1440, minutes // 60 % 24, minutes % 60
    parts = [(days, "day"), (hours, "hour"), (minutes, "min")]
    return ", ".join(f"{n} {word}{'s' * (n != 1)}" for n, word in parts if n) or "under a minute"


async def _sysctl(*names: str) -> dict[str, str]:
    """Settings from the kernel. Any it doesn't have are left out."""
    values = await asyncio.gather(*(_run("sysctl", "-n", name) for name in names))
    return {name: value.strip() for name, value in zip(names, values) if value.strip()}


async def built_in() -> str:
    """The same sort of list as fastfetch. Anything unavailable is skipped."""
    system, version, maker, product, packages, swap, disk = await asyncio.gather(
        _sysctl(
            "hw.model", "hw.ncpu", "hw.physmem", "hw.pagesize", "kern.boottime",
            "vm.stats.vm.v_free_count", "vm.stats.vm.v_inactive_count",
            "vm.stats.vm.v_laundry_count",
        ),
        _run("freebsd-version"),
        _run("kenv", "-q", "smbios.system.maker"),
        _run("kenv", "-q", "smbios.system.product"),
        _run("pkg", "info", "-q"),
        _run("swapinfo", "-k"),
        _run("df", "-kT", "/"),
    )
    facts: list[tuple[str, str]] = []

    name = f"FreeBSD {version.strip()}" if version else platform.system()
    facts.append(("OS", f"{name} {platform.machine()}"))
    if host := f"{maker.strip()} {product.strip()}".strip():
        facts.append(("Host", host))
    facts.append(("Kernel", f"{platform.system()} {platform.release()}"))
    if boot := re.search(r"sec = (\d+)", system.get("kern.boottime", "")):
        facts.append(("Uptime", duration(time.time() - int(boot[1]))))
    if count := len(packages.split()):
        facts.append(("Packages", f"{count} (pkg)"))
    if model := system.get("hw.model"):
        facts.append(("CPU", f"{model} ({system.get('hw.ncpu') or os.cpu_count()})"))
    try:
        total = int(system["hw.physmem"])
        spare = sum(
            int(system.get(f"vm.stats.vm.v_{kind}_count", 0))
            for kind in ("free", "inactive", "laundry")
        )
        facts.append(("Memory", usage(max(total - spare * int(system["hw.pagesize"]), 0), total)))
    except (KeyError, ValueError):
        pass
    if swap:
        rows = [row.split() for row in swap.splitlines() if row.startswith("/dev/")]
        total, used = (sum(int(row[i]) * 1024 for row in rows) for i in (1, 2))
        facts.append(("Swap", usage(used, total) if total else "Disabled"))
    try:
        space = shutil.disk_usage("/")
        text = usage(space.used, space.total)
        row = disk.splitlines()[-1].split() if disk else []
        facts.append(("Disk (/)", text + (f" - {row[1]}" if len(row) > 1 else "")))
    except (OSError, ZeroDivisionError):
        pass
    facts.append(("Load Average", ", ".join(f"{load:.2f}" for load in os.getloadavg())))

    try:
        user = getpass.getuser()
    except (KeyError, OSError):
        user = "redwood"
    host = platform.node()
    right = [f"{RED}{user}{RESET}@{RED}{host}{RESET}", "-" * len(f"{user}@{host}")]
    right += [f"{RED}{label}{RESET}: {value}" for label, value in facts]
    return "\n".join(f"{RED}{art:<17}{RESET}{fact}" for art, fact in zip_longest(LOGO, right, fillvalue=""))
