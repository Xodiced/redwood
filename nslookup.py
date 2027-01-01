# SPDX-License-Identifier: BSD-2-Clause
"""?nslookup: a domain's IP addresses, or the domain an IP address belongs to.

Asks the server's own DNS settings, so it needs no key and no extra program.
What people type is checked the same way as for ?alive.
"""

import asyncio
import ipaddress
import logging
import re
import socket

from alive import BLUE, GREEN, LOOKUP_SECONDS, RESET, AliveError, is_public, tidy_host
from fastfetch import to_message

log = logging.getLogger("redwood.nslookup")

MOST = 10  # addresses to show for one domain
NOT_THERE = {socket.EAI_NONAME, getattr(socket, "EAI_NODATA", socket.EAI_NONAME)}


class LookupFailed(Exception):
    """Something went wrong. The text is safe to show in chat."""


async def _ask(question, missing: str):
    """Wait for an answer from DNS. `missing` is what to say if there isn't one."""
    try:
        return await asyncio.wait_for(question, LOOKUP_SECONDS)
    except asyncio.TimeoutError:
        raise LookupFailed("DNS took too long to answer. Try again in a bit.")
    except (OSError, UnicodeError) as error:
        if isinstance(error, socket.gaierror) and error.errno not in NOT_THERE:
            log.warning("DNS lookup failed: %s", error)
            raise LookupFailed("DNS isn't answering properly right now. Try again in a bit.")
        raise LookupFailed(missing)


async def addresses_of(domain: str) -> list[str]:
    """A domain's addresses, IPv4 first."""
    # The dot on the end stops the server trying its own network's names too
    found = await _ask(
        asyncio.get_running_loop().getaddrinfo(f"{domain}.", None, type=socket.SOCK_STREAM),
        f"💀 I can't find an IP address for `{domain}`. Check the spelling.",
    )
    found = sorted(found, key=lambda entry: entry[0] != socket.AF_INET)
    addresses = list(dict.fromkeys(entry[4][0] for entry in found))
    if not addresses or not all("%" not in address and is_public(address) for address in addresses):
        raise LookupFailed("Nice try. I only look up things on the public internet.")
    return addresses


async def domain_of(address: str) -> str:
    """The domain an IP address says it belongs to."""
    if "%" in address or not is_public(address):
        raise LookupFailed("Nice try. I only look up things on the public internet.")
    name, _ = await _ask(
        asyncio.get_running_loop().getnameinfo((address, 0), socket.NI_NAMEREQD),
        f"🤷 `{address}` doesn't have a domain name attached. Plenty of addresses don't.",
    )
    # Whoever owns the address picks this name, so keep only what belongs in one
    return re.sub(r"[^\w.\-]", "", name, flags=re.ASCII).rstrip(".")[:253] or "(no name)"


async def report(text: str) -> str:
    """Look up what someone typed, and return a Discord message about it."""
    try:
        host = tidy_host(text)
    except AliveError:
        raise LookupFailed(
            "That's not a domain or IP address. Try `?nslookup example.com` or `?nslookup 1.1.1.1`."
        )
    try:
        ipaddress.ip_address(host)
    except ValueError:
        addresses = await addresses_of(host)
        many = f"{len(addresses)} IP addresses" if len(addresses) > 1 else f"`{addresses[0]}`"
        summary = f"🔎 `{host}` is at {many}."
        rows = [("Name:", host), *(("Address:", address) for address in addresses[:MOST])]
        if len(addresses) > MOST:
            rows.append(("", f"...and {len(addresses) - MOST} more"))
    else:
        name = await domain_of(host)
        summary = f"🔎 `{host}` belongs to `{name}`."
        rows = [("Address:", host), ("Name:", name)]
    lines = [f"{BLUE}${RESET} nslookup {host}"]
    lines += [f"{label:<9}{GREEN}{value}{RESET}" for label, value in rows]
    return summary + "\n" + to_message("\n".join(lines))
