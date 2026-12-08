from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

CAT_PALETTE: dict[str, RGBA] = {
    "o": (232, 141, 60, 255),  # orange fur
    "d": (178, 92, 34, 255),  # darker orange stripes
    "e": (96, 205, 95, 255),  # green eye
    "w": (242, 238, 230, 255),  # white paws and chest
    "t": (245, 245, 240, 255),  # teeth
}

CAT_RUN: tuple[Grid, ...] = (
    (
        ".......d....d..d.",
        ".......dd...dd.d.",
        "......oddo..ddod.",
        "......ooooo.ddo..",
        ".....odooeeoddd..",
        ".....dddddddddd..",
        "...ddddddddddddd.",
        "...dooddooddddddd",
        "...dddoodddddddod",
        "....owwwdooddodo.",
        "...owwdddoooddowd",
        "....oowdoowoodwo.",
        "...dd.......dd.d.",
        "...dd.......dd.d.",
        ".................",
    ),
    (
        ".......d....d..d.",
        ".......dd...dd.d.",
        "......oddo..ddod.",
        "......ooooo.ddo..",
        ".....odooeeoddd..",
        ".....dddddddddd..",
        "...ddddddddddddd.",
        "...dooddooddddddd",
        "...dddoodddddddod",
        "....owwwdooddodo.",
        "...owwdddoooddowd",
        "....oowdoowoodwo.",
        ".....dd....dd.d..",
        ".....dd....dd.d..",
        ".................",
    ),
)

CAT_CROUCH: Grid = (
    ".................",
    ".................",
    ".................",
    ".................",
    "......oddo..ddod.",
    "......ooooo.ddo..",
    ".....odooeeoddd..",
    ".....dddddddddd..",
    "...ddddddddddddd.",
    "...dooddooddddddd",
    "...dddoodddddddod",
    "....owwwdooddodo.",
    "...owwdddoooddowd",
    "....oowdoowoodwo.",
    ".................",
    ".................",
    ".................",
    ".................",
    ".................",
    ".................",
)

CAT_POUNCE: Grid = (
    ".................",
    ".................",
    ".................",
    ".................",
    ".................",
    ".......d....d..d.",
    ".......dd...dd.d.",
    "......oddo..ddod.",
    "......ooooo.ddo..",
    ".....odooeeodddd.",
    ".....dddddddddd.t",
    "...dddooddddddd.t",
    "..dd....dddoowwo.",
    "......dd....oooo.",
    ".................",
    ".................",
    ".................",
    ".................",
    ".................",
    ".................",
)


class CatView(MonsterView):
    SPRITES = {
        "cat_run": SpriteSpec(CAT_RUN, CAT_PALETTE, outline=True),
        "cat_crouch": SpriteSpec((CAT_CROUCH,), CAT_PALETTE, outline=True),
        "cat_pounce": SpriteSpec((CAT_POUNCE,), CAT_PALETTE, outline=True),
    }
    ANCHOR = (6, 13)
    POOF_COLOR = (235, 175, 115)
