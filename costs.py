# SPDX-License-Identifier: BSD-2-Clause
"""?costs: what the paid services have cost, from the day this was installed.

Every paid call reports here:
- Claude says how many tokens and web searches each answer used, which are
  multiplied by the prices below.
- FLUX says what each picture and video costs when it's ordered. Ones it
  refuses or fails to make are free, so those are taken off again.
- Brave's image searches are free up to a monthly allowance.

It's a close estimate, not a bill: an answer that got cut off by a timeout may
still be charged for, and tax isn't included.
"""

import json
import logging
import sys
import time
from contextvars import ContextVar
from datetime import date
from pathlib import Path

log = logging.getLogger("redwood.costs")

# Claude's prices in dollars per million tokens (in, out), as of December 2026:
# https://platform.claude.com/docs/en/about-claude/pricing
# Add a line here if you put a new model in models.py.
CLAUDE = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-6": (2, 10),
    "claude-opus-5-6": (4, 20),
    "claude-fable-5-2": (8, 40),
}
# Haiku costs more when over 100,000 tokens go in.
LONG_PROMPT = 100_000
CLAUDE_LONG = {"claude-haiku-5-5": (0.50, 2.50)}
WEB_SEARCH = 0.01  # each one Claude does for ?news
# Instructions Claude has kept from a moment ago cost this share of the usual
# price going in, and storing them costs a bit more than usual.
REUSED = {
    "claude-haiku-5-5": 0.1, "claude-sonnet-5-6": 0.05,
    "claude-opus-5-6": 0.05, "claude-fable-5-2": 0.025,
}
STORED = 1.25
# Claude refusing before it says anything is free, except for these reasons.
BILLED_REFUSALS = {"bio", "frontier_llm", "reasoning_extraction"}

BRAVE = 0.005  # each image search
BRAVE_FREE = 1000  # searches a month covered by Brave's $5 of free credit

TOP = 5  # how many commands to list

# The command being run, so each cost can be put down to it. bot.py sets it.
command: ContextVar[str] = ContextVar("command", default="chat")


class Costs:
    """The running totals. Without a file they're forgotten at a restart."""

    def __init__(self, file: Path | None = None):
        self.file = file
        self.since = date.today().isoformat()
        self.day = self.since
        # Each of these is service -> command -> [times used, dollars]
        self.today: dict[str, dict[str, list]] = {}
        self.months: dict[str, dict[str, dict[str, list]]] = {}  # "2026-12" -> the same
        self.orders: dict[str, tuple] = {}  # FLUX address -> what was added for it
        self.unpriced: set[str] = set()  # models with no price above
        if file is not None:
            self._load()

    # Adding costs. A problem here must never break the command being paid for.

    def claude(self, model: str, answer: dict) -> None:
        """Add one answer from the Claude API."""
        try:
            usage = answer.get("usage") or {}
            if answer.get("stop_reason") == "refusal" and not answer.get("content"):
                if (answer.get("stop_details") or {}).get("category") not in BILLED_REFUSALS:
                    return
            written = usage.get("cache_creation_input_tokens") or 0
            reused = usage.get("cache_read_input_tokens") or 0
            plain = usage.get("input_tokens") or 0
            prices = CLAUDE.get(model)
            if prices is None:
                self.unpriced.add(model)
                log.error("Costs: no price for %s. Add it to costs.py", model)
                prices = (0, 0)
            if plain + written + reused > LONG_PROMPT:
                prices = CLAUDE_LONG.get(model, prices)
            tokens_in = plain + written * STORED + reused * REUSED.get(model, 0.1)
            tokens_out = usage.get("output_tokens") or 0
            log.info("Tokens for %s: %d in, %d stored, %d reused, %d out",
                     command.get(), plain, written, reused, tokens_out)
            self._add(name_of(model), (tokens_in * prices[0] + tokens_out * prices[1]) / 1e6)
            searches = (usage.get("server_tool_use") or {}).get("web_search_requests") or 0
            if searches:
                self._add("Web searches", searches * WEB_SEARCH, searches)
        except Exception:
            log.exception("Costs: could not add a Claude answer")

    def flux(self, service: str, address: str, credits: object, usual: float) -> None:
        """Add a picture or video when it's ordered. `credits` is the price FLUX
        gave, at a cent each, and `usual` is the dollars to use if it didn't."""
        try:
            known = isinstance(credits, (int, float)) and not isinstance(credits, bool)
            added = self._add(service, credits / 100 if known else usual)
            self.orders[address] = added
            while len(self.orders) > 100:
                self.orders.pop(next(iter(self.orders)))
        except Exception:
            log.exception("Costs: could not add a FLUX order")

    def refund(self, address: str) -> None:
        """Take a FLUX order off again, because it wasn't made."""
        try:
            entries, dollars = self.orders.pop(address, ((), 0))
            for entry in entries:
                entry[0] -= 1
                entry[1] -= dollars
            if entries:
                self._save()
        except Exception:
            log.exception("Costs: could not take off a FLUX order")

    def brave(self) -> None:
        """Add one image search."""
        try:
            month = self.months.get(date.today().isoformat()[:7], {})
            done = sum(times for times, _ in month.get("Image searches", {}).values())
            self._add("Image searches", 0 if done < BRAVE_FREE else BRAVE)
        except Exception:
            log.exception("Costs: could not add an image search")

    def _add(self, service: str, dollars: float, times: int = 1) -> tuple:
        self._new_day()
        entries = []
        for period in (self.today, self.months.setdefault(self.day[:7], {})):
            entry = period.setdefault(service, {}).setdefault(command.get(), [0, 0.0])
            entry[0] += times
            entry[1] += dollars
            entries.append(entry)
        self._save()
        return entries, dollars

    def _new_day(self) -> None:
        today = date.today().isoformat()
        if self.day != today:
            self.day, self.today = today, {}

    # Showing them

    def report(self) -> str:
        """What ?costs says."""
        self._new_day()
        month = self.months.get(self.day[:7], {})
        services: dict[str, float] = {}
        commands: dict[str, float] = {}
        for period in self.months.values():
            for service, used in period.items():
                for name, (_, dollars) in used.items():
                    services[service] = services.get(service, 0) + dollars
                    commands[name] = commands.get(name, 0) + dollars
        since = f"<t:{int(time.mktime(date.fromisoformat(self.since).timetuple()))}:D>"
        if not services:
            return f"💸 Nothing yet. I've been keeping count since {since}."

        rows = [("", "Today", "Month", "Total")]
        for service, dollars in sorted(services.items(), key=lambda item: -item[1]):
            rows.append((service, money(spent(self.today, service)),
                         money(spent(month, service)), money(dollars)))
        total = sum(services.values())
        rows.append(("Everything", money(spent(self.today)), money(spent(month)), money(total)))
        table = [f"{name:<14}{a:>8}{b:>9}{c:>9}" for name, a, b, c in rows]
        table.insert(-1, "-" * len(table[0]))

        lines = [f"💸 **{money(total)}** since {since}", "```", *table, "```"]
        top = [item for item in sorted(commands.items(), key=lambda i: -i[1]) if item[1] > 0][:TOP]
        if top:
            lines.append("**Biggest spenders:** " + ", ".join(
                f"{'chatting' if name == 'chat' else f'`?{name}`'} {money(dollars)}"
                for name, dollars in top
            ))
        if self.unpriced:
            lines.append(f"⚠️ Too low: `costs.py` has no price for {', '.join(sorted(self.unpriced))}.")
        lines.append("-# An estimate from each service's own prices. Tax isn't included.")
        return "\n".join(lines)

    # Keeping them

    def _load(self) -> None:
        try:
            data = json.loads(self.file.read_text())
            since, day = str(data["since"]), str(data["day"])
            date.fromisoformat(since)
            today = tidy(data["today"])
            months = {str(month): tidy(used) for month, used in data["months"].items()}
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            # Keep the unreadable file, or the next save would wipe the totals.
            spare = self.file.with_name(f"{self.file.name}.broken-{int(time.time())}")
            log.error("Costs: could not read %s, moving it to %s: %s", self.file, spare, error)
            try:
                self.file.replace(spare)
            except OSError as problem:
                sys.exit(f"Could not read or move {self.file}: {problem}")
            return
        self.since, self.day, self.today, self.months = since, day, today, months

    def _save(self) -> None:
        if self.file is None:
            return
        # Write a new file and swap it in, so a crash can't leave half of one.
        temporary = self.file.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps({
                "since": self.since, "day": self.day, "today": self.today, "months": self.months,
            }))
            temporary.replace(self.file)
        except OSError as error:
            log.error("Costs: could not save %s: %s", self.file, error)


def tidy(used: dict) -> dict[str, dict[str, list]]:
    return {
        str(service): {str(name): [int(times), float(dollars)]
                       for name, (times, dollars) in commands.items()}
        for service, commands in used.items()
    }


def spent(used: dict, service: str | None = None) -> float:
    """Dollars spent on one service, or on all of them."""
    chosen = used.values() if service is None else [used.get(service, {})]
    return sum(dollars for commands in chosen for _, dollars in commands.values())


def name_of(model: str) -> str:
    """Turn "claude-sonnet-5-6" into "Claude Sonnet"."""
    return " ".join(model.split("-")[:2]).title()[:14]


def money(dollars: float) -> str:
    if 0.000001 < dollars < 0.01:
        return "<$0.01"
    return f"${max(dollars, 0):,.2f}"


# The one that everything adds to. bot.py swaps in one with a file.
tally = Costs()


def start(file: Path) -> None:
    global tally
    tally = Costs(file)
