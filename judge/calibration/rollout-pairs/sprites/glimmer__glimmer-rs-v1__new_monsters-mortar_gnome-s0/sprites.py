from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

GNOME_PALETTE: dict[str, RGBA] = {
    "r": (210, 30, 30, 255),
    "b": (140, 90, 50, 255),
    "s": (240, 210, 180, 255),
    "g": (120, 120, 130, 255),
    "e": (250, 250, 240, 255),
}

BOMB_PALETTE: dict[str, RGBA] = {
    "b": (60, 40, 20, 255),
    "d": (40, 25, 10, 255),
}

GNOME_RUN: tuple[Grid, ...] = (
    (
        "......r......",
        ".....rrr.....",
        "....rrrrr....",
        "...rrrrrrr...",
        "...rsssssr...",
        "...rsbbbsr...",
        "...rsbbbbsr..",
        "...rbbbbbr...",
        "...rbbbbbr...",
        "...rbbbbbr...",
        "...rbbgbr....",
        "...rbbgbr....",
        ".....bbb.....",
        "....bbbbb....",
        "....bbbbb....",
    ),
    (
        "......r......",
        ".....rrr.....",
        "....rrrrr....",
        "...rrrrrrr...",
        "...rsssssr...",
        "...rsbbbsr...",
        "...rsbbbbsr..",
        "...rbbbbbr...",
        "...rbbbbbr...",
        "...rbbbbbr...",
        "...rbbgbr....",
        "...rbbgbr....",
        ".....bbb.....",
        "....bbbbb....",
        "....bbbbb....",
    ),
)

GNOME_BODY: Grid = (
    "......r......",
    ".....rrr.....",
    "....rrrrr....",
    "...rrrrrrr...",
    "...rsssssr...",
    "...rsbbbsr...",
    "...rsbbbbsr..",
    "...rbbbbbr...",
    "...rbbbbbr...",
    "...rbbbbbr...",
    "...rbbgbr....",
    "...rbbgbr....",
    ".....bbb.....",
    "....bbbbb....",
    "....bbbbb....",
)

BOMB: Grid = (
    "....b....",
    "...bbb...",
    "..bbbbb..",
    ".bbbbbbb.",
    ".bbbbbbb.",
    ".bbbbbbb.",
    "..bbbbb..",
    "...bbb...",
    "....b....",
)


class GnomeView(MonsterView):
    SPRITES = {
        "gnome_run": SpriteSpec(GNOME_RUN, GNOME_PALETTE, outline=True),
        "gnome_windup": SpriteSpec((GNOME_BODY,), GNOME_PALETTE, outline=True),
        "gnome_fire": SpriteSpec((GNOME_BODY,), GNOME_PALETTE, outline=True),
    }
    ANCHOR = (6, 14)
    POOF_COLOR = (190, 170, 150)


class GnomeBombView(ProjectileView):
    SPRITES = {
        "gnome_bomb": SpriteSpec((BOMB,), BOMB_PALETTE, outline=False),
    }
    PUFF_COLOR = (90, 60, 30)
