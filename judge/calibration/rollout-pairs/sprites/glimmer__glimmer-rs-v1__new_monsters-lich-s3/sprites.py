from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LICH_PALETTE: dict[str, RGBA] = {
    "p": (110, 60, 170, 255),
    "d": (70, 40, 110, 255),
    "g": (210, 190, 90, 255),
    "b": (80, 170, 255, 255),
    "s": (180, 180, 190, 255),
    "k": (40, 40, 50, 255),
    "m": (90, 50, 140, 255),
}

SOUL_FLAME_PALETTE: dict[str, RGBA] = {
    "b": (80, 180, 255, 255),
    "l": (160, 230, 255, 200),
    "w": (240, 250, 255, 120),
}

LICH_FLOAT: tuple[Grid, ...] = (
    (
        "..........",
        "...pppp...",
        "...pppp...",
        "..gggggg..",
        "..ssssss..",
        "..bbbbbb..",
        "..kkkkkk..",
        "..........",
    ),
    (
        "..........",
        "...pppp...",
        "...pppp...",
        "..gggggg..",
        "..ssssss..",
        "..bbbbbb..",
        "..kkkkkk..",
        "..........",
    ),
)

LICH_RAISE: Grid = (
    "..........",
    "...pppp...",
    "...pppp...",
    "..gggggg..",
    "..ssssss..",
    "..bbbbbb..",
    "..kkkkkk..",
    "...mmmm...",
)

SOUL_FLAME: Grid = (
    ".l..l.",
    "lbblb.",
    "lwwwl.",
    ".lbbl.",
    "..b...",
)


class LichView(MonsterView):
    SPRITES = {
        "lich_float": SpriteSpec(LICH_FLOAT, LICH_PALETTE, outline=True),
        "lich_raise": SpriteSpec((LICH_RAISE,), LICH_PALETTE, outline=True),
    }
    ANCHOR = (5, 4)
    POOF_COLOR = (140, 100, 190)


class SoulFlameView(ProjectileView):
    SPRITES = {
        "soul_flame": SpriteSpec((SOUL_FLAME,), SOUL_FLAME_PALETTE, outline=False),
    }
    PUFF_COLOR = (120, 200, 255)
