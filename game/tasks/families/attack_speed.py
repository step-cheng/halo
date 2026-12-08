"""Attack-speed tasks: how long attacks wind up, last and recover, and how long monsters wait "
"between attacks."""

from __future__ import annotations

import random
from dataclasses import dataclass

from dungeon.config import DEFAULT_CONFIG, GameConfig
from tasks.families.base import RELATIVE_WORDS, Params, Variant, number, seconds, with_attack

FAMILY = "attack_speed"


@dataclass(frozen=True)
class _Timing:
    """One attack duration of one monster: the config field and how to name it in a request."""

    name: str
    kind: str
    field: str
    what: str  # "the wolf's wind-up (the red flash before it lunges)"
    exact_values: tuple[float, ...]
    invalidates: tuple[str, ...] = ()

    @property
    def base(self) -> float:
        return float(getattr(DEFAULT_CONFIG.monster(self.kind).attack, self.field))


# Steps through one wolf attack with exact-step counts and a tight float tolerance: a duration that
# is not a whole number of 1/60 s steps fails it, though the verifier measures the same timings
# itself.
WOLF_TIMING_TESTS = ("tests/test_wolf.py::test_state_timings",)
TIMINGS = (
    _Timing(
        "wolf_windup",
        "wolf",
        "windup",
        "the wolf's attack wind-up (how long it crouches and flashes red before it lunges)",
        (0.2, 0.25, 0.5, 0.6),
        invalidates=WOLF_TIMING_TESTS,
    ),
    _Timing(
        "wolf_recover",
        "wolf",
        "recover",
        "the wolf's recovery after a lunge (how long it stands still before it can move again)",
        (0.25, 0.3, 0.8, 1.0),
        invalidates=WOLF_TIMING_TESTS,
    ),
    _Timing(
        "wolf_cooldown",
        "wolf",
        "cooldown",
        "the wolf's attack cooldown (the wait after it recovers before it can attack again)",
        (0.6, 0.8, 1.8, 2.4),
        invalidates=WOLF_TIMING_TESTS,
    ),
    _Timing(
        "troll_draw",
        "troll",
        "draw_time",
        "the troll's bow draw (how long it draws, flashing red, before the arrow is released)",
        (0.4, 0.5, 1.0, 1.2),
    ),
)


def _timing_variant(t: _Timing) -> Variant:
    def sample(rng: random.Random) -> Params:
        if rng.random() < 0.5:
            return {"value": rng.choice(t.exact_values), "factor": None}
        factor = rng.choice(tuple(RELATIVE_WORDS))
        return {"value": round(t.base * factor, 4), "factor": factor}

    def describe(p: Params, rng: random.Random) -> str:
        if p["factor"] is None:
            return f"Make {t.what} last {seconds(p['value'])} instead of {seconds(t.base)}."
        return f"Make {t.what} {RELATIVE_WORDS[p['factor']]} (it is {seconds(t.base)} now)."

    def apply(cfg: GameConfig, p: Params) -> GameConfig:
        return with_attack(cfg, t.kind, **{t.field: p["value"]})

    return Variant(
        FAMILY,
        t.name,
        sample,
        describe,
        target=lambda p: f"{t.kind}.{t.field}",
        apply=apply,
        invalidates=t.invalidates,
    )


TROLL_COOLDOWN_FACTORS = (0.5, 0.6, 1.5)


def _sample_troll_cooldown(rng: random.Random) -> Params:
    factor = rng.choice(TROLL_COOLDOWN_FACTORS)
    lo, hi = DEFAULT_CONFIG.monster("troll").attack.cooldown  # type: ignore[union-attr]
    return {"lo": round(lo * factor, 3), "hi": round(hi * factor, 3), "factor": factor}


def _describe_troll_cooldown(p: Params, rng: random.Random) -> str:
    lo, hi = DEFAULT_CONFIG.monster("troll").attack.cooldown  # type: ignore[union-attr]
    now = f"now it waits a random time between {number(lo)} and {seconds(hi)}"
    if rng.random() < 0.5:
        return (
            f"After a troll shoots, it should wait a random time between {number(p['lo'])} and "
            f"{seconds(p['hi'])} before it can start drawing again ({now})."
        )
    more = "more" if p["factor"] < 1 else "less"
    return (
        f"Trolls should shoot {more} often: multiply both ends of the random wait after each shot "
        f"by "
        f"{p['factor']} ({now})."
    )


def _apply_troll_cooldown(cfg: GameConfig, p: Params) -> GameConfig:
    return with_attack(cfg, "troll", cooldown=(p["lo"], p["hi"]))


VARIANTS = (
    *(_timing_variant(t) for t in TIMINGS),
    Variant(
        FAMILY,
        "troll_cooldown",
        _sample_troll_cooldown,
        _describe_troll_cooldown,
        target=lambda p: "troll.cooldown",
        apply=_apply_troll_cooldown,
    ),
)
