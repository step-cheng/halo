from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

GRAVEDIGGER_PALETTE: dict[str, RGBA] = {
    "c": (48, 48, 64, 255),  # coat
    "d": (28, 28, 40, 255),  # dark coat
    "h": (20, 20, 24, 255),  # hat
    "s": (110, 80, 60, 255),  # shovel rust
    "l": (240, 200, 100, 255),  # lantern
}

GRAVEDIGGER_WALK: tuple[Grid, ...] = (
    (
        "................",
        "................",
        ".......hh.......",
        "......hhhh......",
        "......h..h......",
        "......hhhh......",
        ".......hh.......",
        "......cccc......",
        ".....cccccc.....",
        ".....cc..cc.....",
        ".....cc..cc.....",
        ".....cccccc.....",
        "......cccc......",
        "......ssss......",
        "......ssss......",
        "......ssss......",
        "......ssss......",
        "................",
    ),
    (
        "................",
        "................",
        ".......hh.......",
        "......hhhh......",
        "......h..h......",
        "......hhhh......",
        ".......hh.......",
        "......cccc......",
        ".....cccccc.....",
        ".....cc..cc.....",
        ".....cc..cc.....",
        ".....cccccc.....",
        "......cccc......",
        "......ssss......",
        "......ssss......",
        "......ssss......",
        "......ssss......",
        "................",
    ),
)

_WINDUP: Grid = (
    "................",
    "................",
    ".......hh.......",
    "......hhhh......",
    "......h..h......",
    "......hhhh......",
    ".......hh.......",
    "......cccc......",
    ".....cccccc.....",
    ".....cc..cc.....",
    ".....cc..cc.....",
    ".....cccccc.....",
    "......cccc......",
    "......ssss......",
    ".....sssss......",
    "....ssssss......",
    "......ssss......",
    "................",
)

_SWING: Grid = (
    "................",
    "................",
    ".......hh.......",
    "......hhhh......",
    "......h..h......",
    "......hhhh......",
    ".......hh.......",
    "......cccc......",
    ".....cccccc.....",
    ".....cc..cc.....",
    ".....cc..cc.....",
    ".....cccccc.....",
    "......cccc......",
    ".......ssss.....",
    "......sssss.....",
    ".....ssssss.....",
    "....ssssss......",
    "................",
)


class GravediggerView(MonsterView):
    SPRITES = {
        "gravedigger_walk": SpriteSpec(GRAVEDIGGER_WALK, GRAVEDIGGER_PALETTE, outline=True),
        "gravedigger_windup": SpriteSpec((_WINDUP,), GRAVEDIGGER_PALETTE, outline=True),
        "gravedigger_swing": SpriteSpec((_SWING,), GRAVEDIGGER_PALETTE, outline=True),
    }
    ANCHOR = (8, 17)
    POOF_COLOR = (80, 80, 100)
