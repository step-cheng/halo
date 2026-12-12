from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SCARECROW_PALETTE: dict[str, RGBA] = {
    "p": (110, 75, 45, 255),  # post wood
    "s": (228, 200, 90, 255),  # straw light
    "t": (190, 160, 55, 255),  # straw dark
    "c": (165, 55, 45, 255),  # shirt red
    "d": (120, 40, 30, 255),  # shirt dark
    "f": (210, 180, 140, 255),  # burlap face
    "k": (45, 45, 48, 255),  # stitched eyes/mouth
    "h": (75, 75, 85, 255),  # hat dark
    "l": (100, 100, 110, 255),  # hat highlight
    "b": (60, 50, 40, 255),  # hat band
    "e": (235, 235, 230, 255),  # button eye white
}

STRAW_DART_PALETTE: dict[str, RGBA] = {
    "y": (228, 200, 90, 255),  # straw light
    "d": (180, 150, 60, 255),  # straw dark
    "t": (210, 180, 70, 255),  # tip
}

SCARECROW_IDLE: Grid = (
    "..........................",
    "........hhhhhh............",
    "......hhhhhhhhhh..........",
    ".....hhhhhhhhhhhh.........",
    "....hhhhhhhhhhhhhh........",
    "...hhhhhbbbbhhhhhhh.......",
    "...hhhhhhhhhhhhhhhh.......",
    "..........................",
    "........s......s..........",
    ".......sffffffs...........",
    ".......fffffffs...........",
    ".......fkfffkfs...........",
    ".......fffffffs...........",
    ".......ffkkfffs...........",
    "........fffffs............",
    ".........ffff.............",
    "...sss..ss......ss..sss...",
    "..ssccs.scc....cccs.sss...",
    "...sss..scc....cccs.sss...",
    ".......sccc....cccss......",
    ".......sccc....cccss......",
    "........scc....cccs.......",
    ".........ss....ss.........",
    ".........ss....ss.........",
    ".........ss....ss.........",
    ".........ss....ss.........",
    ".........ssccccss.........",
    "..........sccccs..........",
    ".............p............",
    ".............p............",
    ".............p............",
    ".............p............",
)

SCARECROW_WINDUP: Grid = (
    "..........................",
    "........hhhhhh............",
    "......hhhhhhhhhh..........",
    ".....hhhhhhhhhhhh.........",
    "....hhhhhhhhhhhhhh........",
    "...hhhhhbbbbhhhhhhh.......",
    "...hhhhhhhhhhhhhhhh.......",
    "..........................",
    "........s......s..........",
    ".......sffffffs...........",
    ".......fffffffs...........",
    ".......fkfffkfs...........",
    ".......fffffffs...........",
    ".......ffkkfffs...........",
    "........fffffs............",
    ".........ffff.............",
    "...sss..ss......ss..sss...",
    "..ssccs.scc....cccs.sss...",
    "...sss..scc....cccs.sss...",
    ".......sccc....cccss......",
    ".......sccc....cccss......",
    "........stt....ttcs.......",
    ".........st....ts.........",
    ".........ss....ss.........",
    ".........ss....ss.........",
    ".........ss....ss.........",
    ".........ssccccss.........",
    "..........sccccs..........",
    ".............p............",
    ".............p............",
    ".............p............",
    ".............p............",
)

STRAW_DART: Grid = (
    ".y..",
    "yyyt",
    "yyyt",
    ".y..",
)


class AngryScarecrowView(MonsterView):
    SPRITES = {
        "scarecrow_idle": SpriteSpec((SCARECROW_IDLE,), SCARECROW_PALETTE, outline=True),
        "scarecrow_windup": SpriteSpec((SCARECROW_WINDUP,), SCARECROW_PALETTE, outline=True),
    }
    ANCHOR = (13, 31)
    POOF_COLOR = (210, 190, 120)


class StrawDartView(ProjectileView):
    SPRITES = {
        "straw_dart": SpriteSpec((STRAW_DART,), STRAW_DART_PALETTE, outline=False),
    }
    PUFF_COLOR = (210, 190, 120)
