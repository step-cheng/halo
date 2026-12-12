from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

CROSSBOWMAN_PALETTE: dict[str, RGBA] = {
    "s": (150, 160, 175, 255),  # steel light
    "d": (90, 95, 108, 255),  # steel dark
    "k": (60, 62, 72, 255),  # outline dent / eye
    "h": (232, 200, 160, 255),  # skin
    "e": (50, 45, 40, 255),  # eye
    "r": (184, 36, 32, 255),  # tabard red
    "m": (132, 22, 18, 255),  # dark red shadow
    "w": (138, 104, 52, 255),  # wood crossbow
    "b": (155, 162, 170, 255),  # bolt steel
    "l": (210, 214, 224, 255),  # highlight
    "y": (92, 74, 42, 255),  # belt / boots
    "f": (70, 58, 34, 255),  # boot dark
}

BOLT_PALETTE: dict[str, RGBA] = {
    "d": (50, 50, 58, 255),  # dark shaft
    "k": (35, 35, 40, 255),  # darker shading
    "s": (180, 186, 192, 255),  # steel tip
    "l": (220, 226, 232, 255),  # highlight
}

CROSSBOWMAN_WALK: tuple[Grid, ...] = (
    (
        "..........................",
        "..........................",
        "...........ssssss.........",
        ".........ssllllssss.......",
        "........sdssssssssd.......",
        "........sdshhhhsssd.......",
        "........sdshkeehssd.......",
        "........sdshhhhsssd.......",
        ".........ssssssss.........",
        ".........ssrrmmss.........",
        "........srrrrrrrrs........",
        ".......srrrrrrrrrrs.......",
        ".......srrrssssrrrs.......",
        ".......srrrssssrrrw.......",
        ".......srrrrrrrrrrwww.....",
        ".......srrrrrrrrrrw.......",
        "........srrmrrmrrs.w......",
        "........syy....yys.w......",
        "........yyy....yyyw.......",
        "........yyy....yyy........",
        "........yyy....yyy........",
        ".......ffyy....yyff.......",
        ".......ffff....ffff.......",
        "..........................",
        "..........................",
        "..........................",
    ),
    (
        "..........................",
        "..........................",
        "...........ssssss.........",
        ".........ssllllssss.......",
        "........sdssssssssd.......",
        "........sdshhhhsssd.......",
        "........sdshkeehssd.......",
        "........sdshhhhsssd.......",
        ".........ssssssss.........",
        ".........ssrrmmss.........",
        "........srrrrrrrrs........",
        ".......srrrrrrrrrrs.......",
        ".......srrrssssrrrs.......",
        ".......srrrssssrrrw.......",
        ".......srrrrrrrrrrwww.....",
        ".......srrrrrrrrrrw.......",
        "........srrmrrmrrs.w......",
        "........syy....yys.w......",
        ".........yy....yy.w.......",
        ".........yy....yy.........",
        "........yyy....yyy........",
        ".......ffyy....yyff.......",
        ".......ffff....ffff.......",
        "..........................",
        "..........................",
        "..........................",
    ),
)

CROSSBOWMAN_AIM: Grid = (
    "..........................",
    "..........................",
    "...........ssssss.........",
    ".........ssllllssss.......",
    "........sdssssssssd.......",
    "........sdshhhhsssd.......",
    "........sdshkeehssd.......",
    "........sdshhhhsssd.......",
    ".........ssssssss.........",
    ".........ssrrmmss.........",
    "........srrrrrrrrs........",
    ".......srrrrrrrrrrs.......",
    ".......srrrssssrrrsw......",
    ".......srrrsssswwwwwwwwww.",
    ".......srrrrrrrrrrsw..s...",
    ".......srrrrrrrrrrsw......",
    "........srrmrrmrrs........",
    "........syy....yys........",
    "........yyy....yyy........",
    "........yyy....yyy........",
    "........yyy....yyy........",
    ".......ffyy....yyff.......",
    ".......ffff....ffff.......",
    "..........................",
    "..........................",
    "..........................",
)

BOLT: Grid = (
    "......d....s.",
    ".....dd...sss",
    "ddddddddddsss",
    ".....dd...sss",
    "......d....s.",
)


class CrossbowmanView(MonsterView):
    SPRITES = {
        "crossbowman_walk": SpriteSpec(CROSSBOWMAN_WALK, CROSSBOWMAN_PALETTE, outline=True),
        "crossbowman_aim": SpriteSpec((CROSSBOWMAN_AIM,), CROSSBOWMAN_PALETTE, outline=True),
    }
    ANCHOR = (13, 25)
    POOF_COLOR = (180, 60, 50)


class CrossbowBoltView(ProjectileView):
    SPRITES = {
        "crossbow_bolt": SpriteSpec((BOLT,), BOLT_PALETTE, outline=False),
    }
    PUFF_COLOR = (110, 110, 120)
