from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SAUCER_PALETTE: dict[str, RGBA] = {
    "s": (180, 180, 190, 255),
    "g": (80, 200, 90, 255),
    "w": (255, 255, 240, 255),
}

ORB_PALETTE: dict[str, RGBA] = {
    "g": (80, 220, 80, 255),
    "l": (140, 255, 140, 255),
    "d": (50, 150, 50, 255),
}

FLYING_SAUCER: tuple[Grid, ...] = (
    (
        "..........ggggggggg.........",
        ".........ggggggggggg........",
        ".......ggggggggggggggg......",
        ".......ggggggggggggggg......",
        "......ggggggggggggggggg.....",
        ".....ggggggggggggggggggg....",
        ".....ggggggggggggggggggg....",
        ".....sssssssssssssssssss....",
        ".....sssssssssssssssssss....",
        ".....sssssssssssssssssss....",
        ".....sssssssssssssssssss....",
        ".....sssssssssssssssssss....",
        ".....sssssssssssssssssss....",
        ".....sssssssssssssssssss....",
        "......sssssssssssssssss.....",
        ".......sssssssssssssss......",
        ".......sssssssssssssss......",
        ".........sssssssssss........",
    ),
    (
        "..........ggggggggg.........",
        ".........ggggggggggg........",
        ".......ggggggggggggggg......",
        ".......ggggggggggggggg......",
        "......ggggggggggggggggg.....",
        ".....ggggggggggggggggggg....",
        ".....ggggggggggggggggggg....",
        ".....sssssssssssssssssss....",
        ".....sssssssssssssssssss....",
        ".....sssssssssssssssssss....",
        ".....sssssssssssssssssss....",
        ".....sssswssssssssswssss....",
        ".....sssssssssssssssssss....",
        ".....sssssssssssssssssss....",
        "......sssssssswssssssss.....",
        ".......sssssssssssssss......",
        ".......sssssssssssssss......",
        ".........sssssssssss........",
    ),
)

ORB_SIMPLE: Grid = (
    ".......",
    "...g...",
    "..ggg..",
    ".ggggg.",
    "..ggg..",
    "...g...",
    ".......",
)


class FlyingSaucerView(MonsterView):
    SPRITES = {
        "flying_saucer": SpriteSpec(FLYING_SAUCER, SAUCER_PALETTE, outline=True),
    }
    ANCHOR = (14, 9)
    POOF_COLOR = (200, 200, 220)


class AlienOrbView(ProjectileView):
    SPRITES = {
        "alien_orb": SpriteSpec((ORB_SIMPLE,), ORB_PALETTE, outline=False),
    }
    PUFF_COLOR = (120, 255, 120)
