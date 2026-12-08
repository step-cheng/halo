from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SPIDER_PALETTE: dict[str, RGBA] = {
    "k": (30, 30, 38, 255),  # body
    "l": (62, 62, 74, 255),  # legs
    "r": (200, 30, 36, 255),  # mark on the back
    "e": (255, 70, 60, 255),  # eyes
}

WEB_PALETTE: dict[str, RGBA] = {
    "w": (250, 250, 250, 255),
    "g": (186, 190, 200, 255),
}

SPIDER_WALK: tuple[Grid, ...] = (
    (
        "..............",
        "..l..l..l.l...",
        "...l.l.l.l....",
        "...lkkkkkkke..",
        "..lkkrrkkkkk..",
        "..lkkrrkkkkk..",
        "...lkkkkkkke..",
        "...l.l.l.l....",
        "..l..l..l.l...",
        "..............",
    ),
    (
        "..............",
        "...l.l.l.l....",
        "..l..l..l.l...",
        "..lkkkkkkkke..",
        "...kkrrkkkkk..",
        "...kkrrkkkkk..",
        "..lkkkkkkkke..",
        "..l..l..l.l...",
        "...l.l.l.l....",
        "..............",
    ),
)

SPIDER_RAISED: Grid = (
    "..l..l..l.l...",
    "..l..l..l.l...",
    "...l.l.l.l.l..",
    "...lkkkkkkke..",
    "...kkrrkkkkk..",
    "...kkrrkkkkk..",
    "...lkkkkkkke..",
    "...l.l.l.l.l..",
    "..l..l..l.l...",
    "..l..l..l.l...",
)

WEB: Grid = (
    "w.g.w",
    ".wgw.",
    "ggwgg",
    ".wgw.",
    "w.g.w",
)


class SpiderView(MonsterView):
    SPRITES = {
        "spider_walk": SpriteSpec(SPIDER_WALK, SPIDER_PALETTE, outline=True),
        "spider_raised": SpriteSpec((SPIDER_RAISED,), SPIDER_PALETTE, outline=True),
    }
    ANCHOR = (7, 9)
    POOF_COLOR = (150, 190, 130)


class WebView(ProjectileView):
    SPRITES = {
        "web": SpriteSpec((WEB,), WEB_PALETTE, outline=False),
    }
    PUFF_COLOR = (180, 150, 110)
