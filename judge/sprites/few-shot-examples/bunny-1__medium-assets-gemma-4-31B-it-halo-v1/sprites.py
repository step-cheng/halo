from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

BUNNY_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),  # white
    "p": (255, 182, 193, 255),  # pink
    "e": (0, 0, 0, 255),  # black eye
}

BUNNY_RUN: tuple[Grid, ...] = (
    (
        "....pp..pp..",
        "....pw..wp..",
        "....pw..wp..",
        "....pw..wp..",
        "....wwww....",
        "...wwwwep...",
        "...wwwwww...",
        "...wwwwww...",
        "..wwwwww..w.",
        "..wwwwww..w.",
        "...ww..ww...",
        "....ww..ww..",
    ),
    (
        "....pp..pp..",
        "....pw..wp..",
        "....pw..wp..",
        "....pw..wp..",
        "....wwww....",
        "...wwwwep...",
        "...wwwwww...",
        "...wwwwww...",
        "..wwwwww..w.",
        "..wwwwww..w.",
        "ww..ww..ww..",
        "ww..ww..ww..",
    ),
)


class BunnyView(MonsterView):
    SPRITES = {
        "bunny_run": SpriteSpec(BUNNY_RUN, BUNNY_PALETTE, outline=True),
    }
    ANCHOR = (6, 12)
    POOF_COLOR = (255, 255, 255)
