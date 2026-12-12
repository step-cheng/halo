from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

PUPPET_PALETTE: dict[str, RGBA] = {
    "k": (30, 28, 34, 255),  # cloak dark
    "d": (50, 46, 60, 255),  # cloak shadow
    "w": (210, 200, 180, 255),  # face
    "e": (240, 220, 120, 255),  # eye
    "b": (110, 80, 50, 255),  # wooden bar
    "s": (180, 170, 150, 255),  # strings
    "r": (120, 40, 40, 255),  # red accent
}

DOLL_PALETTE: dict[str, RGBA] = {
    "p": (220, 180, 180, 255),
    "d": (140, 100, 100, 255),
    "s": (200, 200, 200, 255),
    "e": (240, 220, 120, 255),
}

PUPPET_BASE: Grid = (
    "........................",
    "........................",
    "............k.k.........",
    "...........kkkkk........",
    "..........kkkkkkk.......",
    ".........kkkkkkkkk......",
    "........kkkkkkkkkkk.....",
    ".......kkkkkkkkkkkkk....",
    "......kkkkkkkkkkkkkkk...",
    ".....kkkkkkkkkkkkkkkkk..",
    "....kkkkkkkkkkkkkkkkkkk.",
    "....kkkkkwwwwkkkkkkkkk..",
    "....kkkkkweewkkkkkkkkk..",
    "....kkkkkkkkkkkkkkkkk...",
    "....kkkkkkbbbbbbbbk.....",
    "....kkkkkbsbbbbbsbkk....",
    "....kkkkkbsbbbbbsbkk....",
    "....kkkkkkkkkkkkkkk.....",
    ".....kkkkkkkkkkkkkk.....",
    "......kkkkkkkkkkkk......",
    ".......kkkkkkkkkk.......",
    "........kkkkkkkk........",
    ".........kkkkkk.........",
    "..........kkkk..........",
    "...........kk...........",
    "........................",
    "........................",
    "........................",
    "........................",
    "........................",
    "........................",
    "........................",
)

DOLL: Grid = (
    ".....p.....",
    "...ppppp...",
    "..ppdddpp..",
    ".pdddddddp.",
    ".pdddssddp.",
    ".pdddssddp.",
    ".ppddssddp.",
    "...pddddd..",
    "....pppp...",
    ".....p.....",
)


class PuppetMasterView(MonsterView):
    SPRITES = {
        "puppet_master_idle": SpriteSpec((PUPPET_BASE,), PUPPET_PALETTE, outline=True),
        "puppet_master_windup": SpriteSpec((PUPPET_BASE,), PUPPET_PALETTE, outline=True),
        "puppet_master_throw": SpriteSpec((PUPPET_BASE,), PUPPET_PALETTE, outline=True),
    }
    ANCHOR = (12, 28)
    POOF_COLOR = (80, 70, 90)


class PuppetDollView(ProjectileView):
    SPRITES = {
        "puppet_doll": SpriteSpec((DOLL,), DOLL_PALETTE, outline=True),
    }
    PUFF_COLOR = (210, 180, 180)
