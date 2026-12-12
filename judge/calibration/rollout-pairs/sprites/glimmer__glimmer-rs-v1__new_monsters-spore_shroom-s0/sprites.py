from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SPORE_SHROOM_PALETTE: dict[str, RGBA] = {
    "p": (150, 60, 220, 255),
    "w": (255, 255, 255, 255),
    "s": (140, 100, 60, 255),
}

SPORE_CLOUD_PALETTE: dict[str, RGBA] = {
    "p": (180, 100, 220, 255),
    "h": (200, 150, 240, 180),
}

NORMAL_GRID: Grid = (
    ".........................",
    "............p............",
    "...........ppp...........",
    "..........ppwpp..........",
    ".........wppwppw.........",
    "........pwppwppwp........",
    ".......ppwppwppwpp.......",
    "......wppwppwppwppw......",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
)

SWOLLEN_GRID: Grid = (
    "............p............",
    "...........ppp...........",
    "..........ppwpp..........",
    ".........wppwppw.........",
    "........pwppwppwp........",
    ".......ppwppwppwpp.......",
    "......wppwppwppwppw......",
    ".....pwppwppwppwppwp.....",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
    "...........sss...........",
)

CLOUD_GRID: Grid = (
    ".............",
    "......h......",
    "...hhhhhhh...",
    "..hhhhphhhh..",
    "..hhppppphh..",
    "..hhppppphh..",
    ".hhppppppphh.",
    "..hhppppphh..",
    "..hhppppphh..",
    "..hhhhphhhh..",
    "...hhhhhhh...",
    "......h......",
    ".............",
)


class SporeShroomView(MonsterView):
    SPRITES = {
        "shroom_normal": SpriteSpec((NORMAL_GRID,), SPORE_SHROOM_PALETTE, outline=True),
        "shroom_swollen": SpriteSpec((SWOLLEN_GRID,), SPORE_SHROOM_PALETTE, outline=True),
    }
    ANCHOR = (12, 19)
    POOF_COLOR = (180, 150, 200)


class SporeCloudView(ProjectileView):
    SPRITES = {
        "spore_cloud": SpriteSpec((CLOUD_GRID,), SPORE_CLOUD_PALETTE, outline=False),
    }
    PUFF_COLOR = (180, 100, 220)
