from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

BEEKEEPER_PALETTE: dict[str, RGBA] = {
    "w": (235, 235, 230, 255),  # white suit
    "l": (250, 250, 245, 255),  # highlight
    "s": (188, 188, 185, 255),  # shadow
    "v": (52, 52, 60, 255),  # veil mesh dark
    "m": (88, 88, 96, 255),  # veil mesh lighter
    "b": (160, 118, 60, 255),  # hive wood light
    "d": (112, 82, 38, 255),  # hive wood dark
    "y": (230, 190, 50, 255),  # honey stripe
    "k": (28, 28, 30, 255),  # eye / dark line
    "g": (200, 200, 190, 255),  # glove / boot grey
}

BEE_PALETTE: dict[str, RGBA] = {
    "y": (245, 220, 60, 255),  # yellow
    "b": (40, 40, 36, 255),  # dark stripe / outline
    "w": (255, 255, 240, 255),  # highlight
}

BEEKEEPER_WALK: tuple[Grid, ...] = (
    (
        "................................",
        "................................",
        ".............wwwwww.............",
        "............wvvvvvvw............",
        "............wvvvvvvw............",
        "...........wvmvmvmvmw...........",
        "...........wvmvmvmvmw...........",
        "...........wvmvvkvvvw...........",
        "...........wvmvmmvmvw...........",
        "............wvvvvvvw............",
        "............wvvvvvvw............",
        ".............wwwwww.............",
        "............wwwwwwww............",
        "...........wwwwwwwwww...........",
        "..........wwwwwwwwwwww..........",
        "..........wwwswwwwwwsw..........",
        ".....ww...wwwswwwwwwsw...ww.....",
        "....wwww..wwwswwwwwwsw..wwww....",
        "....wwww.wwwwwwwwwwwwww.wwww....",
        "....wwwwwwwwwwwwwwwwwwwwwwww....",
        "....wwwwwwwwsbbbbbbbbswwwwww....",
        "....wwwwwwwwsbbbbbbbbswwwwww....",
        "....wwwwwwwwsbdyyyydbswwwwww....",
        "....wwwwwwwwsbbbbbbbbswwwwww....",
        "....wwwwwwwwsbbbbbbbbswwwwww....",
        "....wwwwwwwwwwwwwwwwwwwwwwww....",
        "....wwwwwwwwwwwwwwwwwwwwwwww....",
        ".........ww......ww.............",
        ".........ww......ww.............",
        ".........ww......ww.............",
        ".........ww......ww.............",
        ".........gg......gg.............",
        ".........gg......gg.............",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
    ),
    (
        "................................",
        "................................",
        ".............wwwwww.............",
        "............wvvvvvvw............",
        "............wvvvvvvw............",
        "...........wvmvmvmvmw...........",
        "...........wvmvmvmvmw...........",
        "...........wvmvvkvvvw...........",
        "...........wvmvmmvmvw...........",
        "............wvvvvvvw............",
        "............wvvvvvvw............",
        ".............wwwwww.............",
        "............wwwwwwww............",
        "...........wwwwwwwwww...........",
        "..........wwwwwwwwwwww..........",
        "..........wwwswwwwwwsw..........",
        ".....ww...wwwswwwwwwsw...ww.....",
        "....wwww..wwwswwwwwwsw..wwww....",
        "....wwww.wwwwwwwwwwwwww.wwww....",
        "....wwwwwwwwwwwwwwwwwwwwwwww....",
        "....wwwwwwwwsbbbbbbbbswwwwww....",
        "....wwwwwwwwsbbbbbbbbswwwwww....",
        "....wwwwwwwwsbdyyyydbswwwwww....",
        "....wwwwwwwwsbbbbbbbbswwwwww....",
        "....wwwwwwwwsbbbbbbbbswwwwww....",
        "....wwwwwwwwwwwwwwwwwwwwwwww....",
        "....wwwwwwwwwwwwwwwwwwwwwwww....",
        ".........ww......ww.............",
        "..........ww....ww..............",
        "..........ww....ww..............",
        "..........ww....ww..............",
        "..........gg....gg..............",
        "..........gg....gg..............",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
    ),
)

BEEKEEPER_IDLE: Grid = (
    "................................",
    "................................",
    ".............wwwwww.............",
    "............wvvvvvvw............",
    "............wvvvvvvw............",
    "...........wvmvmvmvmw...........",
    "...........wvmvmvmvmw...........",
    "...........wvmvvkvvvw...........",
    "...........wvmvmmvmvw...........",
    "............wvvvvvvw............",
    "............wvvvvvvw............",
    ".............wwwwww.............",
    "............wwwwwwww............",
    "...........wwwwwwwwww...........",
    "..........wwwwwwwwwwww..........",
    "..........wwwswwwwwwsw..........",
    ".....ww...wwwswwwwwwsw...ww.....",
    "....wwww..wwwswwwwwwsw..wwww....",
    "....wwww.wwwwwwwwwwwwww.wwww....",
    "....wwwwwwwwwwwwwwwwwwwwwwww....",
    "....wwwwwwwwsbbbbbbbbswwwwww....",
    "....wwwwwwwwsbbbbbbbbswwwwww....",
    "....wwwwwwwwsbdyyyydbswwwwww....",
    "....wwwwwwwwsbbbbbbbbswwwwww....",
    "....wwwwwwwwsbbbbbbbbswwwwww....",
    "....wwwwwwwwwwwwwwwwwwwwwwww....",
    "....wwwwwwwwwwwwwwwwwwwwwwww....",
    ".........ww....ww...............",
    ".........ww....ww...............",
    ".........ww....ww...............",
    ".........ww....ww...............",
    ".........gg....gg...............",
    ".........gg....gg...............",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
)

BEE: Grid = (
    ".y.",
    "yby",
    ".y.",
)


class BeekeeperView(MonsterView):
    SPRITES = {
        "beekeeper_walk": SpriteSpec(BEEKEEPER_WALK, BEEKEEPER_PALETTE, outline=True),
        "beekeeper_idle": SpriteSpec((BEEKEEPER_IDLE,), BEEKEEPER_PALETTE, outline=True),
    }
    ANCHOR = (16, 30)
    POOF_COLOR = (235, 235, 210)


class BeeView(ProjectileView):
    SPRITES = {
        "bee": SpriteSpec((BEE,), BEE_PALETTE, outline=False),
    }
    PUFF_COLOR = (210, 190, 60)
