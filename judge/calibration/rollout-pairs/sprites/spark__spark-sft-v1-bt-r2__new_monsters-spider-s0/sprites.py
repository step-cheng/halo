from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SPIDER_PALETTE: dict[str, RGBA] = {
    "k": (18, 18, 22, 255),  # black body and legs
    "r": (210, 30, 30, 255),  # red mark
    "e": (240, 40, 40, 255),  # red eyes
}

WEB_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),  # white sticky blob
    "t": (230, 232, 240, 255),  # thread highlight
    "s": (220, 220, 230, 255),  # subtle shading
}

SPIDER_WALK: tuple[Grid, ...] = (
    (
        ".....................",
        ".....................",
        "...k.............k...",
        "....k...........k....",
        ".....k.........k.....",
        "......k...k...k......",
        "..kk...kkekekk...kk..",
        "....kk..kkkkk..kk....",
        "......kkkkkkkkk......",
        "........kkkkk........",
        "........kkkkk........",
        ".......kkkkkkk.......",
        ".....kk.kkrkk.kk.....",
        "...kk..kkrrrkk..kk...",
        "..k....kkkrkkk....k..",
        "......k.kkkkk.k......",
        ".....k...kkk...k.....",
        "....k.....k.....k....",
        "...k.............k...",
        ".....................",
        ".....................",
    ),
    (
        ".....................",
        ".....................",
        "...k.............k...",
        "....k...........k....",
        ".....k.........k.....",
        "......k...k...k......",
        "..kk...kkekekk...kk..",
        "....kk..kkkkk..kk....",
        "......kkkkkkkkk......",
        "........kkkkk........",
        "........kkkkk........",
        ".......kkkkkkk.......",
        ".....kk.kkrkk.kk.....",
        "...kk..kkrrrkk..kk...",
        "..k....kkkrkkk....k..",
        "......k.kkkkk.k......",
        ".....k...kkk...k.....",
        "....k.....k.....k....",
        "...k.............k...",
        ".....................",
        ".....................",
    ),
)

SPIDER_BODY: Grid = (
    ".....................",
    ".....................",
    "...k.............k...",
    "....k...........k....",
    ".....k.........k.....",
    "......k...k...k......",
    "..kk...kkekekk...kk..",
    "....kk..kkkkk..kk....",
    "......kkkkkkkkk......",
    "........kkkkk........",
    "........kkkkk........",
    ".......kkkkkkk.......",
    ".....kk.kkrkk.kk.....",
    "...kk..kkrrrkk..kk...",
    "..k....kkkrkkk....k..",
    "......k.kkkkk.k......",
    ".....k...kkk...k.....",
    "....k.....k.....k....",
    "...k.............k...",
    ".....................",
    ".....................",
)

WEB: Grid = (
    "....www....",
    "..wwwwwww..",
    ".wwwwwwwww.",
    ".wwwwwtwww.",
    "wwwwwtwwwww",
    "wwwwwtwwwww",
    "wwwwwtwwwww",
    ".wwwwwtwww.",
    ".wwwwwwwww.",
    "..wwwwwww..",
    "....www....",
)


class SpiderView(MonsterView):
    SPRITES = {
        "spider_walk": SpriteSpec(SPIDER_WALK, SPIDER_PALETTE, outline=True),
        "spider_idle": SpriteSpec((SPIDER_BODY,), SPIDER_PALETTE, outline=True),
    }
    ANCHOR = (10, 12)
    POOF_COLOR = (40, 40, 45)


class WebView(ProjectileView):
    SPRITES = {
        "web": SpriteSpec((WEB,), WEB_PALETTE, outline=False),
    }
    PUFF_COLOR = (240, 240, 245)
