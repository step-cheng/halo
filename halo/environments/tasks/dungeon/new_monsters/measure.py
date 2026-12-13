"""Turns the new-monsters probe's raw output into summary measurements: the hero, the room and the starting spawns,
which must not move, and the new monsters' own measurements, which the family's checks judge."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from halo.environments.tasks.dungeon.task import Check

SECTIONS = ("hero", "room", "spawns")
TICK_S = 1 / 60


@dataclass(frozen=True)
class Rule:
    """How close two values of a key must be: within ``abs`` or within ``rel`` of the expected value, element by
    element for lists and dicts."""

    abs: float = 0.0
    rel: float = 0.0


RULES: dict[str, Rule] = {
    "hero.hp": Rule(),
    "hero.speed": Rule(rel=0.015),
    "hero.hurtbox": Rule(abs=0.1),
    "hero.iframes": Rule(abs=1.5 * TICK_S),
    "hero.roll_ticks": Rule(abs=1.0),
    "room.floor": Rule(abs=0.01),
    "room.walls": Rule(abs=0.01),
    "room.pillars": Rule(abs=0.01),
    "room.hero_spawn": Rule(abs=0.01),
    "spawns.shipped": Rule(),  # 3 wolves and 3 trolls on every seed
}


def summarize(raw: dict[str, Any]) -> dict[str, Any]:
    """Every guarded key (None where its section failed), the ``new`` section as measured, and the raw output."""
    s: dict[str, Any] = {"raw": raw, **dict.fromkeys(RULES)}
    for name in SECTIONS:
        section = raw.get(name)
        if isinstance(section, dict) and "error" not in section:
            s.update({k: v for k, v in section.items() if k in RULES})
    new = raw.get("new")
    s["new"] = new if isinstance(new, dict) and "error" not in new else None
    spawns = raw.get("spawns")
    s["spawns.all"] = spawns.get("spawns.all") if isinstance(spawns, dict) else None
    return s


def sprites(raw: dict[str, Any]) -> dict[str, Any] | None:
    """The new monster's sprite rows, when the game has exactly one new monster kind and the probe read them."""
    new = raw.get("new")
    kinds = new.get("kinds") if isinstance(new, dict) else None
    if not isinstance(kinds, list) or len(kinds) != 1:
        return None
    rows = ((new.get("monsters") or {}).get(kinds[0]) or {}).get("sprites")
    return {"subject": "monster", "rows": rows} if isinstance(rows, list) else None


def close(got: Any, want: Any, rule: Rule) -> bool:
    """``got`` matches ``want`` under ``rule``, recursing into lists and dicts. None matches only None."""
    if got is None or want is None:
        return got is None and want is None
    if isinstance(want, dict):
        return isinstance(got, dict) and got.keys() == want.keys() and all(close(got[k], want[k], rule) for k in want)
    if isinstance(want, list):
        return (
            isinstance(got, list)
            and len(got) == len(want)
            and all(close(g, w, rule) for g, w in zip(got, want, strict=True))
        )
    if not isinstance(got, int | float) or not isinstance(want, int | float):
        return got == want
    diff = abs(got - want)
    return diff <= rule.abs + 1e-9 or diff <= rule.rel * abs(want) + 1e-9


def collateral(m: dict[str, Any], base: dict[str, Any], touched: set[str]) -> list[Check]:
    """A failed check for every guarded key the task did not ask to change that moved from the base game's."""
    return [
        Check(f"unchanged: {k}", False, base.get(k), m.get(k))
        for k, rule in RULES.items()
        if k not in touched and not close(m.get(k), base.get(k), rule)
    ]
