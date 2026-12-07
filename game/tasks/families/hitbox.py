"""Hitbox tasks: monster hurtboxes, the wolf's bite hitbox and reach, and the size of troll "
"arrows."""

from __future__ import annotations

import random

from dungeon.config import DEFAULT_CONFIG, BoxDef, GameConfig
from tasks.families.base import Params, Variant, number, with_attack, with_monster

FAMILY = "hitbox"
HURT_SCALES = (0.5, 0.75, 1.25, 1.5, 2.0)
BITE_SIZES = ((14, 10), (12, 12), (8, 6), (16, 8), (6, 6))
BITE_REACHES = (6.0, 14.0, 16.0, 18.0)
ARROW_RADII = (1.0, 3.0, 4.0)


def _sample_hurtbox(rng: random.Random) -> Params:
    kind = rng.choice(("wolf", "troll"))
    base = DEFAULT_CONFIG.monster(kind).hurt
    axis = rng.choice(("both", "width", "height"))
    scale = rng.choice(HURT_SCALES)
    width = round(base.w * scale) if axis in ("both", "width") else round(base.w)
    height = round(base.h * scale) if axis in ("both", "height") else round(base.h)
    return {"kind": kind, "width": width, "height": height}


def _describe_hurtbox(p: Params, rng: random.Random) -> str:
    base = DEFAULT_CONFIG.monster(p["kind"]).hurt
    what = rng.choice(
        (
            f"the {p['kind']}'s hurtbox (the area your bullets can hit)",
            f"the area of the {p['kind']} that the hero's bullets can hit (its hurtbox)",
        )
    )
    return (
        f"Make {what} {p['width']} pixels wide and {p['height']} pixels tall; it is "
        f"{number(base.w)}x{number(base.h)} now. Keep its bottom edge at the {p['kind']}'s feet "
        f"and keep it "
        "centred left to right, like it is now."
    )


def _apply_hurtbox(cfg: GameConfig, p: Params) -> GameConfig:
    return with_monster(cfg, p["kind"], hurt=BoxDef(p["width"], p["height"], 0.0, -p["height"] / 2))


def _sample_bite_size(rng: random.Random) -> Params:
    width, height = rng.choice(BITE_SIZES)
    return {"width": width, "height": height}


def _describe_bite_size(p: Params, rng: random.Random) -> str:
    base = DEFAULT_CONFIG.monster("wolf").attack.bite  # type: ignore[union-attr]
    return rng.choice(
        (
            f"Change the size of the wolf's bite hitbox to {p['width']}x{p['height']} pixels (it "
            f"is "
            f"{number(base.w)}x{number(base.h)} now). Its centre stays where it is.",
            f"Wolf bites should hit a {p['width']} by {p['height']} pixel area instead of "
            f"{number(base.w)} by {number(base.h)}, centred on the same point in front of the "
            f"wolf's mouth.",
        )
    )


def _apply_bite_size(cfg: GameConfig, p: Params) -> GameConfig:
    return with_attack(cfg, "wolf", bite=BoxDef(p["width"], p["height"]))


def _sample_bite_reach(rng: random.Random) -> Params:
    return {"reach": rng.choice(BITE_REACHES)}


def _describe_bite_reach(p: Params, rng: random.Random) -> str:
    base = DEFAULT_CONFIG.monster("wolf").attack.bite_reach  # type: ignore[union-attr]
    farther = "farther" if p["reach"] > base else "less far"
    return (
        f"Wolf bites should reach {farther}: put the centre of the bite hitbox "
        f"{number(p['reach'])} pixels in "
        f"front of the wolf's mouth instead of {number(base)}. The bite's size stays the same."
    )


def _apply_bite_reach(cfg: GameConfig, p: Params) -> GameConfig:
    return with_attack(cfg, "wolf", bite_reach=p["reach"])


def _sample_arrow_radius(rng: random.Random) -> Params:
    return {"radius": rng.choice(ARROW_RADII)}


def _describe_arrow_radius(p: Params, rng: random.Random) -> str:
    base = DEFAULT_CONFIG.monster("troll").attack.arrow_radius  # type: ignore[union-attr]
    easier = "harder" if p["radius"] > base else "easier"
    return (
        f"Make troll arrows {easier} to dodge by changing their hitbox: a circle of radius "
        f"{number(p['radius'])} pixels instead of {number(base)}."
    )


def _apply_arrow_radius(cfg: GameConfig, p: Params) -> GameConfig:
    return with_attack(cfg, "troll", arrow_radius=p["radius"])


VARIANTS = (
    Variant(
        FAMILY,
        "hurtbox",
        _sample_hurtbox,
        _describe_hurtbox,
        target=lambda p: f"{p['kind']}.hurtbox",
        apply=_apply_hurtbox,
    ),
    Variant(
        FAMILY,
        "bite_size",
        _sample_bite_size,
        _describe_bite_size,
        target=lambda p: "wolf.bite_box",
        apply=_apply_bite_size,
    ),
    Variant(
        FAMILY,
        "bite_reach",
        _sample_bite_reach,
        _describe_bite_reach,
        target=lambda p: "wolf.bite_box",
        apply=_apply_bite_reach,
    ),
    Variant(
        FAMILY,
        "arrow_radius",
        _sample_arrow_radius,
        _describe_arrow_radius,
        target=lambda p: "troll.arrow",
        apply=_apply_arrow_radius,
    ),
)
