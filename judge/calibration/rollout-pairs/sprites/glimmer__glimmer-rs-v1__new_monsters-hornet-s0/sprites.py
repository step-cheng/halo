from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

HORNET_PALETTE: dict[str, RGBA] = {
    "y": (255, 220, 0, 255),
    "b": (20, 20, 20, 255),
    "w": (240, 240, 255, 255),
}

HORNET_RUN: tuple[Grid, ...] = (
    (
        ".......",
        "..y.y..",
        ".yybby.",
        ".ybbb.y",
        ".yybby.",
        "..y.y..",
        ".......",
    ),
    (
        ".......",
        "..y.y..",
        ".ybbby.",
        ".ybbby.",
        ".ybbby.",
        "..y.y..",
        ".......",
    ),
)


class HornetView(MonsterView):
    SPRITES = {
        "hornet_body": SpriteSpec(HORNET_RUN, HORNET_PALETTE, outline=True),
    }
    ANCHOR = (3, 3)
    POOF_COLOR = (240, 220, 100)
