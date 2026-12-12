from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

VAMPIRE_PALETTE: dict[str, RGBA] = {
    "k": (18, 18, 24, 255),  # black pompadour
    "s": (246, 222, 192, 255),  # pale skin
    "w": (250, 250, 255, 255),  # white disco suit
    "d": (200, 202, 214, 255),  # suit shadow
    "c": (255, 255, 255, 255),  # huge collar bright white
    "r": (190, 30, 30, 255),  # mouth red
    "t": (255, 255, 255, 255),  # fangs white
    "e": (220, 30, 40, 255),  # eyes red
    "y": (30, 30, 36, 255),  # shoes black
}

VAMP_GLIDE: tuple[Grid, ...] = (
    (
        "..............................",
        "................kkk...........",
        "..............kkkkkkk.........",
        ".............kkkkkkkkk........",
        "............kkkkkkkkkkk.......",
        "............kkkssssskkk.......",
        "............kkseessekkk.......",
        "............kksssssskkk.......",
        "............kkssrrsskkk.......",
        ".............kksttskkk........",
        "........cccc.......cccc.......",
        ".......ccccc.......ccccc......",
        "......cccccc.......cccccc.....",
        "......ccccc.........ccccc.....",
        "........wwwwwwwwwwwwww........",
        "........wddddwwwwddddw........",
        "........wddddwwwwddddw........",
        "........wwwwwwwwwwwwww........",
        ".........wwwwwwwwwwww.........",
        ".........wwwwwwwwwwww.........",
        ".........wwwwwwwwwwww.........",
        ".........wwwwwwwwwwww.........",
        ".........wwww..wwwwww.........",
        ".........wwww..wwwwww.........",
        ".........wwww..wwwwww.........",
        ".........wwww..wwwwww.........",
        "..........www..wwww...........",
        "..........www..wwww...........",
        "..........yyy..yyyy...........",
        "..............................",
    ),
    (
        "..............................",
        "................kkk...........",
        "..............kkkkkkk.........",
        ".............kkkkkkkkk........",
        "............kkkkkkkkkkk.......",
        "............kkkssssskkk.......",
        "............kkseessekkk.......",
        "............kksssssskkk.......",
        "............kkssrrsskkk.......",
        ".............kksttskkk........",
        "........cccc.......cccc.......",
        ".......ccccc.......ccccc......",
        "......cccccc.......cccccc.....",
        "......ccccc.........ccccc.....",
        "........wwwwwwwwwwwwww........",
        "........wddddwwwwddddw........",
        "........wddddwwwwddddw........",
        "........wwwwwwwwwwwwww........",
        ".........wwwwwwwwwwww.........",
        ".........wwwwwwwwwwww.........",
        ".........wwwwwwwwwwww.........",
        ".........wwwwwwwwwwww.........",
        ".........wwww..wwwwww.........",
        ".........wwww..wwwwww.........",
        "..........wwww..wwww..........",
        "..........wwww..wwww..........",
        "..........www..wwww...........",
        "..........www..wwww...........",
        "..........yyy..yyyy...........",
        "..............................",
    ),
)

_VAMP_WINDUP: Grid = (
    "..............................",
    "................kkk...........",
    "..............kkkkkkk.........",
    ".............kkkkkkkkk........",
    "............kkkkkkkkkkk.......",
    "............kkkssssskkk.......",
    "............kkseessekkk.......",
    "............kksssssskkk.......",
    "............kksssssskkk.......",
    ".............kkssskkk.........",
    "........cccc.......cccc.......",
    ".......ccccc.......ccccc......",
    "......cccccc.......cccccc.....",
    "......ccccc.........ccccc.....",
    "........wwwwwwwwwwwwww........",
    "........wddddwwwwddddw........",
    "........wddddwwwwddddw........",
    "........wwwwwwwwwwwwww........",
    ".........wwwwwwwwwwww.........",
    ".........wwwwwwwwwwww.........",
    ".........wwwwwwwwwwww.........",
    "........wwwwwwwwwwwwww........",
    ".........wwww..wwwwww.........",
    ".........wwww..wwwwww.........",
    ".........wwww..wwwwww.........",
    ".........wwww..wwwwww.........",
    "..........www..wwww...........",
    "..........yyy..yyyy...........",
    "..............................",
    "..............................",
)

_VAMP_BITE: Grid = (
    "..............................",
    "................kkk...........",
    "..............kkkkkkk.........",
    ".............kkkkkkkkk........",
    "............kkkkkkkkkkk.......",
    "............kkkssssskkk.......",
    "............kkseessekkk.......",
    "............kkssrrsskkk.......",
    "............kkstrrtskkk.......",
    ".............kksttskkk........",
    "........cccc.......cccc.......",
    ".......ccccc.......ccccc......",
    "......cccccc.......cccccc.....",
    "......ccccc.........ccccc.....",
    "........wwwwwwwwwwwwww.tt.....",
    "........wddddwwwwddddw........",
    "........wddddwwwwddddw.wwww...",
    "........wwwwwwwwwwwwwwwwww....",
    ".........wwwwwwwwwwww.........",
    ".........wwwwwwwwwwww.........",
    ".........wwwwwwwwwwww.........",
    ".........wwwwwwwwwwww.........",
    ".........wwww..wwwwww.........",
    ".........wwww..wwwwww.........",
    ".........wwww..wwwwww.........",
    ".........wwww..wwwwww.........",
    "..........www..wwww...........",
    "..........yyy..yyyy...........",
    "..............................",
    "..............................",
)


class DiscoVampireView(MonsterView):
    SPRITES = {
        "disco_vampire_glide": SpriteSpec(VAMP_GLIDE, VAMPIRE_PALETTE, outline=True),
        "disco_vampire_windup": SpriteSpec((_VAMP_WINDUP,), VAMPIRE_PALETTE, outline=True),
        "disco_vampire_bite": SpriteSpec((_VAMP_BITE,), VAMPIRE_PALETTE, outline=True),
    }
    ANCHOR = (15, 28)
    POOF_COLOR = (250, 250, 255)
