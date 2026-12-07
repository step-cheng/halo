"""Damage tasks: how many hit points a wolf bite and a troll arrow take off the hero."""

from __future__ import annotations

import random

from dungeon.config import GameConfig
from tasks.families.base import Params, Variant, with_attack

FAMILY = "damage"
DAMAGES = (2, 3)


def _sample(rng: random.Random) -> Params:
    return {"damage": rng.choice(DAMAGES)}


def _describe_bite(p: Params, rng: random.Random) -> str:
    return rng.choice(
        (
            f"Wolf bites should take {p['damage']} hit points off the hero instead of 1.",
            f"Make the wolf's bite deal {p['damage']} damage to the hero (it deals 1 now).",
        )
    )


def _describe_arrow(p: Params, rng: random.Random) -> str:
    return rng.choice(
        (
            f"Troll arrows should take {p['damage']} hit points off the hero instead of 1.",
            f"Make each troll arrow deal {p['damage']} damage when it hits the hero (it deals 1 "
            f"now).",
        )
    )


def _apply_bite(cfg: GameConfig, p: Params) -> GameConfig:
    return with_attack(cfg, "wolf", damage=p["damage"])


def _apply_arrow(cfg: GameConfig, p: Params) -> GameConfig:
    return with_attack(cfg, "troll", arrow_damage=p["damage"])


VARIANTS = (
    Variant(
        FAMILY,
        "wolf_bite",
        _sample,
        _describe_bite,
        target=lambda p: "wolf.damage",
        apply=_apply_bite,
    ),
    Variant(
        FAMILY,
        "troll_arrow",
        _sample,
        _describe_arrow,
        target=lambda p: "troll.damage",
        apply=_apply_arrow,
    ),
)
