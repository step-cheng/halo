from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SHROOM_PALETTE: dict[str, RGBA] = {
    "p": (140, 70, 170, 255),  # purple cap
    "d": (100, 50, 130, 255),  # dark purple
    "l": (180, 120, 210, 255),  # light purple
    "w": (250, 250, 245, 255),  # white spots
    "s": (110, 80, 60, 255),  # stalk
    "m": (80, 60, 45, 255),  # dark stalk
}

CLOUD_PALETTE: dict[str, RGBA] = {
    "p": (180, 110, 220, 180),
    "d": (140, 80, 190, 160),
}

SPORE_SHROOM_IDLE: Grid = (
    "....................",
    "....................",
    "........pppppp......",
    "......pppppppppp....",
    ".....pppppppppppp...",
    "....pppppppppppppp..",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "....ssssssssssss....",
    ".....ssssssssss.....",
    "......ssssssss......",
    ".......ssssss.......",
)

SPORE_SHROOM_SWOLLEN: Grid = (
    "....................",
    "....................",
    ".......pppppppp.....",
    ".....pppppppppppp...",
    "....pppppppppppppp..",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "...pppppppppppppppp.",
    "....ssssssssssss....",
    ".....ssssssssss.....",
    "......ssssssss......",
    ".......ssssss.......",
)

CLOUD: Grid = (
    "....pppp....",
    "..pppppppp..",
    ".pppppppppp.",
    "pppppppppppp",
    ".pppppppppp.",
    "..pppppppp..",
    "....pppp....",
)


class SporeShroomView(MonsterView):
    SPRITES = {
        "spore_shroom_idle": SpriteSpec((SPORE_SHROOM_IDLE,), SHROOM_PALETTE, outline=True),
        "spore_shroom_swollen": SpriteSpec((SPORE_SHROOM_SWOLLEN,), SHROOM_PALETTE, outline=True),
    }
    ANCHOR = (11, 14)
    POOF_COLOR = (180, 120, 200)


class SporeCloudView(ProjectileView):
    SPRITES = {
        "spore_cloud": SpriteSpec((CLOUD,), CLOUD_PALETTE, outline=False),
    }
    PUFF_COLOR = (170, 120, 200)
