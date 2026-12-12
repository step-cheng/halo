from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LANTERN_GHOST_PALETTE: dict[str, RGBA] = {
    "g": (220, 240, 250, 180),  # pale ghost
    "d": (180, 210, 230, 180),  # darker ghost
    "i": (100, 100, 110, 255),  # iron lantern
    "b": (80, 180, 255, 255),  # blue flame
}

GHOST_FIRE_PALETTE: dict[str, RGBA] = {
    "b": (90, 200, 255, 255),
    "f": (150, 230, 255, 220),
}

_LANTERN_GHOST: Grid = (
    "....................",
    "........gggggg......",
    "......gggggggggg....",
    ".....gggggggggggg...",
    "....gggggggggggggg..",
    "....gggggggggggggg..",
    "...gggggggggggggggg.",
    "...gggggggggggggggg.",
    "...ggggiiiggggggg...",
    "...ggggiibiiggggg...",
    "...ggggiibbiiggg....",
    "...ggggiiiggggggg...",
    "...gggggggggggggg...",
    "...gggggggggggggg...",
    "....gggggggggggg....",
    ".....gggggggggg.....",
    ".......gggggg.......",
    "....................",
)

GHOST_FIRE: Grid = (
    ".....f.....",
    "...fffff...",
    "..ffffff...",
    ".fffffff...",
    ".fffffff...",
    "ffffffffff.",
    ".fffffff...",
    ".fffffff...",
    "..ffffff...",
    "...fffff...",
    ".....f.....",
)


class LanternGhostView(MonsterView):
    SPRITES = {
        "lantern_ghost": SpriteSpec((_LANTERN_GHOST,), LANTERN_GHOST_PALETTE, outline=True),
    }
    ANCHOR = (10, 16)
    POOF_COLOR = (200, 220, 255)


class GhostFireView(ProjectileView):
    SPRITES = {
        "ghost_fire": SpriteSpec((GHOST_FIRE,), GHOST_FIRE_PALETTE, outline=False),
    }
    PUFF_COLOR = (120, 200, 255)
