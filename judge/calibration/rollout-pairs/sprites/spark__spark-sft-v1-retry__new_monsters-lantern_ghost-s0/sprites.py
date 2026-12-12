from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LANTERN_GHOST_PALETTE: dict[str, RGBA] = {
    "g": (210, 230, 255, 180),  # ghost pale see-through
    "e": (80, 100, 160, 255),  # eye
    "i": (90, 90, 100, 255),  # iron dark
    "b": (90, 170, 255, 255),  # blue flame outer
    "c": (150, 220, 255, 255),  # blue flame inner
}

GHOST_FIRE_PALETTE: dict[str, RGBA] = {
    "b": (70, 140, 220, 255),  # outer blue
    "c": (110, 180, 240, 255),  # mid blue
    "w": (180, 230, 255, 255),  # inner core
}

LANTERN_GHOST_FLOAT: Grid = (
    "..........................",
    "..........................",
    "...........ggggg..........",
    ".........ggggggggg........",
    "........ggggggggggg.......",
    ".......ggggggggggggg......",
    ".......ggggggggggggg......",
    "......ggggggggggggggg.....",
    "......ggggggggggggggg.....",
    "......ggggggggggggggg.....",
    ".....ggggggggggggggggg....",
    ".....ggggeggggggegiiiii...",
    ".....gggggggggggggibbbi...",
    ".....gggggggggggggibbbi...",
    "....ggggggggggggggibbbi...",
    "....ggggggggggggggiiiii...",
    "....ggggggggggggggggggg...",
    "....ggggggggggggggggggg...",
    "....ggg.ggg...ggg.ggg.....",
    "....gg...gg...gg...gg.....",
    ".....g...gg...gg...g......",
    "..........................",
    "..........................",
    "..........................",
    "..........................",
    "..........................",
    "..........................",
    "..........................",
)

GHOST_FIRE: Grid = (
    "..bbbbbbbb..",
    ".bbbbccccbb.",
    "bbcccwwcccbb",
    "bbccwwwwccbb",
    "bcccwwwwcccb",
    "bcccwwwwcccb",
    "bcccwwwwcccb",
    "bbccwwwwccbb",
    "bbcccwwcccbb",
    ".bbbbccccbb.",
    "..bbbbbbbb..",
)


class LanternGhostView(MonsterView):
    SPRITES = {
        "lantern_ghost_float": SpriteSpec((LANTERN_GHOST_FLOAT,), LANTERN_GHOST_PALETTE, outline=True),
    }
    ANCHOR = (13, 21)
    POOF_COLOR = (170, 200, 230)


class GhostFireView(ProjectileView):
    SPRITES = {
        "ghost_fire": SpriteSpec((GHOST_FIRE,), GHOST_FIRE_PALETTE, outline=False),
    }
    PUFF_COLOR = (90, 150, 220)
