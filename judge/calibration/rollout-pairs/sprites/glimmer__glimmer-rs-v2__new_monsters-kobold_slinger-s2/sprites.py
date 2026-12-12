from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

KOBOLD_PALETTE: dict[str, RGBA] = {
    "r": (140, 72, 48, 255),
    "d": (100, 52, 36, 255),
    "l": (170, 104, 72, 255),
    "e": (240, 222, 120, 255),
    "s": (110, 90, 60, 255),
    "t": (160, 130, 90, 255),
}

STONE_PALETTE: dict[str, RGBA] = {
    "g": (130, 130, 135, 255),
    "d": (90, 90, 95, 255),
}

KOBOLD_WALK: tuple[Grid, ...] = (
    (
        "..............",
        "....rrrrrr....",
        "...rddddrr....",
        "...rdllllr....",
        "...rdllllr....",
        "..rllllllr....",
        "..rllllllr....",
        "..rllllllr....",
        "....rr..rr....",
        "....rr..rr....",
        "....rr..rr....",
        "......rr......",
    ),
    (
        "..............",
        "....rrrrrr....",
        "...rddddrr....",
        "...rdllllr....",
        "...rdllllr....",
        "..rllllllr....",
        "..rllllllr....",
        "..rllllllr....",
        "....rr..rr....",
        "...rrr..rrr...",
        "...rrr..rrr...",
        "......rr......",
    ),
)

KOBOLD_WINDUP: Grid = (
    "..............",
    "....rrrrrr....",
    "...rddddrr....",
    "...rdllllr....",
    "...rdllllr....",
    "..rllllssr....",
    "..rllllssr....",
    "..rllllssr....",
    "....tttt......",
)

STONE: Grid = (
    "...ggg.",
    ".ggdg..",
    "ggddgg.",
    ".ggdg..",
    "...ggg.",
)


class KoboldSlingerView(MonsterView):
    SPRITES = {
        "kobold_walk": SpriteSpec(KOBOLD_WALK, KOBOLD_PALETTE, outline=True),
        "kobold_windup": SpriteSpec((KOBOLD_WINDUP,), KOBOLD_PALETTE, outline=True),
    }
    ANCHOR = (7, 12)
    POOF_COLOR = (180, 120, 90)


class SlingStoneView(ProjectileView):
    SPRITES = {
        "sling_stone": SpriteSpec((STONE,), STONE_PALETTE, outline=False),
    }
    PUFF_COLOR = (150, 150, 155)
