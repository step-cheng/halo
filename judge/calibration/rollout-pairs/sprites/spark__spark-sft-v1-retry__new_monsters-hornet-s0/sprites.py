from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

HORNET_PALETTE: dict[str, RGBA] = {
    "y": (255, 220, 30, 255),  # yellow
    "k": (24, 24, 24, 255),  # black stripe
    "w": (200, 230, 255, 90),  # see-through wing
    "s": (80, 40, 10, 255),  # stinger
    "e": (255, 255, 255, 255),  # eye highlight
}

_HORNET_BASE: tuple[Grid, ...] = (
    (
        "..................",
        ".......wwww.......",
        "......wwwwww......",
        ".....wwwwwwww.....",
        "....e.yykykyk.s...",
        "....e.yykykykss...",
        ".....wwwwwwww.....",
        "......wwwwww......",
        ".......wwww.......",
        "..................",
    ),
    (
        "..................",
        ".......wwww.......",
        "......w....w......",
        ".....w......w.....",
        "....e.yykykyk.s...",
        "....e.yykykykss...",
        ".....w......w.....",
        "......w....w......",
        ".......wwww.......",
        "..................",
    ),
)

_HORNET_STING_GRID: Grid = (
    "..................",
    ".......wwww.......",
    "......wwwwww......",
    ".....wwwwwwww.....",
    "....e.yykykyk..s..",
    "....e.yykykyksss..",
    ".....wwwwwwww.....",
    "......wwwwww......",
    ".......wwww.......",
    "..................",
)


class HornetView(MonsterView):
    SPRITES = {
        "hornet_fly": SpriteSpec(_HORNET_BASE, HORNET_PALETTE, outline=True),
        "hornet_sting": SpriteSpec((_HORNET_STING_GRID,), HORNET_PALETTE, outline=True),
    }
    ANCHOR = (9, 9)
    POOF_COLOR = (220, 210, 60)
