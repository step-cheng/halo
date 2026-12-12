from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

HORNET_PALETTE: dict[str, RGBA] = {
    "y": (255, 220, 0, 255),
    "b": (20, 20, 20, 255),
    "w": (200, 230, 255, 255),
    "s": (230, 230, 230, 255),
}

_HORNET_BODY: Grid = (
    "................",
    ".......ww.......",
    "......wyyw......",
    ".....byyybyb....",
    "...byyyyyybyb...",
    ".....byyybyb....",
    "......wyyw......",
    ".......ww.......",
    "........s.......",
    "........s.......",
    "................",
)


class HornetView(MonsterView):
    SPRITES = {
        "hornet": SpriteSpec((_HORNET_BODY,), HORNET_PALETTE, outline=True),
    }
    ANCHOR = (8, 8)
    POOF_COLOR = (240, 210, 80)
