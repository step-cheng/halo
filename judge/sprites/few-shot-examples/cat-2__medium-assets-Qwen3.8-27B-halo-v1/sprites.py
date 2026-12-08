from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

CAT_PALETTE: dict[str, RGBA] = {
    "o": (240, 146, 60, 255),  # orange fur
    "d": (168, 88, 32, 255),  # darker orange stripes
    "l": (250, 216, 172, 255),  # cream muzzle and belly
    "e": (110, 205, 90, 255),  # green eye
    "w": (245, 245, 240, 255),  # white paws and teeth
}

CAT_RUN: tuple[Grid, ...] = (
    (
        "................",
        ".d........o..o..",
        ".o.......odoodo.",
        ".o......ooodeoo.",
        ".oooodoodoodoood",
        "...ooodoooooolll",
        "...odoodoodoo...",
        "...ooodooooo....",
        "....oooollo.....",
        "..o..o....o.o...",
        ".w...w....w..w..",
        "................",
    ),
    (
        "................",
        ".d........o..o..",
        ".o.......odoodo.",
        ".o......ooodeoo.",
        ".oooodoodoodoood",
        "...ooodoooooolll",
        "...odoodoodoo...",
        "...ooodooooo....",
        "....oooollo.....",
        "...o..o..o.o....",
        "...w..w..w.w....",
        "................",
    ),
)

CAT_CROUCH: Grid = (
    "................",
    ".d..............",
    ".o..............",
    ".o..............",
    ".oooo......o..o.",
    "..odoooodooodooo",
    "..ooodoooooooeod",
    "..oooodoooooolll",
    "...oooollooo....",
    "..ww......ww....",
    "................",
)

CAT_POUNCE: Grid = (
    "................",
    "................",
    ".d..............",
    ".o.........o..o.",
    ".ooodooodooodooo",
    "..ooodooooooeoow",
    "..oooodoooooooo.",
    "...oooolloooooow",
    "...........ooo..",
    ".o..o....o..o.o.",
    "w...w....w....ww",
    "................",
)


class CatView(MonsterView):
    SPRITES = {
        "cat_run": SpriteSpec(CAT_RUN, CAT_PALETTE, outline=True),
        "cat_crouch": SpriteSpec((CAT_CROUCH,), CAT_PALETTE, outline=True),
        "cat_pounce": SpriteSpec((CAT_POUNCE,), CAT_PALETTE, outline=True),
    }
    ANCHOR = (8, 12)
    POOF_COLOR = (235, 180, 120)
