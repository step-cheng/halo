from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

MUMMY_PALETTE: dict[str, RGBA] = {
    "b": (210, 210, 200, 255),
    "d": (180, 180, 170, 255),
    "e": (255, 240, 80, 255),
    "n": (40, 40, 48, 255),
}

MUMMY_RUN: tuple[Grid, ...] = (
    (
        "...........",
        "...bbb.....",
        "..bbbbb....",
        "..b...b....",
        "..b.e.e.b..",
        "..bbbbb....",
        "...bbb.....",
        "....b.b....",
        "....b.b....",
        "...bbb.....",
        "...........",
    ),
    (
        "...........",
        "...bbb.....",
        "..bbbbb....",
        "..b...b....",
        "..b.e.e.b..",
        "..bbbbb....",
        "...bbb.....",
        "....b.b....",
        "....b.b....",
        "...bbb.....",
        "...........",
    ),
)

MUMMY_CROUCH: Grid = (
    "...........",
    "...........",
    "...bbb.....",
    "..bbbbb....",
    "..b...b....",
    "..b.e.e.b..",
    "..bbbbb....",
    "...bbb.....",
    "...........",
    "...........",
    "...........",
)

_CAT_BODY: Grid = (
    "...........",
    "...bbb.....",
    "..bbbbb....",
    "..b...b....",
    "..b.e.e.b..",
    "..bbbbb....",
    "...bbb.....",
    "....b.b....",
    "....b.b....",
    "...bbb.....",
    "...........",
)


class MummyCatView(MonsterView):
    SPRITES = {
        "mummy_cat_run": SpriteSpec(MUMMY_RUN, MUMMY_PALETTE, outline=True),
        "mummy_cat_crouch": SpriteSpec((MUMMY_CROUCH,), MUMMY_PALETTE, outline=True),
        "mummy_cat_bite": SpriteSpec((_CAT_BODY,), MUMMY_PALETTE, outline=True),
    }
    ANCHOR = (5, 8)
    POOF_COLOR = (220, 220, 210)
