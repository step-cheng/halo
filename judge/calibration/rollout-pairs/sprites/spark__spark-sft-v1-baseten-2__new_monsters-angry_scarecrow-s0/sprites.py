from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

ANGRY_SCARECROW_PALETTE: dict[str, RGBA] = {
    "p": (120, 80, 35, 255),  # post wood
    "d": (90, 60, 25, 255),  # dark post / hat shadow
    "b": (210, 185, 125, 255),  # burlap body
    "B": (180, 160, 110, 255),  # darker burlap / stitching
    "s": (240, 220, 90, 255),  # straw
    "S": (220, 200, 70, 255),  # darker straw
    "h": (85, 55, 30, 255),  # hat brown
    "H": (65, 40, 20, 255),  # hat dark
    "r": (170, 40, 40, 255),  # hat band / angry detail
    "e": (235, 50, 30, 255),  # angry eyes
    "w": (250, 245, 230, 255),  # eye highlight / straw highlight
    "k": (40, 30, 20, 255),  # mouth / stitch
}

STRAW_DART_PALETTE: dict[str, RGBA] = {
    "y": (235, 210, 90, 255),  # straw yellow
    "b": (170, 135, 70, 255),  # shaft darker
    "t": (190, 190, 195, 255),  # tip
    "r": (180, 90, 40, 255),  # fletching tip reddish
}

ANGRY_SCARECROW_STAND: Grid = (
    "............................",
    "..........hhhhhh............",
    "........hhhhhhhhhh..........",
    ".......hhHHHHHHHHhh.........",
    "......hhHHHHHHHHHHhh........",
    "......hhhHHHHHHHhhh.........",
    ".......hhhhhhhhhhhh.........",
    "........hhsssssshhs.........",
    ".......sssssssssssss........",
    "......sssbbsbsbbssss........",
    "......ssbBBBbBBbssss........",
    "......ssbBeBeBBbssss........",
    "......ssbBkkkBBbssss........",
    "......sssbBBBbssbss.........",
    "......sssbsssssbsss.........",
    ".....ssssBsssssBsssss.......",
    ".....sBbbBsssssBbbbss.......",
    ".....sBBBssssssssBBBs.......",
    "......BBBssssssssBBBs.......",
    ".......BssssssssssB.........",
    ".......ssssspssssss.........",
    "........ssspspssss..........",
    "........ssspspssss..........",
    ".........sspppsss...........",
    ".........sspppsss...........",
    "..........sppps.............",
    "..........sppps.............",
    "..........sppps.............",
    "..........sppps.............",
    "..........sppps.............",
    "..........ppppp.............",
    "...........ppp..............",
)

ANGRY_SCARECROW_WINDUP: Grid = (
    "............................",
    "...........hhhhhh...........",
    ".........hhhhhhhhhh.........",
    "........hhHHHHHHHHhh........",
    ".......hhHHHHHHHHHHhh.......",
    ".......hhhHHHHHHHhhh........",
    "........hhhhhhhhhhhh........",
    ".........hhsssssshhs........",
    "........sssssssssssss.......",
    ".......sssbbsbsbbssss.......",
    ".......ssbBBBbBBbssss.......",
    ".......ssbBeBeBBbssss.......",
    ".......ssbBkkkBBbssss.......",
    ".......sssbBBBbssbss........",
    ".......sssbsssssbsss........",
    "......ssssBsssssBsssss......",
    ".....ssBbbBsssssBbbbsss.....",
    ".....sBBBssssssssBBBss......",
    "......BBBssssssssBBBs.......",
    ".......BssssssssssB.........",
    ".......ssssspssssss.........",
    "........ssspspssss..........",
    "........ssspspssss..........",
    ".........sspppsss...........",
    ".........sspppsss...........",
    "..........sppps.............",
    "..........sppps.............",
    "..........sppps.............",
    "..........sppps.............",
    "..........sppps.............",
    "..........ppppp.............",
    "...........ppp..............",
)

ANGRY_SCARECROW_ATTACK: Grid = (
    "............................",
    "..........hhhhhh............",
    "........hhhhhhhhhh..........",
    ".......hhHHHHHHHHhh.........",
    "......hhHHHHHHHHHHhh........",
    "......hhhHHHHHHHhhh.........",
    ".......hhhhhhhhhhhh.........",
    "........hhsssssshhs.........",
    ".......sssssssssssss........",
    "......sssbbsbsbbssss........",
    "......ssbBBBbBBbssss........",
    "......ssbBeBeBBbssss........",
    "......ssbBkkkBBbssss........",
    "......sssbBBBbssbssss.......",
    "......sssbsssssbssss........",
    ".....ssssBsssssBssssss......",
    "....ssBbbBsssssBbbbssss.....",
    "....sBBBssssssssBBBssss.....",
    ".....BBBssssssssBBBsss......",
    "......BssssssssssBsss.......",
    ".......ssssspssssssss.......",
    "........ssspspssss..........",
    "........ssspspssss..........",
    ".........sspppsss...........",
    ".........sspppsss...........",
    "..........sppps.............",
    "..........sppps.............",
    "..........sppps.............",
    "..........sppps.............",
    "..........sppps.............",
    "..........ppppp.............",
    "...........ppp..............",
)

STRAW_DART: Grid = (
    "....y......t.",
    "..yyyy....ttt",
    ".yyyyyyyyyttt",
    "..yyyy....ttt",
    "....y......t.",
)


class AngryScarecrowView(MonsterView):
    SPRITES = {
        "angry_scarecrow_idle": SpriteSpec((ANGRY_SCARECROW_STAND,), ANGRY_SCARECROW_PALETTE, outline=True),
        "angry_scarecrow_windup": SpriteSpec((ANGRY_SCARECROW_WINDUP,), ANGRY_SCARECROW_PALETTE, outline=True),
        "angry_scarecrow_attack": SpriteSpec((ANGRY_SCARECROW_ATTACK,), ANGRY_SCARECROW_PALETTE, outline=True),
    }
    ANCHOR = (14, 31)
    POOF_COLOR = (220, 210, 110)


class StrawDartView(ProjectileView):
    SPRITES = {
        "straw_dart": SpriteSpec((STRAW_DART,), STRAW_DART_PALETTE, outline=False),
    }
    PUFF_COLOR = (220, 200, 100)
