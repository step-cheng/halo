from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

CAT_PALETTE: dict[str, RGBA] = {
    "o": (228, 138, 50, 255),  # orange fur
    "d": (166, 82, 26, 255),  # darker orange stripes
    "l": (246, 206, 150, 255),  # light belly
    "e": (110, 204, 84, 255),  # green eye
    "n": (236, 144, 156, 255),  # pink nose
    "w": (245, 245, 240, 255),  # white paws
    "t": (250, 250, 244, 255),  # teeth
}

CAT_RUN: tuple[Grid, ...] = (
    (
        "................",
        "...........d..d.",
        "d..........oooo.",
        "d..........ooeo.",
        ".d.........oooon",
        "..oododdoddoooo.",
        "..ooodoodoodoo..",
        "..olllllllllo...",
        "...oo.....oo....",
        "..oo.......oo...",
        ".ww.........ww..",
        "................",
    ),
    (
        "................",
        "...........d..d.",
        "d..........oooo.",
        "d..........ooeo.",
        ".d.........oooon",
        "..oododdoddoooo.",
        "..ooodoodoodoo..",
        "..olllllllllo...",
        "....oo...oo.....",
        "....oo...oo.....",
        "....ww...ww.....",
        "................",
    ),
)

CAT_CROUCH: Grid = (
    "................",
    "................",
    "................",
    "...........d..d.",
    "...........oooo.",
    "...........ooeo.",
    "...........oooon",
    "..oododdoddoooo.",
    "dooodoodoodoo...",
    ".dolllllllllo...",
    "..ww......ww....",
    "................",
)

CAT_POUNCE: Grid = (
    "................",
    "............d..d",
    "............oooo",
    "d...........ooeo",
    ".d..........ooon",
    "..oododdoddooo..",
    "..ooodoodoodoot.",
    ".ollllllllllooo.",
    "oo..........oo..",
    "w............ww.",
    "................",
    "................",
)


class CatView(MonsterView):
    SPRITES = {
        "cat_run": SpriteSpec(CAT_RUN, CAT_PALETTE, outline=True),
        "cat_crouch": SpriteSpec((CAT_CROUCH,), CAT_PALETTE, outline=True),
        "cat_pounce": SpriteSpec((CAT_POUNCE,), CAT_PALETTE, outline=True),
    }
    ANCHOR = (8, 11)
    POOF_COLOR = (236, 160, 80)
