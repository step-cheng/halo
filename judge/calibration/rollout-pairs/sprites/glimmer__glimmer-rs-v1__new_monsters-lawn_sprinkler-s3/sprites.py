from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SPRINKLER_PALETTE: dict[str, RGBA] = {
    "m": (160, 160, 170, 255),
    "d": (110, 110, 120, 255),
    "s": (90, 90, 100, 255),
}

WATER_PALETTE: dict[str, RGBA] = {
    "b": (80, 150, 220, 255),
    "l": (120, 200, 255, 255),
}

SPRINKLER_GRID: Grid = (
    ".....m.....",
    "....mmm....",
    "...m.d.m...",
    "...mdmdm...",
    "....mmmmm..",
    "....m...m..",
    "....m...m..",
    "....m...m..",
    "....m...m..",
    ".....m.....",
    ".....s.....",
    ".....s.....",
    ".....s.....",
    ".....s.....",
    ".....s.....",
    ".....s.....",
    ".....s.....",
)

WATER_GRID: Grid = (
    "..b..",
    ".bbb.",
    "bbbbb",
    ".bbb.",
    "..b..",
)


class SprinklerView(MonsterView):
    SPRITES = {
        "sprinkler": SpriteSpec((SPRINKLER_GRID,), SPRINKLER_PALETTE, outline=True),
    }
    ANCHOR = (5, 16)
    POOF_COLOR = (180, 180, 190)


class WaterJetView(ProjectileView):
    SPRITES = {
        "water_jet": SpriteSpec((WATER_GRID,), WATER_PALETTE, outline=False),
    }
    PUFF_COLOR = (120, 180, 240)
