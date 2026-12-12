from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LANTERN_GHOST_PALETTE: dict[str, RGBA] = {
    "p": (210, 220, 235, 255),  # pale ghost main
    "h": (235, 240, 250, 255),  # highlight
    "s": (170, 180, 200, 255),  # shadow
    "e": (40, 40, 60, 255),  # eye
    "b": (90, 92, 95, 255),  # iron
    "d": (60, 62, 65, 255),  # iron dark
    "f": (90, 160, 255, 255),  # blue flame outer
    "l": (150, 210, 255, 255),  # blue flame inner / light
    "w": (235, 245, 255, 255),  # white core
}

GHOST_FIRE_PALETTE: dict[str, RGBA] = {
    "b": (80, 150, 255, 255),  # outer blue
    "l": (140, 200, 255, 255),  # inner light blue
    "w": (235, 245, 255, 255),  # white core
}

GHOST_FLOAT: Grid = (
    "..........................",
    "..........................",
    ".........pppppppp.........",
    ".......pppppppppppp.......",
    "......pppppppppppppp......",
    ".....ppppphhhhppppppp.....",
    ".....ppppphhhhppppppp.....",
    ".....pppppppppppppppp.....",
    ".....pppppppppppppppp.....",
    ".....ppppeppppppepppp.....",
    ".....pppppppppppppppp.....",
    ".....pppppppppppppppp.....",
    ".....pppppppppppppppp.....",
    ".....pppppppppppppppp.....",
    ".....pppppssspppppppp.....",
    "......pppppssspppppp......",
    "......pppppssspppppp......",
    ".......ppppppppppp........",
    "........ppppbbbpp.........",
    "........pppbbbbbp.........",
    ".......ppp.bfffbpp........",
    "......ppp..bfffbppp.......",
    ".......pp..blllbpp........",
    "...........bbbbb..........",
    "............bbb...........",
    "..........................",
    "..........................",
    "..........................",
)

GHOST_FIRE: Grid = (
    "....bbb....",
    "..bbbbbbb..",
    ".bbblllbbb.",
    ".bblllllbb.",
    "bbllwwwllbb",
    "bbllwwwllbb",
    "bbllwwwllbb",
    ".bblllllbb.",
    ".bbblllbbb.",
    "..bbbbbbb..",
    "....bbb....",
)


class LanternGhostView(MonsterView):
    SPRITES = {
        "lantern_ghost_float": SpriteSpec((GHOST_FLOAT,), LANTERN_GHOST_PALETTE, outline=True),
    }
    ANCHOR = (13, 25)
    POOF_COLOR = (180, 200, 220)


class GhostFireView(ProjectileView):
    SPRITES = {
        "ghost_fire": SpriteSpec((GHOST_FIRE,), GHOST_FIRE_PALETTE, outline=False),
    }
    PUFF_COLOR = (90, 160, 240)
