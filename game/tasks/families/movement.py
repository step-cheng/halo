"""Movement tasks: move speed, and changes to the wolf's and troll's behaviour tables."""

from __future__ import annotations

import random
from dataclasses import replace

from dungeon.config import DEFAULT_CONFIG, BehaviourTable, GameConfig, IntentKind, IntentOption
from tasks.families.base import Params, Variant, number, with_monster

FAMILY = "movement"
SPEED_FACTORS = (0.6, 0.75, 1.25, 1.5)
TROLL_RANGE_SHIFTS = (-40.0, 40.0)


def _sample_speed(rng: random.Random) -> Params:
    kind = rng.choice(("wolf", "troll"))
    factor = rng.choice(SPEED_FACTORS)
    return {
        "kind": kind,
        "speed": round(DEFAULT_CONFIG.monster(kind).speed * factor, 2),
        "factor": factor,
        "relative": rng.random() < 0.5,
    }


def _describe_speed(p: Params, rng: random.Random) -> str:
    base = DEFAULT_CONFIG.monster(p["kind"]).speed
    plural = f"{p['kind']}s"
    if not p["relative"]:
        return (
            f"Set the {p['kind']}'s move speed to {number(p['speed'])} pixels per second "
            f"(it is {number(base)} now)."
        )
    percent = round(abs(p["factor"] - 1) * 100)
    faster = "faster" if p["factor"] > 1 else "slower"
    return (
        f"Make {plural} move {percent}% {faster} than they do now ({number(base)} pixels per "
        f"second)."
    )


def _apply_speed(cfg: GameConfig, p: Params) -> GameConfig:
    return with_monster(cfg, p["kind"], speed=p["speed"])


def _describe_wolf_no_pause(_p: Params, rng: random.Random) -> str:
    return rng.choice(
        (
            "Wolves should never stop to stand still while they hunt the hero: remove that choice "
            "from "
            "their movement, and keep their other movement choices in the same proportions as now.",
            "While hunting, wolves sometimes pause and stand still. Take that out so they always "
            "keep "
            "moving; the other ways they move keep the same relative odds.",
        )
    )


def _apply_wolf_no_pause(cfg: GameConfig, _p: Params) -> GameConfig:
    table = cfg.monster("wolf").behaviour
    bands = tuple(
        replace(band, options=tuple(o for o in band.options if o.kind is not IntentKind.STOP))
        for band in table.bands
    )
    return with_monster(cfg, "wolf", behaviour=BehaviourTable(bands))


def _describe_wolf_direct(_p: Params, rng: random.Random) -> str:
    return rng.choice(
        (
            "Wolves should run straight at the hero while they hunt: no zig-zagging, sidestepping, "
            "wandering or pausing. Their attack stays the same.",
            "Make wolves charge the hero in a straight line instead of weaving around, wandering "
            "off or "
            "stopping. Nothing about their bite changes.",
        )
    )


def _apply_wolf_direct(cfg: GameConfig, _p: Params) -> GameConfig:
    table = cfg.monster("wolf").behaviour
    bands = tuple(
        replace(band, options=(IntentOption(IntentKind.CHASE, 1.0, jitter_deg=0.0),))
        for band in table.bands
    )
    return with_monster(cfg, "wolf", behaviour=BehaviourTable(bands))


def _sample_troll_range(rng: random.Random) -> Params:
    return {"shift": rng.choice(TROLL_RANGE_SHIFTS)}


def _describe_troll_range(p: Params, rng: random.Random) -> str:
    bands = DEFAULT_CONFIG.monster("troll").behaviour.bands
    near, far = bands[0].max_dist, bands[1].max_dist
    new_near, new_far = near + p["shift"], far + p["shift"]
    keep = "farther from" if p["shift"] > 0 else "closer to"
    return (
        f"Trolls should keep {keep} the hero. Today a troll backs away when the hero is closer "
        f"than "
        f"{number(near)} pixels, is comfortable between {number(near)} and {number(far)} pixels, "
        f"and "
        f"drifts in from farther than {number(far)}. Move those distances to {number(new_near)} "
        f"and "
        f"{number(new_far)} pixels; how it behaves in each range stays the same."
    )


def _apply_troll_range(cfg: GameConfig, p: Params) -> GameConfig:
    table = cfg.monster("troll").behaviour
    close, preferred, far = table.bands
    shift = p["shift"]
    bands = (
        replace(close, max_dist=close.max_dist + shift),
        replace(
            preferred, min_dist=preferred.min_dist + shift, max_dist=preferred.max_dist + shift
        ),
        replace(far, min_dist=far.min_dist + shift),
    )
    return with_monster(cfg, "troll", behaviour=BehaviourTable(bands))


def _describe_troll_no_retreat(_p: Params, rng: random.Random) -> str:
    near = DEFAULT_CONFIG.monster("troll").behaviour.bands[0].max_dist
    return (
        "Trolls should stop backing away when the hero gets close. When the hero is within "
        f"{number(near)} "
        "pixels, a troll should sidestep around the hero (strafe) wherever it would have "
        "retreated, with the "
        "same odds; its other choices at that distance stay as they are."
    )


def _apply_troll_no_retreat(cfg: GameConfig, _p: Params) -> GameConfig:
    table = cfg.monster("troll").behaviour
    close = table.bands[0]
    options = tuple(
        IntentOption(IntentKind.STRAFE, o.weight, duration=o.duration)
        if o.kind is IntentKind.RETREAT
        else o
        for o in close.options
    )
    return with_monster(
        cfg, "troll", behaviour=BehaviourTable((replace(close, options=options), *table.bands[1:]))
    )


VARIANTS = (
    Variant(
        FAMILY,
        "speed",
        _sample_speed,
        _describe_speed,
        target=lambda p: f"{p['kind']}.speed",
        apply=_apply_speed,
    ),
    Variant(
        FAMILY,
        "wolf_no_pause",
        lambda _rng: {},
        _describe_wolf_no_pause,
        target=lambda p: "wolf.behaviour",
        apply=_apply_wolf_no_pause,
    ),
    Variant(
        FAMILY,
        "wolf_direct",
        lambda _rng: {},
        _describe_wolf_direct,
        target=lambda p: "wolf.behaviour",
        apply=_apply_wolf_direct,
    ),
    Variant(
        FAMILY,
        "troll_range",
        _sample_troll_range,
        _describe_troll_range,
        target=lambda p: "troll.behaviour",
        apply=_apply_troll_range,
        invalidates=("tests/test_behaviours.py::test_troll_bands",),
    ),
    Variant(
        FAMILY,
        "troll_no_retreat",
        lambda _rng: {},
        _describe_troll_no_retreat,
        target=lambda p: "troll.behaviour",
        apply=_apply_troll_no_retreat,
    ),
)
