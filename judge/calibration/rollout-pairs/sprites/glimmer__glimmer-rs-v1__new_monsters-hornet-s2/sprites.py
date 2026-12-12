from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

HORNET_PALETTE: dict[str, RGBA] = {
    "y": (255, 220, 0, 255),
    "b": (20, 20, 20, 255),
    "w": (230, 240, 255, 180),  # semi-transparent wing
    "e": (0, 0, 0, 255),
}

HORNET_FLY: tuple[Grid, ...] = (
    (
        "................",
        ".......y........",
        ".....ybyy.......",
        "....ybbbyb......",
        "....ybbbyb......",
        ".....ybyy.......",
        ".......y........",
        "......w.w.......",
        "......w.w.......",
        "................",
        "................",
        "................",
        "................",
        "................",
    ),
    (
        "................",
        ".......y........",
        ".....ybyy.......",
        "....ybbbyb......",
        "....ybbbyb......",
        ".....ybyy.......",
        ".......y........",
        ".....w..w.......",
        ".....w..w.......",
        "................",
        "................",
        "................",
        "................",
        "................",
    ),
)


class HornetView(MonsterView):
    SPRITES = {
        "hornet_fly": SpriteSpec(HORNET_FLY, HORNET_PALETTE, outline=True),
    }
    ANCHOR = (8, 7)
    POOF_COLOR = (240, 220, 120)
