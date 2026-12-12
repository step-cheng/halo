from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

BEEKEEPER_PALETTE: dict[str, RGBA] = {
    "w": (240, 240, 235, 255),  # white suit
    "s": (210, 210, 215, 255),  # shading
    "d": (66, 66, 74, 255),  # boots / dark
    "v": (190, 200, 218, 255),  # veil mesh light
    "k": (38, 38, 46, 255),  # eyes behind veil
    "b": (182, 142, 70, 255),  # hive light wood
    "c": (118, 88, 32, 255),  # hive dark wood
    "h": (48, 36, 20, 255),  # hive entrance
}

BEE_PALETTE: dict[str, RGBA] = {
    "y": (255, 220, 50, 255),  # yellow
    "b": (30, 30, 30, 255),  # black
}

BEEKEEPER_WALK: tuple[Grid, ...] = (
    (
        "..............................",
        "..............................",
        "........wwwwwwwwwwwwww........",
        "........wwwwwwwwwwwwww........",
        "........wwvwvwvwvwvwww........",
        "........wwwvwvwvwvwvww........",
        "........wwvwvwvwvwvwww........",
        "........wwwvkvwvwkwvww........",
        "........wwvwvwvwvwvwww........",
        "........wwwvwvwvwvwvww........",
        "........wwvwvwvwvwvwww........",
        "........wwwwwwwwwwwwww........",
        ".........wswwwwwwwwsw.........",
        ".........wswwwwwwwwsw.........",
        ".........wswwwwwwwwsw.........",
        ".........wswwwwwwwcccccccc....",
        ".........wswwwwwwwcbbbbbbc....",
        ".........wswwwwwwwcbbbhhbc....",
        ".........wswwwwwwwcbbbbbbc....",
        ".........wswwwwwwwcccccccc....",
        ".........wswwwwwwwwsw.........",
        ".........wswwwwwwwwsw.........",
        ".........wswwwwwwwwsw.........",
        "..........wsww..wsww..........",
        "..........wsww..wsww..........",
        "..........wsww..wsww..........",
        "..........wsww..wsww..........",
        "..........wsww..wsww..........",
        "..........wsww..wsww..........",
        ".........dddddddddddd.........",
        ".........dddddddddddd.........",
        "..............................",
    ),
    (
        "..............................",
        "..............................",
        "........wwwwwwwwwwwwww........",
        "........wwwwwwwwwwwwww........",
        "........wwvwvwvwvwvwww........",
        "........wwwvwvwvwvwvww........",
        "........wwvwvwvwvwvwww........",
        "........wwwvkvwvwkwvww........",
        "........wwvwvwvwvwvwww........",
        "........wwwvwvwvwvwvww........",
        "........wwvwvwvwvwvwww........",
        "........wwwwwwwwwwwwww........",
        ".........wswwwwwwwwsw.........",
        ".........wswwwwwwwwsw.........",
        ".........wswwwwwwwwsw.........",
        ".........wswwwwwwwcccccccc....",
        ".........wswwwwwwwcbbbbbbc....",
        ".........wswwwwwwwcbbbhhbc....",
        ".........wswwwwwwwcbbbbbbc....",
        ".........wswwwwwwwcccccccc....",
        ".........wswwwwwwwwsw.........",
        ".........wswwwwwwwwsw.........",
        ".........wswwwwwwwwsw.........",
        ".........wsww....wsww.........",
        ".........wsww....wsww.........",
        ".........wsww....wsww.........",
        ".........wsww....wsww.........",
        ".........wsww....wsww.........",
        ".........wsww....wsww.........",
        "........dddddd..dddddd........",
        "........dddddd..dddddd........",
        "..............................",
    ),
)

BEE: Grid = (
    "..y..",
    ".yby.",
    "ybbby",
    ".yby.",
    "..y..",
)


class BeekeeperView(MonsterView):
    SPRITES = {
        "beekeeper_walk": SpriteSpec(BEEKEEPER_WALK, BEEKEEPER_PALETTE, outline=True),
    }
    ANCHOR = (15, 31)
    POOF_COLOR = (230, 230, 220)


class BeeView(ProjectileView):
    SPRITES = {
        "bee": SpriteSpec((BEE,), BEE_PALETTE, outline=False),
    }
    PUFF_COLOR = (200, 180, 60)
