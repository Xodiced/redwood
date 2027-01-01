# SPDX-License-Identifier: BSD-2-Clause
"""?alive: ping a website or address, and show what ping said.

People can type anything, so the address is looked up and checked here first,
and ping is only ever given a plain public IP address.
"""

import asyncio
import ipaddress
import logging
import re
import shutil
import signal
import socket
import sys

from fastfetch import PATH, RESET, to_message

log = logging.getLogger("redwood.alive")

COUNT = 5  # pings
COOLDOWN_MINUTES = 5  # for each person
LOOKUP_SECONDS = 5
TIMEOUT = 15  # seconds, for all the pings together

GREEN, YELLOW, RED, BLUE = "\x1b[32m", "\x1b[33m", "\x1b[31m", "\x1b[1;34m"
NAT64 = ipaddress.ip_network("64:ff9b::/96")  # IPv4 addresses dressed up as IPv6


class AliveError(Exception):
    """Something went wrong. The text is safe to show in chat."""


def tidy_host(text: str) -> str:
    """Turn what someone typed, perhaps a whole web address, into a host."""
    text = text.strip().strip("<>").strip()
    text = re.sub(r"^[a-z][a-z0-9+.\-]*://", "", text, flags=re.IGNORECASE)
    text = re.split(r"[/?#]", text, maxsplit=1)[0].rsplit("@", 1)[-1]
    if match := re.fullmatch(r"\[([0-9a-f:.]+)\](?::\d+)?", text, flags=re.IGNORECASE):
        text = match[1]  # [2606:4700::1111]:443
    elif text.count(":") == 1:
        text = re.sub(r":\d+$", "", text)
    try:
        return str(ipaddress.ip_address(text))
    except ValueError:
        pass
    text = text.rstrip(".")
    try:
        name = text.encode("idna").decode().lower()
    except UnicodeError:
        name = ""
    label = r"[a-z0-9_](?:[a-z0-9_\-]{0,61}[a-z0-9])?"
    # The last part needs a letter, which rules out odd ways to write an IP
    if len(name) > 253 or not re.fullmatch(rf"(?:{label}\.)+(?=[a-z0-9\-]*[a-z]){label}", name) or (
        re.fullmatch(r"0x[0-9a-f]*", name.rsplit(".", 1)[-1])
    ):
        raise AliveError("That's not a domain or IP address. Try `?alive example.com` or `?alive 1.1.1.1`.")
    return name


def is_public(address: str) -> bool:
    """Whether an address is out on the internet, not on the server's own network."""
    ip = ipaddress.ip_address(address)
    if ip.version == 6:
        if ip.is_site_local:  # an old kind of private address
            return False
        inside = ip.ipv4_mapped or ip.sixtofour or (ip.teredo and ip.teredo[1])
        if ip in NAT64:
            inside = ipaddress.ip_address(int(ip) & 0xFFFFFFFF)
        if inside:
            return is_public(str(inside))
    return ip.is_global and not ip.is_multicast and not ip.is_reserved


async def look_up(host: str) -> str:
    """Find a host's address, preferring IPv4, and make sure it's a public one."""
    try:
        found = await asyncio.wait_for(
            asyncio.get_running_loop().getaddrinfo(host, None, type=socket.SOCK_STREAM), LOOKUP_SECONDS
        )
    except (OSError, UnicodeError, asyncio.TimeoutError):
        raise AliveError(f"💀 I can't find `{host}`. Either it's dead or you made it up.")
    addresses = [entry[4][0] for entry in sorted(found, key=lambda entry: entry[0] != socket.AF_INET)]
    if not addresses or not all("%" not in address and is_public(address) for address in addresses):
        raise AliveError("Nice try. I only ping things on the public internet.")
    return addresses[0]


async def ping(address: str) -> str:
    """Run ping and return what it printed."""
    program = shutil.which("ping", path=PATH)
    if program is None:
        raise AliveError("The server doesn't have `ping`.")
    options = ["-n", "-c", str(COUNT)]
    if sys.platform.startswith("freebsd"):
        options += ["-t", str(TIMEOUT - 3)]  # stop by itself; means something else on Linux
    process = await asyncio.create_subprocess_exec(
        program, *options, address,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env={"PATH": PATH, "LANG": "C.UTF-8"},  # not the bot's token
    )
    talk = asyncio.create_task(process.communicate())
    try:
        try:
            out, problem = await asyncio.wait_for(asyncio.shield(talk), TIMEOUT)
        except asyncio.TimeoutError:
            process.send_signal(signal.SIGINT)  # like Ctrl+C, so it still sums up
            try:
                out, problem = await asyncio.wait_for(asyncio.shield(talk), 2)
            except asyncio.TimeoutError:
                raise AliveError("Ping got stuck. Try again later.")
    finally:
        if process.returncode is None:
            process.kill()
        await talk
    text = out.decode(errors="replace")
    if "statistics" not in text:
        log.error("ping failed: %s", problem.decode(errors="replace").strip()[:300])
        raise AliveError("Ping didn't work. The server's log says why.")
    return text


def hide_others(text: str, address: str) -> str:
    """Remove any address but the target. Ping can print the server's own, or
    those of routers near it."""
    target = ipaddress.ip_address(address)

    def check(match: re.Match) -> str:
        try:
            return match[0] if ipaddress.ip_address(match[0].rstrip(":")) == target else "[hidden]"
        except ValueError:
            return match[0]

    text = re.sub(r"(?<![\w:.])(?:[0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F.]*(?:%\w+)?:?(?![\w])", check, text)
    return re.sub(r"(?<![\w.:])\d{1,3}(?:\.\d{1,3}){3}(?![\w]|\.\d)", check, text)


def colorful(text: str, host: str, address: str) -> str:
    """Tidy ping's output, and color it by how well things went."""
    lines = [f"{BLUE}${RESET} ping -c {COUNT} {host}"]
    for line in hide_others(text, address).strip().splitlines():
        color = ""
        if reply := re.search(r"time[=<]([\d.]+) ?ms", line):
            speed = float(reply[1])
            color = GREEN if speed < 100 else YELLOW if speed < 300 else RED
        elif loss := re.search(r"([\d.]+)% packet loss", line):
            lost = float(loss[1])
            color = GREEN if lost == 0 else YELLOW if lost < 100 else RED
        elif re.search(r"unreachable|timeout|timed out|exceeded|no route", line, re.IGNORECASE):
            color = RED
        lines.append(f"{color}{line}{RESET}" if color else line)
    return "\n".join(lines)


def verdict(text: str, host: str) -> str:
    """Sum it up in a sentence."""
    loss = re.search(r"([\d.]+)% packet loss", text)
    average = re.search(r"= [\d.]+/([\d.]+)/", text)
    if loss is None:
        return ""
    if float(loss[1]) >= 100:
        return f"💀 No answer from **{host}**. It's down, or it ignores pings, which plenty of sites do."
    speed = f", answering in about {float(average[1]):.0f} ms" if average else ""
    if float(loss[1]) > 0:
        return f"🤕 **{host}** is alive but struggling: {loss[1]}% of pings got lost{speed}."
    return f"💚 **{host}** is alive{speed}."


async def report(host: str, address: str) -> str:
    """Ping an address and return a Discord message about it."""
    text = await ping(address)
    shown = host.replace("_", "\\_")
    return f"{verdict(text, shown)}\n{to_message(colorful(text, host, address))}"
