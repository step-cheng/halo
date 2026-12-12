from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

HORNET_PALETTE: dict[str, RGBA] = {
    "y": (250, 210, 30, 255),  # yellow
    "b": (22, 22, 28, 255),  # black stripe
    "w": (190, 215, 235, 150),  # see-through wing
    "s": (70, 70, 75, 255),  # stinger
    "e": (30, 30, 35, 255),  # eye
}

HORNET_FLY: tuple[Grid, ...] = (
    (
        "..................",
        "..www.....www.....",
        ".wwwww...wwwww....",
        ".wwww...yyyyybb...",
        "..www..yyyyyybbb..",
        "..e...yyyyyybbbb..",
        "..ee..yyyyyybbbbss",
        "..e...yyyyyybbbbss",
        ".......yyyyyybbb..",
        "........yyyyybb...",
        "..................",
        "..................",
    ),
    (
        "..................",
        ".wwwww...wwwww....",
        "..www.....www.....",
        ".......yyyyybbw...",
        "......yyyyyybbbww.",
        "..e...yyyyyybbbb..",
        "..ee..yyyyyybbbbss",
        "..e...yyyyyybbbbss",
        "......yyyyyybbbww.",
        ".......yyyyybbw...",
        "..................",
        "..................",
    ),
)


class HornetView(MonsterView):
    SPRITES = {
        "hornet_fly": SpriteSpec(HORNET_FLY, HORNET_PALETTE, outline=True),
    }
    ANCHOR = (9, 10)
    POOF_COLOR = (210, 190, 50)
