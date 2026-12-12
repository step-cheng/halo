from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

GRAVEDIGGER_PALETTE: dict[str, RGBA] = {
    "c": (40, 38, 36, 255),
    "d": (60, 58, 56, 255),
    "h": (30, 28, 26, 255),
    "l": (210, 180, 140, 255),
    "s": (120, 90, 70, 255),
    "f": (180, 170, 150, 255),
}

GRAVEDIGGER_GRID: Grid = (
    "..............................",
    "..............................",
    "..............................",
    "..............................",
    ".............hhhhh............",
    "..........ccccccccccc.........",
    ".........lccccccccccc.........",
    "..........ccccccccccc.........",
    "..........ccccccccccc.........",
    "..........ccccccccccc.........",
    "..........ccccccccccc.........",
    "..........ccccccccccc.........",
    "..........ccccccccccc.........",
    "..........ccccccccccc.........",
    "..........ccccccccccc.........",
    "..........ccdddddddcc.........",
    "..........ccdddddddcc.........",
    "..........ccdddddddcc.........",
    "..........ccdddddddcc.........",
    "..........ccdddddddcc.........",
    "..........ccdddddddcc.s.......",
    "..........ccdddddddcc.s.......",
    "..........ccdddddddcc.s.......",
    "......................s.......",
    "......................s.......",
    "......................s.......",
    "..............................",
    "..............................",
    "..............................",
    "..............................",
)


class GravediggerView(MonsterView):
    SPRITES = {
        "gravedigger": SpriteSpec((GRAVEDIGGER_GRID,), GRAVEDIGGER_PALETTE, outline=True),
    }
    ANCHOR = (15, 28)
    POOF_COLOR = (70, 70, 80)
