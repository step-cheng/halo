from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SPORE_PALETTE: dict[str, RGBA] = {
    "p": (150, 80, 180, 255),
    "d": (110, 50, 140, 255),
    "w": (245, 245, 245, 255),
    "s": (120, 90, 70, 255),
}

CLOUD_PALETTE: dict[str, RGBA] = {
    "p": (180, 120, 220, 180),
    "d": (140, 80, 180, 140),
}

SHROOM_GRID: Grid = (
    ".....................",
    ".....................",
    ".....................",
    ".....................",
    ".....................",
    ".....................",
    ".....pppwpppwppp.....",
    ".....ppppwpwpppp.....",
    ".....ppppppppppp.....",
    "......ppppppppp......",
    ".........ppp.........",
    ".....................",
    ".........sss.........",
    ".........sss.........",
    ".........sss.........",
    ".........sss.........",
    ".........sss.........",
    ".........sss.........",
    ".........sss.........",
    "..........s..........",
    ".....................",
)

CLOUD_GRID: Grid = (
    "...............",
    ".....ppp.......",
    "...pppppppp....",
    "...ppppppppp...",
    "..ppppppppppp..",
    "..ppppppppppp..",
    "...ppppppppp...",
    "...pppppppp....",
    ".....ppp.......",
    "...............",
)


class SporeShroomView(MonsterView):
    SPRITES = {
        "spore_shroom": SpriteSpec((SHROOM_GRID,), SPORE_PALETTE, outline=True),
    }
    ANCHOR = (10, 19)
    POOF_COLOR = (190, 130, 210)


class SporeCloudView(ProjectileView):
    SPRITES = {
        "spore_cloud": SpriteSpec((CLOUD_GRID,), CLOUD_PALETTE, outline=False),
    }
    PUFF_COLOR = (180, 140, 220)
