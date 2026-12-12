from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LUMBERJACK_PALETTE: dict[str, RGBA] = {
    "r": (198, 40, 32, 255),  # bright red plaid
    "R": (142, 28, 24, 255),  # dark red
    "k": (30, 30, 36, 255),  # black plaid lines / hair
    "s": (242, 213, 178, 255),  # skin
    "e": (40, 40, 50, 255),  # eye
    "b": (168, 122, 72, 255),  # beard light
    "B": (110, 78, 40, 255),  # beard dark
    "y": (160, 110, 60, 255),  # axe handle light
    "d": (120, 80, 40, 255),  # axe handle dark
    "a": (192, 200, 212, 255),  # axe head steel
    "A": (228, 236, 244, 255),  # axe head highlight
    "j": (70, 90, 160, 255),  # jeans light
    "J": (50, 70, 130, 255),  # jeans dark
    "o": (90, 60, 30, 255),  # boots
}

LUMBERJACK_CHOP_ARC_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),
    "p": (200, 214, 230, 255),
}

LUMBERJACK_WALK: tuple[Grid, ...] = (
    (
        "................................",
        "................................",
        "................................",
        "................................",
        "............kkkkkkkkk...........",
        "...........kkkkkkkkkkk..........",
        "............sssssssss...........",
        "............ssesssess...........",
        "............BbbbbbbbB...........",
        "............BbbbbbbbB...........",
        "............BbbbbbbbB...........",
        "............BBBBBBBBB...aaaa....",
        ".............BBBBBBB....aaaa....",
        "..........RrRkRrRkRrRk..AAAA....",
        "..........rRrRrRrRrRrRssaaa.....",
        "..........RrRkRrRkRrRkssyd......",
        "..........kRkRkRkRkRkRssyd......",
        "..........RrRkRrRkRrRkssyd......",
        "..........rRrRrRrRrRrRssyd......",
        "..........RrRkRrRkRrRkssyd......",
        "..........kRkRkRkRkRkRssyd......",
        "..........RjJjJjJjJjJk..yd......",
        "...........JjJjJjJjJj...yd......",
        "...........jJjJjJjJjJ...yd......",
        "...........JjJjJjJjJj...yd......",
        "...........jJjJjJjJjJ...yd......",
        "...........JjJjJjJjJj...yd......",
        "............ooo...ooo...........",
        "............ooo...ooo...........",
        "................................",
    ),
    (
        "................................",
        "................................",
        "................................",
        "................................",
        "............kkkkkkkkk...........",
        "...........kkkkkkkkkkk..........",
        "............sssssssss...........",
        "............ssesssess...........",
        "............BbbbbbbbB...........",
        "............BbbbbbbbB...........",
        "............BbbbbbbbB...........",
        "............BBBBBBBBB...aaaa....",
        ".............BBBBBBB....aaaa....",
        "..........RrRkRrRkRrRk..AAAA....",
        "..........rRrRrRrRrRrRssaaa.....",
        "..........RrRkRrRkRrRkssyd......",
        "..........kRkRkRkRkRkRssyd......",
        "..........RrRkRrRkRrRkssyd......",
        "..........rRrRrRrRrRrRssyd......",
        "..........RrRkRrRkRrRkssyd......",
        "..........kRkRkRkRkRkRssyd......",
        "..........RjJjJjJjJjJk..yd......",
        "...........JjJjJjJjJj...yd......",
        "...........jJjJjJjJjJ...yd......",
        "...........JjJjJjJjJj...yd......",
        "...........jJjJjJjJjJ...yd......",
        "...........JjJjJjJjJj...yd......",
        "..............ooooo.............",
        "..............ooooo.............",
        "................................",
    ),
)

LUMBERJACK_RAISE: Grid = (
    "................................",
    "................................",
    "................aaaaaaaaaa......",
    "................AAAAAAAAAA......",
    "............kkkkaaaaaaaaaa......",
    "...........kkkkkkkkkyd..........",
    "............ssssssssyd..........",
    "............ssesssesyd..........",
    "............Bbbbbbbbyd..........",
    "............Bsssssssyds.........",
    "............Bsssssssyds.........",
    "............BssBBBBByds.........",
    ".............ssBBBBByds.........",
    "..........RrRssrRkRryds.........",
    "..........rRrssRrRrRrss.........",
    "..........RrRssrRkRrRss.........",
    "..........kRkRkRkRkRkR..........",
    "..........RrRkRrRkRrRk..........",
    "..........rRrRrRrRrRrR..........",
    "..........RrRkRrRkRrRk..........",
    "..........kRkRkRkRkRkR..........",
    "..........RjJjJjJjJjJk..........",
    "...........JjJjJjJjJj...........",
    "...........jJjJjJjJjJ...........",
    "...........JjJjJjJjJj...........",
    "...........jJjJjJjJjJ...........",
    "...........JjJjJjJjJj...........",
    "............ooo...ooo...........",
    "............ooo...ooo...........",
    "................................",
)

LUMBERJACK_CHOP: Grid = (
    "................................",
    "................................",
    "................................",
    "................................",
    "............kkkkkkkkk...........",
    "...........kkkkkkkkkkk..........",
    "............sssssssss...........",
    "............ssesssess...........",
    "............BbbbbbbbB...........",
    "............BbbbbbbbB...........",
    "............BbbbbbbbB...........",
    "............BBBBBBBBB...........",
    ".............BBBBBBB............",
    "..........RrRkRrRkRrRk..........",
    "..........rRrRrRrRsssss.........",
    "..........RrRkRrRkssssyyd.......",
    "..........kRkRkRkRsssssyydaAaA..",
    "..........RrRkRrRksssss.yydaAa..",
    "..........rRrRrRrRrRrR...yydaA..",
    "..........RrRkRrRkRrRk....AaAa..",
    "..........kRkRkRkRkRkR..........",
    "..........RjJjJjJjJjJk..........",
    "...........JjJjJjJjJj...........",
    "...........jJjJjJjJjJ...........",
    "...........JjJjJjJjJj...........",
    "...........jJjJjJjJjJ...........",
    "...........JjJjJjJjJj...........",
    "............ooo...ooo...........",
    "............ooo...ooo...........",
    "................................",
)

LUMBERJACK_CHOP_ARC: Grid = (
    "pp........",
    "ppp.......",
    ".ppp......",
    "..ppp.....",
    "..www.....",
    "...www....",
    "...www....",
    "....www...",
    "....www...",
    "....www...",
    ".....www..",
    ".....www..",
    ".....www..",
    ".....www..",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    ".....www..",
    ".....www..",
    ".....www..",
    ".....www..",
    "....www...",
    "....www...",
    "....www...",
    "...www....",
    "...www....",
    "..www.....",
    "..ppp.....",
    ".ppp......",
    "ppp.......",
    "pp........",
)


class LumberjackView(MonsterView):
    SPRITES = {
        "lumberjack_walk": SpriteSpec(LUMBERJACK_WALK, LUMBERJACK_PALETTE, outline=True),
        "lumberjack_raise": SpriteSpec((LUMBERJACK_RAISE,), LUMBERJACK_PALETTE, outline=True),
        "lumberjack_chop": SpriteSpec((LUMBERJACK_CHOP,), LUMBERJACK_PALETTE, outline=True),
        "lumberjack_chop_arc": SpriteSpec((LUMBERJACK_CHOP_ARC,), LUMBERJACK_CHOP_ARC_PALETTE, outline=False),
    }
    ANCHOR = (19, 29)
    POOF_COLOR = (160, 110, 60)
