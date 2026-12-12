from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LANTERN_PALETTE: dict[str, RGBA] = {
    "g": (220, 240, 250, 150),
    "l": (110, 110, 120, 255),
    "b": (80, 180, 255, 255),
}

GHOST_FIRE_PALETTE: dict[str, RGBA] = {
    "b": (80, 180, 255, 255),
}

LANTERN_GHOST_GRID: Grid = (
    "...............",
    ".......g.......",
    "......ggg......",
    ".....ggggg.....",
    ".....ggggg.....",
    "....ggggggg....",
    "....ggggggg....",
    "....ggggggg....",
    ".....ggggg.....",
    ".....ggggg.....",
    "......ggg......",
    ".......g.......",
    ".......l.......",
    "......lll......",
    "......b.b......",
)

GHOST_FIRE_GRID: Grid = (
    ".........",
    "...bbb...",
    "..bbbbb..",
    ".bbbbbbb.",
    ".bbbbbbb.",
    ".bbbbbbb.",
    "..bbbbb..",
    "...bbb...",
    ".........",
)


class LanternGhostView(MonsterView):
    SPRITES = {
        "lantern_ghost": SpriteSpec((LANTERN_GHOST_GRID,), LANTERN_PALETTE, outline=True),
    }
    ANCHOR = (7, 12)
    POOF_COLOR = (200, 230, 250)


class GhostFireView(ProjectileView):
    SPRITES = {
        "ghost_fire": SpriteSpec((GHOST_FIRE_GRID,), GHOST_FIRE_PALETTE, outline=False),
    }
    PUFF_COLOR = (100, 180, 255)
