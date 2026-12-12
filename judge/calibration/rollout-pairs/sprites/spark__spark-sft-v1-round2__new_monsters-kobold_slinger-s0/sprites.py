from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

KOBOLD_PALETTE: dict[str, RGBA] = {
    "r": (165, 70, 40, 255),  # reddish-brown main
    "d": (110, 50, 30, 255),  # dark brown shadow
    "l": (210, 140, 100, 255),  # highlight tan
    "e": (255, 220, 70, 255),  # eye yellow
    "s": (160, 120, 70, 255),  # leather sling
    "t": (210, 200, 170, 255),  # string light
    "w": (245, 245, 235, 255),  # claw/tooth
}

SLING_STONE_PALETTE: dict[str, RGBA] = {
    "g": (160, 160, 165, 255),  # grey pebble
    "l": (190, 190, 195, 255),  # highlight
    "d": (110, 110, 115, 255),  # shadow
}

KOBOLD_WALK: tuple[Grid, ...] = (
    (
        "..................",
        "..................",
        "..................",
        ".......rrr........",
        "......rrrrr.......",
        ".....rrrrrre......",
        ".....rrrrrrr......",
        "....rrrrrrrrss....",
        "....rrrrrrrrsts...",
        "..rrrrrrrrrrs.....",
        ".drrrrrllrrr......",
        "..rrrdddddrr......",
        "....rrrrrrr.......",
        "....rr..rr........",
        "...rrr..rrr.......",
        "...ddd..ddd.......",
        "..................",
        "..................",
        "..................",
    ),
    (
        "..................",
        "..................",
        "..................",
        ".......rrr........",
        "......rrrrr.......",
        ".....rrrrrre......",
        ".....rrrrrrr......",
        "....rrrrrrrrss....",
        "....rrrrrrrrsts...",
        "..rrrrrrrrrrs.....",
        ".drrrrrllrrr......",
        "..rrrdddddrr......",
        "....rrrrrrr.......",
        ".....rr.rr........",
        "....rr..rr........",
        "....dd..dd........",
        "..................",
        "..................",
        "..................",
    ),
)

_KOBOLD_WINDUP: Grid = (
    "..................",
    "...........sss....",
    "..........rrst....",
    ".......rrrsss.....",
    "......rrrrr.......",
    ".....rrrrrre......",
    ".....rrrrrrr......",
    "....rrrrrrrr......",
    "....rrrrrrrrr.....",
    "..rrrrrrrrrrr.....",
    ".drrrrrllrrr......",
    "..rrrdddddrr......",
    "....rrrrrrr.......",
    "....rr..rr........",
    "...rrr..rrr.......",
    "...ddd..ddd.......",
    "..................",
    "..................",
    "..................",
)

SLING_STONE: Grid = (
    ".gg.",
    "gllg",
    "gldg",
    ".gg.",
)


class KoboldSlingerView(MonsterView):
    SPRITES = {
        "kobold_slinger_walk": SpriteSpec(KOBOLD_WALK, KOBOLD_PALETTE, outline=True),
        "kobold_slinger_windup": SpriteSpec((_KOBOLD_WINDUP,), KOBOLD_PALETTE, outline=True),
    }
    ANCHOR = (9, 18)
    POOF_COLOR = (170, 110, 80)


class SlingStoneView(ProjectileView):
    SPRITES = {
        "sling_stone": SpriteSpec((SLING_STONE,), SLING_STONE_PALETTE, outline=False),
    }
    PUFF_COLOR = (150, 150, 155)
