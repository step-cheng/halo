from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LANTERN_GHOST_PALETTE: dict[str, RGBA] = {
    "g": (220, 230, 240, 180),  # ghost pale semi-transparent
    "d": (200, 210, 220, 160),  # darker ghost
    "i": (120, 110, 100, 255),  # iron lantern
    "f": (80, 180, 255, 255),  # blue flame
    "b": (60, 140, 210, 255),  # flame inner
}

GHOST_FIRE_PALETTE: dict[str, RGBA] = {
    "b": (80, 180, 255, 255),
    "l": (140, 220, 255, 255),
    "o": (200, 240, 255, 180),
}

LANTERN_GHOST_GRID: Grid = (
    ".......................",
    ".......................",
    "...........g...........",
    "..........ggg..........",
    ".........ggggg.........",
    "........ggggggg........",
    ".......ggggggggg.......",
    "......ggggggggggg......",
    ".....ggggggggggggg.....",
    "....ggggggggggggggg....",
    "...ggggggggggggggggg...",
    "..ggggggggggggggggggg..",
    ".ggggggggggggggggggggg.",
    "ggggggggggggggggggggggg",
    "ggggggggggggggggggggggg",
    "ggggggggggggggggggggggg",
    ".....iiiifiiiii........",
    ".....iiiiibiii.........",
    ".....iiiiifiiiii.......",
    ".....iiiiiiiiii........",
    ".....iiiiiiiiii........",
    "......iiiiiiii.........",
    ".......iiiiii..........",
    "........ii.............",
    ".......................",
    ".......................",
    ".......................",
)

GHOST_FIRE_GRID: Grid = (
    "...lll...",
    "..lllll..",
    ".lllllll.",
    ".lllllll.",
    "llllll...",
    ".lllllll.",
    ".lllllll.",
    "..lllll..",
    "...lll...",
)


class LanternGhostView(MonsterView):
    SPRITES = {
        "lantern_ghost": SpriteSpec((LANTERN_GHOST_GRID,), LANTERN_GHOST_PALETTE, outline=True),
    }
    ANCHOR = (11, 26)
    POOF_COLOR = (220, 230, 240)


class GhostFireView(ProjectileView):
    SPRITES = {
        "ghost_fire": SpriteSpec((GHOST_FIRE_GRID,), GHOST_FIRE_PALETTE, outline=False),
    }
    PUFF_COLOR = (120, 200, 255)
