from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SPIDER_PALETTE: dict[str, RGBA] = {
    "k": (24, 22, 32, 255),  # body
    "e": (235, 50, 45, 255),  # eyes
    "m": (200, 40, 40, 255),  # back mark
}

WEB_PALETTE: dict[str, RGBA] = {
    "w": (244, 244, 250, 255),  # web strands
    "g": (178, 178, 194, 255),  # web shading
}

SPIDER_WALK: tuple[Grid, ...] = (
    (
        "....k....k....",
        "..kkkkkkkkkk..",
        ".kkkkkkkkeekk.",
        "kkkkkmmmmkkkkk",
        "kkkkkmmmmkkkkk",
        "kkkkkkmmkkkkkk",
        ".kkkkkkkkkkkk.",
        "..kkkkkkkkk...",
        "...kk..kk.....",
        "....kkkk......",
        "..kk......kk..",
        "..............",
        "k............k",
    ),
    (
        "....k....k....",
        "..kkkkkkkkkk..",
        ".kkkkkkkkeekk.",
        "kkkkkmmmmkkkkk",
        "kkkkkmmmmkkkkk",
        "kkkkkkmmkkkkkk",
        ".kkkkkkkkkkkk.",
        "..kkkkkkkkk...",
        "....kkkk......",
        "....kkkk......",
        "..kk......kk..",
        "..kk......kk..",
        "..............",
    ),
)

_SPIDER_RAISED: Grid = (
    "..............",
    "...kkkkkkkkk..",
    "..kkkkkeekkk..",
    "..kkkkkkkkkkk.",
    ".kkkkmmmmmkkkk",
    ".kkkkmmmmmmkkk",
    ".kkkkkmmmmkkkk",
    "..kkkkkkkkkkk.",
    "..kk......kk..",
    "k............k",
    "..............",
    "..............",
    "..............",
)

WEB: Grid = (
    "wg.g.",
    "g.g.w",
    ".gg..",
    ".gg.g",
    "..ggw",
)


class SpiderView(MonsterView):
    SPRITES = {
        "spider_walk": SpriteSpec(SPIDER_WALK, SPIDER_PALETTE, outline=True),
        "spider_raised": SpriteSpec((_SPIDER_RAISED,), SPIDER_PALETTE, outline=True),
    }
    ANCHOR = (7, 12)
    POOF_COLOR = (150, 190, 130)


class WebView(ProjectileView):
    SPRITES = {
        "web": SpriteSpec((WEB,), WEB_PALETTE, outline=False),
    }
    PUFF_COLOR = (180, 150, 110)
