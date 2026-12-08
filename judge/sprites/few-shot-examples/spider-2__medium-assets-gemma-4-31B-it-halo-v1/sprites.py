from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SPIDER_PALETTE: dict[str, RGBA] = {
    "b": (20, 20, 20, 255),  # black
    "r": (200, 30, 30, 255),  # red
}

WEB_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),  # white
    "g": (200, 200, 200, 255),  # light grey
}

SPIDER_WALK: tuple[Grid, ...] = (
    (
        "....b...b.....",
        ".b...........b",
        "b...bbbb...b..",
        "b..b.rr.b..b..",
        "b..b.rr.b..b..",
        "b..b.rr.b..b..",
        "b...bbbb...b..",
        ".b...........b",
        "....b...b.....",
        "..............",
    ),
    (
        "..............",
        "....b...b.....",
        ".b...bbbb...b.",
        "b..b.rr.b..b..",
        "b..b.rr.b..b..",
        "b..b.rr.b..b..",
        ".b...bbbb...b.",
        "..b.......b...",
        "....b...b.....",
        "....b...b.....",
    ),
)

_SPIDER_RAISED: Grid = (
    "....b...b.....",
    ".b...b...b.b..",
    "b..bbbbb..b...",
    "b.b.rr.b.b.b..",
    "b.b.rr.b.b.b..",
    "b.b.rr.b.b.b..",
    "b..bbbbb..b...",
    ".b...b...b.b..",
    "....b...b.....",
    "..............",
)

_WEB_GRID: Grid = (
    ".w.w.",
    "w.g.w",
    ".g.g.",
    "w.g.w",
    ".w.w.",
)


class SpiderView(MonsterView):
    SPRITES = {
        "spider_walk": SpriteSpec(SPIDER_WALK, SPIDER_PALETTE, outline=True),
        "spider_raised": SpriteSpec((_SPIDER_RAISED,), SPIDER_PALETTE, outline=True),
    }
    ANCHOR = (7, 9)
    POOF_COLOR = (100, 100, 100)


class WebView(ProjectileView):
    SPRITES = {
        "web": SpriteSpec((_WEB_GRID,), WEB_PALETTE, outline=False),
    }
    PUFF_COLOR = (200, 200, 200)
