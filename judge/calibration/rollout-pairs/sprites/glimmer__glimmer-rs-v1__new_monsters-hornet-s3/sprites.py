from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

HORNET_PALETTE: dict[str, RGBA] = {
    "y": (255, 210, 0, 255),
    "b": (40, 30, 20, 255),
    "w": (230, 240, 255, 180),
    "s": (200, 200, 210, 255),
}

HORNET_FLY: tuple[Grid, ...] = (
    (
        "..................",
        "........w.........",
        "......w...w.......",
        "....w.bbbyb.w.....",
        "...w.byyyyyyb.w...",
        "...w.byyyyyyb.w...",
        "....w.bbybyb.w....",
        "......w...w.......",
        "........w.........",
        "..................",
        "..................",
        "..................",
    ),
    (
        "..................",
        "..................",
        "......w...w.......",
        "....w.bbbyb.w.....",
        "...w.byyyyyyb.w...",
        "...w.byyyyyyb.w...",
        "....w.bbybyb.w....",
        "......w...w.......",
        "..................",
        "..................",
        "..................",
        "..................",
    ),
)


class HornetView(MonsterView):
    SPRITES = {
        "hornet_fly": SpriteSpec(HORNET_FLY, HORNET_PALETTE, outline=True),
    }
    ANCHOR = (9, 9)
    POOF_COLOR = (255, 210, 0)
