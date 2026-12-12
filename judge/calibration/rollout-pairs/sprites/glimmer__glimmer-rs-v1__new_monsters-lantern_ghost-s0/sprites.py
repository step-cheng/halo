from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LANTERN_GHOST_PALETTE: dict[str, RGBA] = {
    "w": (220, 240, 250, 255),  # ghost pale
    "i": (90, 90, 100, 255),  # iron lantern
    "b": (80, 180, 255, 255),  # blue flame
}

GHOST_FIRE_PALETTE: dict[str, RGBA] = {
    "b": (80, 180, 255, 255),
}

LANTERN_GHOST_GRID: Grid = (
    ".......................",
    ".......................",
    ".......................",
    ".......................",
    ".......................",
    ".......................",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwwwwwwww.....",
    "......wwwwwbbwwwww.....",
    "......wwwwwbbwwwww.....",
    "......wwwiibbiiwww.....",
    ".........iiiiii........",
    ".........iiiiii........",
    ".........iiiiii........",
    ".........iiiiii........",
    ".......................",
    ".......................",
    ".......................",
)

GHOST_FIRE_GRID: Grid = (
    "............",
    "............",
    "............",
    ".....bb.....",
    "....bbbb....",
    "...bbbbbb...",
    "...bbbbbb...",
    "....bbbb....",
    ".....bb.....",
    "............",
    "............",
    "............",
)


class LanternGhostView(MonsterView):
    SPRITES = {
        "lantern_ghost": SpriteSpec((LANTERN_GHOST_GRID,), LANTERN_GHOST_PALETTE, outline=True),
    }
    ANCHOR = (12, 24)
    POOF_COLOR = (220, 240, 250)


class GhostFireView(ProjectileView):
    SPRITES = {
        "ghost_fire": SpriteSpec((GHOST_FIRE_GRID,), GHOST_FIRE_PALETTE, outline=False),
    }
    PUFF_COLOR = (120, 200, 255)
