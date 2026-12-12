from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

CROSSBOWMAN_PALETTE: dict[str, RGBA] = {
    "s": (150, 150, 160, 255),  # steel helmet
    "r": (200, 50, 50, 255),  # red tabard
    "k": (220, 180, 140, 255),  # skin
    "b": (110, 80, 60, 255),  # wood
    "m": (80, 80, 90, 255),  # metal crossbow
}

BOLT_PALETTE: dict[str, RGBA] = {
    "d": (30, 30, 30, 255),  # dark shaft
    "s": (180, 180, 190, 255),  # steel tip
}

WALK_FRAMES: tuple[Grid, ...] = (
    (
        ".......",
        ".......",
        "..sss..",
        ".s.k.s.",
        ".s.k.s.",
        ".rrr...",
        ".rrr...",
        ".k.k...",
        ".k.k...",
        ".b.b...",
        ".......",
    ),
    (
        ".......",
        ".......",
        "..sss..",
        ".s.k.s.",
        ".s.k.s.",
        ".rrr...",
        ".rrr...",
        ".k.k...",
        ".k.k...",
        ".b.b...",
        ".......",
    ),
)

CROSSBOWMAN_AIM: Grid = (
    ".......",
    "..sss..",
    ".s.k.s.",
    ".s.k.s.",
    ".rrr...",
    ".rrr...",
    ".k.k...",
    ".k.k...",
    ".m.m...",
    ".......",
)

BOLT: Grid = (
    "..s..",
    ".ddd.",
    "..s..",
)


class CrossbowmanView(MonsterView):
    SPRITES = {
        "crossbowman_walk": SpriteSpec(WALK_FRAMES, CROSSBOWMAN_PALETTE, outline=True),
        "crossbowman_aim": SpriteSpec((CROSSBOWMAN_AIM,), CROSSBOWMAN_PALETTE, outline=True),
    }
    ANCHOR = (3, 7)
    POOF_COLOR = (200, 120, 120)


class CrossbowBoltView(ProjectileView):
    SPRITES = {
        "crossbow_bolt": SpriteSpec((BOLT,), BOLT_PALETTE, outline=False),
    }
    PUFF_COLOR = (80, 80, 80)
