"""Projectile tasks: trolls fire fans or bursts of arrows (code changes), and arrow speed (a "
"config change)."""

from __future__ import annotations

import random
from typing import Any

from dungeon.config import DEFAULT_CONFIG, GameConfig
from tasks.families.base import Params, Variant, number, seconds, with_attack

FAMILY = "projectiles"
SPREAD_COUNTS = (3, 5)
SPREAD_ANGLES = (20.0, 30.0, 40.0)
BURST_COUNTS = (2, 3, 4)
BURST_INTERVALS = (0.1, 0.15, 0.2, 0.25)
# Slower than 0.75x and tests/test_troll.py's 1 s arrow-flight window no longer holds.
ARROW_SPEED_FACTORS = (0.75, 1.3, 1.5)
KEEP = (
    "Every arrow keeps today's speed, size and damage, and the draw, the red warning and the wait "
    "between "
    "shots stay the same."
)


def _sample_spread(rng: random.Random) -> Params:
    return {"count": rng.choice(SPREAD_COUNTS), "angle": rng.choice(SPREAD_ANGLES)}


def _describe_spread(p: Params, rng: random.Random) -> str:
    step = p["angle"] / (p["count"] - 1)
    return (
        f"When a troll shoots, it should fire {p['count']} arrows at once in a fan instead of one. "
        f"The middle "
        "arrow flies where the single arrow flies now, and the others spread out evenly on both "
        f"sides so the "
        f"fan covers {number(p['angle'])} degrees from the first arrow to the last ({number(step)} "
        f"degrees "
        f"between neighbouring arrows). {KEEP}"
    )


def _spread_overrides(_cfg: GameConfig, p: Params) -> dict[str, Any]:
    count, angle = p["count"], p["angle"]
    return {
        "troll.arrows_per_volley": [count, count],
        "troll.volley_offsets_deg": [-angle / 2 + i * angle / (count - 1) for i in range(count)],
        "troll.burst_gap_ticks": [0] * (count - 1),
    }


def _sample_burst(rng: random.Random) -> Params:
    return {"count": rng.choice(BURST_COUNTS), "interval": rng.choice(BURST_INTERVALS)}


def _describe_burst(p: Params, rng: random.Random) -> str:
    return (
        f"When a troll shoots, it should fire a burst of {p['count']} arrows one after another, "
        f"{seconds(p['interval'])} apart, instead of a single arrow. Each arrow is aimed at the "
        f"hero at the "
        "moment it is released, the way the single arrow is aimed now. The troll stays where it is "
        "until the "
        "last arrow of the burst is away, and its usual wait before it can draw again starts after "
        "that last "
        f"arrow. {KEEP}"
    )


def _burst_overrides(cfg: GameConfig, p: Params) -> dict[str, Any]:
    count = p["count"]
    return {
        "troll.arrows_per_volley": [count, count],
        "troll.volley_offsets_deg": [0.0] * count,
        "troll.burst_gap_ticks": [round(p["interval"] / cfg.sim.dt)] * (count - 1),
    }


def _sample_arrow_speed(rng: random.Random) -> Params:
    factor = rng.choice(ARROW_SPEED_FACTORS)
    base = DEFAULT_CONFIG.monster("troll").attack.arrow_speed  # type: ignore[union-attr]
    return {"speed": round(base * factor, 2), "factor": factor, "relative": rng.random() < 0.5}


def _describe_arrow_speed(p: Params, rng: random.Random) -> str:
    base = DEFAULT_CONFIG.monster("troll").attack.arrow_speed  # type: ignore[union-attr]
    if not p["relative"]:
        return (
            f"Troll arrows should fly at {number(p['speed'])} pixels per second instead of "
            f"{number(base)}."
        )
    percent = round(abs(p["factor"] - 1) * 100)
    faster = "faster" if p["factor"] > 1 else "slower"
    return (
        f"Make troll arrows fly {percent}% {faster} than they do now ({number(base)} pixels per "
        f"second)."
    )


def _apply_arrow_speed(cfg: GameConfig, p: Params) -> GameConfig:
    return with_attack(cfg, "troll", arrow_speed=p["speed"])


VARIANTS = (
    Variant(
        FAMILY,
        "spread",
        _sample_spread,
        _describe_spread,
        target=lambda p: "troll.volley",
        overrides=_spread_overrides,
        needs_code=True,
        invalidates=("tests/test_troll.py::test_arrow_misses_hero_moving_perpendicular",),
    ),
    Variant(
        FAMILY,
        "burst",
        _sample_burst,
        _describe_burst,
        target=lambda p: "troll.volley",
        overrides=_burst_overrides,
        needs_code=True,
        invalidates=("tests/test_troll.py::test_arrow_misses_hero_moving_perpendicular",),
    ),
    Variant(
        FAMILY,
        "arrow_speed",
        _sample_arrow_speed,
        _describe_arrow_speed,
        target=lambda p: "troll.arrow_speed",
        apply=_apply_arrow_speed,
    ),
)
