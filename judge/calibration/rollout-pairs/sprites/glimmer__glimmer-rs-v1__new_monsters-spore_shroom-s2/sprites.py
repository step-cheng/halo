from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SPORE_SHROOM_PALETTE: dict[str, RGBA] = {
    "p": (150, 70, 200, 255),  # purple cap
    "w": (250, 250, 250, 255),  # white spots
    "s": (120, 60, 160, 255),  # stalk
    "d": (100, 50, 140, 255),  # darker purple
}

SPORE_CLOUD_PALETTE: dict[str, RGBA] = {
    "p": (180, 120, 220, 200),  # hazy purple
    "d": (140, 80, 180, 180),
}

_SHROOM_IDLE: Grid = (
    ".....................",
    "..........p..........",
    "........ppppp........",
    ".......pwwwwwp.......",
    ".......pwwwwwp.......",
    ".......ppppppp.......",
    "........ppppp........",
    "..........p..........",
    "..........s..........",
    "..........s..........",
    "..........s..........",
    "..........s..........",
    "..........s..........",
    "..........s..........",
    ".....................",
)

_SHROOM_SWOLLEN: Grid = (
    ".....................",
    "..........p..........",
    "........ppppp........",
    ".......pwwwwwp.......",
    ".......pwwwwwp.......",
    "......pwwwwwwwp......",
    ".......ppppppp.......",
    "........ppppp........",
    "..........s..........",
    "..........s..........",
    "..........s..........",
    "..........s..........",
    "..........s..........",
    "..........s..........",
    ".....................",
)

_SPORE_CLOUD: Grid = (
    ".....ppp.....",
    "...ppppppp...",
    "..ppppppppp..",
    ".ppppppppppp.",
    "..ppppppppp..",
    "...ppppppp...",
    ".....ppp.....",
)


class SporeShroomView(MonsterView):
    SPRITES = {
        "spore_shroom_idle": SpriteSpec((_SHROOM_IDLE,), SPORE_SHROOM_PALETTE, outline=True),
        "spore_shroom_swollen": SpriteSpec((_SHROOM_SWOLLEN,), SPORE_SHROOM_PALETTE, outline=True),
    }
    ANCHOR = (10, 13)
    POOF_COLOR = (180, 120, 220)


class SporeCloudView(ProjectileView):
    SPRITES = {
        "spore_cloud": SpriteSpec((_SPORE_CLOUD,), SPORE_CLOUD_PALETTE, outline=False),
    }
    PUFF_COLOR = (180, 120, 220)
