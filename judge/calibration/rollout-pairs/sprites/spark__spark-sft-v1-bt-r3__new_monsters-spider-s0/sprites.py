from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SPIDER_PALETTE: dict[str, RGBA] = {
    "k": (26, 26, 32, 255),  # black body/legs
    "r": (215, 40, 40, 255),  # red mark and eyes
}

WEB_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),  # white blob
    "t": (232, 232, 238, 255),  # thread highlight
}

SPIDER_WALK: tuple[Grid, ...] = (
    (
        "......................",
        "......................",
        "......................",
        "......................",
        "......................",
        "...kk.............kk..",
        ".....kk...rkr...kk....",
        ".......kkkkkkkkk......",
        ".........kkkkk........",
        "..kkkkkkkkkkkkkkkkkk..",
        "........kkkrkkk.......",
        ".......kkkrrrkkk......",
        ".....kk.kkkrkkk.kk....",
        "...kk...kkkkkkk...k...",
        "..k.....kkkkkkk....k..",
        ".......k...k...k......",
        ".....kk.........kk....",
        "....k.............k...",
        "......................",
        "......................",
    ),
    (
        "......................",
        "......................",
        "......................",
        "......................",
        "......................",
        "......................",
        "...kkkk...rkr...kkkk..",
        ".......kkkkkkkkk......",
        "..kk.....kkkkk.....k..",
        "....kkkkkkkkkkkkkkk...",
        "........kkkrkkk.......",
        ".......kkkrrrkkk......",
        ".....kk.kkkrkkk.kk....",
        "....k...kkkkkkk...k...",
        "...k....kkkkkkk...k...",
        "..k...kk...k...kk..k..",
        "....kk...........kk...",
        "......................",
        "......................",
        "......................",
    ),
)

_SPIDER_SHOOT: Grid = (
    "......................",
    "......................",
    "......................",
    "......................",
    "......................",
    "....k.............k...",
    ".....kk...rkr...kk....",
    ".......kkkkkkkkk......",
    "........kkkkkkk.......",
    "...kkkkkkkkkkkkkkk....",
    "........kkkrkkk.......",
    ".......kkkrrrkkk......",
    ".......kkkrkkkk.......",
    "........kkkkkkk.......",
    "........kkkkkkk.......",
    "........k.k.k.k.......",
    ".......k.......k......",
    "......................",
    "......................",
    "......................",
)

WEB: Grid = (
    ".........",
    "..wwwww..",
    ".wtwtwtw.",
    ".wwtwtww.",
    ".wtwtwtw.",
    ".wwtwtww.",
    ".wtwtwtw.",
    "..wwwww..",
    ".........",
)


class SpiderView(MonsterView):
    SPRITES = {
        "spider_walk": SpriteSpec(SPIDER_WALK, SPIDER_PALETTE, outline=True),
        "spider_shoot": SpriteSpec((_SPIDER_SHOOT,), SPIDER_PALETTE, outline=True),
    }
    ANCHOR = (11, 10)
    POOF_COLOR = (40, 40, 50)


class WebView(ProjectileView):
    SPRITES = {
        "web": SpriteSpec((WEB,), WEB_PALETTE, outline=False),
    }
    PUFF_COLOR = (235, 235, 240)
