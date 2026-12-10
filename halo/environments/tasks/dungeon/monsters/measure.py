"""Turns the monsters probe's raw output into summary measurements, and says when two of them count as the same."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from halo.environments.tasks.dungeon.task import Check

SECTIONS = ("spawn_hp", "speed", "hurtbox", "bite", "wolf_cycle", "troll_volleys", "wolf_hunt", "troll_spacing")


@dataclass(frozen=True)
class Rule:
    """How close two values of a key must be: within ``abs`` or within ``rel`` of the expected value, element by
    element for a list."""

    abs: float = 0.0
    rel: float = 0.0


TICK = Rule(abs=1.0)
RULES: dict[str, Rule] = {
    "wolf.hp": Rule(),
    "troll.hp": Rule(),
    "wolf.speed": Rule(rel=0.015),
    "troll.speed": Rule(rel=0.015),
    "wolf.hurtbox": Rule(abs=0.1),
    "troll.hurtbox": Rule(abs=0.1),
    "wolf.bite_reach": Rule(abs=0.1),
    "wolf.bite_span": Rule(abs=0.1),
    "wolf.windup_ticks": TICK,
    "wolf.lunge_ticks": TICK,
    "wolf.recover_ticks": TICK,
    "wolf.cooldown_ticks": TICK,
    "wolf.bite_damage": Rule(),
    "troll.draw_ticks": TICK,
    "troll.arrows_per_volley": Rule(),
    "troll.volley_offsets_deg": Rule(abs=1.0),
    "troll.burst_gap_ticks": TICK,
    # Sampled cooldowns: the shortest and longest of ~30 draws, which a correct change that draws its random
    # numbers differently moves by a few hundredths of a second.
    "troll.cooldown_s": Rule(abs=0.15),
    "troll.arrow_speed": Rule(rel=0.015),
    "troll.arrow_radius": Rule(abs=0.05),
    "troll.arrow_damage": Rule(),
    # Movement statistics: about 4.5 standard deviations of their seed-to-seed noise, so a correct change that draws
    # its random numbers differently still passes.
    "wolf.pause_fraction": Rule(abs=0.036),
    "wolf.directness": Rule(abs=0.12),
    "troll.mean_distance": Rule(abs=33.0),
    "troll.backoff_by_distance": Rule(abs=0.1),
}
MOVEMENT = {
    "wolf": ("wolf.pause_fraction", "wolf.directness"),
    "troll": ("troll.mean_distance", "troll.backoff_by_distance"),
}
RANGE_SLACK_S = 1.5 / 60.0  # a sampled cooldown can round up by a step
RANGE_COVERAGE = 0.5  # sampled cooldowns must spread over at least half the requested range


def summarize(raw: dict[str, Any]) -> dict[str, Any]:
    """Every section's keys in one dict (None where a section failed), with the raw output under ``"raw"``."""
    s: dict[str, Any] = {"raw": raw, **dict.fromkeys(RULES)}
    for name in SECTIONS:
        section = raw.get(name)
        if isinstance(section, dict) and "error" not in section:
            s.update({k: v for k, v in section.items() if k in RULES})
    return s


def _close(got: float, want: float, rule: Rule) -> bool:
    diff = abs(got - want)
    return diff <= rule.abs + 1e-9 or diff <= rule.rel * abs(want) + 1e-9


def same(key: str, got: Any, want: Any) -> bool:
    """Does measured ``got`` match ``want`` under ``key``'s rule? None matches only None."""
    if got is None or want is None:
        return got is None and want is None
    rule = RULES[key]
    if isinstance(want, list):
        return (
            isinstance(got, list)
            and len(got) == len(want)
            and all(_close(g, w, rule) for g, w in zip(got, want, strict=True))
        )
    return _close(got, want, rule)


def within_range(got: Any, lo: float, hi: float) -> bool:
    """Sampled [min, max] cooldowns drawn from [lo, hi]: inside it, and spread over enough of it."""
    if not isinstance(got, list) or len(got) != 2:
        return False
    inside = lo - RANGE_SLACK_S <= got[0] and got[1] <= hi + RANGE_SLACK_S
    return inside and (got[1] - got[0]) >= RANGE_COVERAGE * (hi - lo) - RANGE_SLACK_S


def collateral(m: dict[str, Any], base: dict[str, Any], touched: set[str]) -> list[Check]:
    """A failed check for every key the task did not ask to change that moved from the base game's."""
    return [
        Check(f"unchanged: {k}", False, base.get(k), m.get(k))
        for k in RULES
        if k not in touched and not same(k, m.get(k), base.get(k))
    ]
