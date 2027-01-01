# SPDX-License-Identifier: BSD-2-Clause
"""The dice and the storytelling for ?pvp.

Everyone has identical stats, so every fight between equal teams is a fair coin
toss.
Classes and weapons are only for show: add your own to the lists. In the attack
lines, {a} is the attacker, {b} the defender and {weapon} the attacker's weapon.
"""

import random
import re
from collections.abc import Iterator

MAX_HP = 30
ARMOR = 13  # an attack hits if d20 + ATTACK_BONUS is at least this
ATTACK_BONUS = 4
DAMAGE_DIE = 8
DAMAGE_BONUS = 3

FLAGS = ["🔴", "🔵"]  # one for each team

CLASSES = [
    "Barbarian", "Bard", "Rogue", "Wizard", "Paladin", "Druid", "Warlock",
    "Goblin Accountant", "Retired Necromancer", "Unpaid Intern", "Cheese Monk",
    "Level 1 Peasant",
]
WEAPONS = [
    "a rusty trombone", "a frozen salmon", "a cursed spreadsheet",
    "a +1 folding chair", "a very angry goose", "a stale baguette",
    "an enchanted plunger", "a bag of loose d4s", "a haunted spatula",
    "a foam sword with nails of regret", "a strongly worded scroll",
    "an ancient garden gnome",
]
HITS = [
    "{a} smacks {b} with {weapon}",
    "{a} catches {b} off guard with {weapon}",
    "{a} swings {weapon} straight into {b}",
    "{b} blocks {weapon} with their face, courtesy of {a}",
]
MISSES = [
    "{a} swings {weapon} and hits only air",
    "{b} sidesteps {weapon} like it's nothing",
    "{a} pauses for a cool pose and misses completely",
    "{a} hurls an insult instead. It's not very effective",
]
FUMBLES = [
    "{a} trips over {weapon}",
    "{a} forgets which end of {weapon} to hold",
    "{a} bonks themselves with {weapon}",
]


class Fighter:
    def __init__(self, name: str, role: str, weapon: str):
        self.name = f"**{name}**"
        self.role = role
        self.weapon = weapon
        self.hp = MAX_HP

    def status(self) -> str:
        filled = -(-self.hp * 10 // MAX_HP)  # rounded up, so 1 HP still shows
        color = "🟩" if self.hp > MAX_HP / 2 else "🟨" if self.hp > MAX_HP / 4 else "🟥"
        bar = color * filled + "⬛" * (10 - filled)
        return f"{'❤️' if self.hp else '💀'} {self.name}\n{bar} {self.hp}/{MAX_HP}"


def roll(sides: int, count: int = 1) -> int:
    return sum(random.randint(1, sides) for _ in range(count))


def attack(a: Fighter, b: Fighter) -> str:
    """Make one attack and describe it."""
    d20 = roll(20)
    if d20 == 1:
        victim, damage = a, roll(4)
        lines, ending = FUMBLES, f"and takes **{damage}**. Critical fail!"
    elif d20 == 20:
        victim, damage = b, roll(DAMAGE_DIE, 2) + DAMAGE_BONUS
        lines, ending = HITS, f"for **{damage}**. 💥 **CRITICAL HIT!**"
    elif d20 + ATTACK_BONUS >= ARMOR:
        victim, damage = b, roll(DAMAGE_DIE) + DAMAGE_BONUS
        lines, ending = HITS, f"for **{damage}**."
    else:
        victim, damage = b, 0
        lines, ending = MISSES, ""
    victim.hp = max(0, victim.hp - damage)
    # One pass over the template, so odd display names can't break it.
    words = {"a": a.name, "b": b.name, "weapon": a.weapon}
    line = re.sub(r"\{(a|b|weapon)\}", lambda m: words[m[1]], random.choice(lines))
    return f"🎲 `{d20:>2}` {line} {ending}".rstrip() + ("" if ending else ".")


def fight(team_one: list[str], team_two: list[str]) -> Iterator[str]:
    """Yield the message to show at each stage of a fight, ending with the
    result. Each team is one or more names."""
    size = len(team_one) + len(team_two)
    looks = zip(random.sample(CLASSES, size), random.sample(WEAPONS, size))
    teams = [[Fighter(name, *next(looks)) for name in team] for team in (team_one, team_two)]
    fighters = teams[0] + teams[1]
    title = f"⚔️ {together(teams[0])} vs {together(teams[1])}"
    duel = size == 2

    # Shuffle first, so fighters who roll the same are in a random order.
    rolls = [(roll(20), fighter) for fighter in random.sample(fighters, size)]
    rolls.sort(key=lambda pair: -pair[0])
    order = [fighter for _, fighter in rolls]
    lines = [title, ""]
    for flag, team in zip(FLAGS, teams):
        for fighter in team:
            mark = "" if duel else f"{flag} "
            lines.append(f"{mark}{fighter.name} the {fighter.role}, wielding {fighter.weapon}")
    lines.append("\n🎲 Initiative: " + ", ".join(f"{f.name} {number}" for number, f in rolls))
    lines.append(f"{order[0].name} goes first!")
    yield "\n".join(lines)

    number = 0
    while all(any(f.hp for f in team) for team in teams):
        number += 1
        events = []
        for fighter in order:
            rivals = [f for f in teams[fighter in teams[0]] if f.hp]
            if not fighter.hp or not rivals:
                continue
            rival = random.choice(rivals)
            event = attack(fighter, rival)
            fallen = next((f for f in (fighter, rival) if not f.hp), None)
            if fallen and not duel:
                event += f" 💀 {fallen.name} is down!"
            events.append(event)
        page = [title, f"-# Round {number}", *events, ""]
        for flag, team in zip(FLAGS, teams):
            if not duel:
                page.append(f"{flag} **Team {teams.index(team) + 1}**")
            page += [fighter.status() for fighter in team]
        alive = [team for team in teams if any(f.hp for f in team)]
        if len(alive) == 1:
            winners = alive[0]
            losers = teams[winners is teams[0]]
            if duel:
                page.append(f"\n💀 {losers[0].name} is dead. 🏆 {winners[0].name} wins!")
            else:
                page.append(
                    f"\n💀 Team {teams.index(losers) + 1} is wiped out. "
                    f"🏆 {together(winners)} win!"
                )
        yield "\n".join(page)


def together(team: list[Fighter]) -> str:
    return " & ".join(fighter.name for fighter in team)
