from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

MECH_PALETTE: dict[str, RGBA] = {
    "s": (120, 130, 140, 255),
    "c": (180, 185, 195, 255),
    "v": (220, 40, 40, 255),
    "y": (240, 220, 60, 255),
    "b": (40, 40, 40, 255),
    "p": (100, 100, 110, 255),
}

CANNON_PALETTE: dict[str, RGBA] = {
    "g": (170, 170, 180, 255),
    "d": (120, 120, 130, 255),
}

MECH_WALKER_WALK: tuple[Grid, ...] = (
    (
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
    ),
    (
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........ssssssss........",
        "........................",
        "........................",
        "........................",
        "........................",
    ),
)

MECH_WALKER_BRACED: Grid = (
    "........................",
    "........................",
    "........................",
    "........................",
    "........ssssssss........",
    "........ssssssss........",
    "........ssssssss........",
    "........ssssssss........",
    "........ssssssss........",
    "........ssssssss........",
    "........ssssssss........",
    "........ssssssss........",
    "........ssssssss........",
    "........ssssssss........",
    "........ssssssss........",
    "........ssssssss........",
    "........................",
    "........................",
    "........................",
    "........................",
)

CANNON_SHELL: Grid = (
    "............",
    "....gggg....",
    "...gggggg...",
    "..gggggggg..",
    "..gggggggg..",
    "...gggggg...",
    "....gggg....",
    "............",
)


class MechWalkerView(MonsterView):
    SPRITES = {
        "mech_walker_walk": SpriteSpec(MECH_WALKER_WALK, MECH_PALETTE, outline=True),
        "mech_walker_braced": SpriteSpec((MECH_WALKER_BRACED,), MECH_PALETTE, outline=True),
    }
    ANCHOR = (12, 18)
    POOF_COLOR = (140, 150, 160)


class CannonShellView(ProjectileView):
    SPRITES = {
        "cannon_shell": SpriteSpec((CANNON_SHELL,), CANNON_PALETTE, outline=False),
    }
    PUFF_COLOR = (180, 180, 190)
