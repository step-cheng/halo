from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

MUMMY_CAT_PALETTE: dict[str, RGBA] = {
    "w": (238, 228, 196, 255),  # bandage light (off-white)
    "b": (210, 198, 160, 255),  # bandage mid
    "d": (176, 166, 128, 255),  # bandage shadow / loose ends
    "y": (255, 236, 64, 255),  # glowing eye (yellow)
    "k": (38, 34, 28, 255),  # nose
    "p": (200, 150, 150, 255),  # inner ear
}

MUMMY_CAT_SCRATCH_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),
    "p": (230, 230, 230, 255),
}

MUMMY_CAT_WALK: tuple[Grid, ...] = (
    (
        "................",
        "......w.w.......",
        ".....wwww.......",
        ".....wywwyw.....",
        "....wwwwwwww....",
        "...wwwwwwwwww...",
        "...wwwwwdwwww...",
        "...wwwwwwdwbb...",
        "....wwwwwwbbd...",
        ".....wwwwb......",
        "....w...w.......",
        "....w...w.......",
        "...ww..ww.......",
        "................",
    ),
    (
        "................",
        "......w.w.......",
        ".....wwww.......",
        ".....wywwyw.....",
        "....wwwwwwww....",
        "...wwwwwwwwww...",
        "...wwwwwdwwww...",
        "...wwwwwwdwbb...",
        "....wwwwwwbbd...",
        ".....wwwwb......",
        ".....w...w......",
        ".....w...w......",
        "....ww..ww......",
        "................",
    ),
)

_MUMMY_CAT_CROUCH: Grid = (
    "................",
    "................",
    "......w.w.......",
    ".....wwww.......",
    ".....wywwyw.....",
    "....wwwwwwww....",
    "...wwwwwwwwww...",
    "...wwwwwwdwbbd..",
    "....wwwwwwbb....",
    ".....wwwwb......",
    "...www..ww......",
    "................",
    "................",
    "................",
)

MUMMY_CAT_SCRATCH: Grid = (
    "................",
    "......w.w.......",
    ".....wwww.......",
    ".....wywwyw.....",
    "....wwwwwwww....",
    "...wwwwwwwwww...",
    "...wwwwwwwwwww..",
    "...wwwwwwdwbbw..",
    "....wwwwwwbb....",
    ".....wwwwb......",
    "....w...w.......",
    "....w...w.......",
    "...ww..ww.......",
    "................",
)

MUMMY_CAT_SCRATCH_ARC: Grid = (
    "w..w",
    ".ww.",
    ".ww.",
    "w..w",
    "w..w",
    ".ww.",
    ".ww.",
    "w..w",
)


class MummyCatView(MonsterView):
    SPRITES = {
        "mummy_cat_walk": SpriteSpec(MUMMY_CAT_WALK, MUMMY_CAT_PALETTE, outline=True),
        "mummy_cat_crouch": SpriteSpec((_MUMMY_CAT_CROUCH,), MUMMY_CAT_PALETTE, outline=True),
        "mummy_cat_scratch": SpriteSpec((MUMMY_CAT_SCRATCH,), MUMMY_CAT_PALETTE, outline=True),
        "mummy_cat_scratch_arc": SpriteSpec((MUMMY_CAT_SCRATCH_ARC,), MUMMY_CAT_SCRATCH_PALETTE, outline=False),
    }
    ANCHOR = (8, 13)
    POOF_COLOR = (214, 204, 172)
