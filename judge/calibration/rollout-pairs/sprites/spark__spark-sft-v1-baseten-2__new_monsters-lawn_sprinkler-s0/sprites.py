from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LAWN_SPRINKLER_PALETTE: dict[str, RGBA] = {
    "s": (118, 112, 108, 255),  # spike dark metal
    "m": (176, 180, 186, 255),  # sprinkler metal light
    "d": (122, 124, 132, 255),  # metal dark/shadow
    "c": (90, 94, 100, 255),  # centre screw (unused spare)
}

WATER_JET_PALETTE: dict[str, RGBA] = {
    "b": (90, 180, 255, 255),  # water blue
    "l": (150, 220, 255, 255),  # light highlight
    "w": (255, 255, 255, 255),  # centre white
}

LAWN_SPRINKLER: Grid = (
    "...............",
    "...............",
    ".....mmmmm.....",
    "....mmmmmmm....",
    "....mddmddm....",
    "....mmmmmmm....",
    ".....mmsmm.....",
    "......sss......",
    "......sss......",
    "......sss......",
    "......sss......",
    "......sss......",
    "......sss......",
    "......sss......",
    "......sss......",
    ".....sssss.....",
    "......sss......",
    "...............",
)

WATER_JET: Grid = (
    "..b..",
    ".bwb.",
    "bwwwb",
    ".bwb.",
    "..b..",
)


class LawnSprinklerView(MonsterView):
    SPRITES = {
        "lawn_sprinkler": SpriteSpec((LAWN_SPRINKLER,), LAWN_SPRINKLER_PALETTE, outline=True),
    }
    ANCHOR = (7, 17)
    POOF_COLOR = (160, 170, 180)


class WaterJetView(ProjectileView):
    SPRITES = {
        "water_jet": SpriteSpec((WATER_JET,), WATER_JET_PALETTE, outline=False),
    }
    PUFF_COLOR = (120, 180, 230)
