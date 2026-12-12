from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

GYM_BRO_PALETTE: dict[str, RGBA] = {
    "s": (232, 190, 146, 255),  # skin
    "d": (196, 148, 110, 255),  # dark skin / shadow
    "l": (248, 214, 180, 255),  # highlight
    "k": (48, 38, 36, 255),  # eye
    "h": (220, 40, 60, 255),  # headband red
    "y": (80, 220, 240, 255),  # tank top cyan
    "o": (60, 180, 205, 255),  # tank shadow
    "c": (110, 116, 128, 255),  # sweatpants grey
    "e": (80, 84, 96, 255),  # sweatpants dark stripe
    "b": (90, 94, 104, 255),  # dumbbell dark metal
    "a": (170, 174, 184, 255),  # dumbbell light
    "w": (245, 245, 240, 255),  # shoes white
}

GYM_BRO_WALK: tuple[Grid, ...] = (
    (
        "................................",
        "...........ssssssss.............",
        "..........shhhhhhhs.............",
        ".........ssshhhhhhsss...........",
        ".........sdsssssssds............",
        ".........sdsdskksds.............",
        ".........ssssssssss.............",
        "..........ssssssss..............",
        ".......ssssssssssssssss.........",
        "......ssssssssssssssssss........",
        ".....sssyssssssssssysss.........",
        ".....sssyyyssssssyyysss.........",
        ".....sssyyyssssssyyysss.........",
        ".....sssyyyssssssyyysss.........",
        ".....sssyyyssssssyyysss.........",
        "......ssyyyssssssyyyss..........",
        "....sss....ssssssss....sss......",
        "....sss....ssssssss....sss......",
        "....sss.....ssssss.....sss......",
        "....sss.....ssssss..bbaabba.....",
        ".....ss......ssss...bbaabba.....",
        ".......ccc......ccc.bbaabba.....",
        ".......ccc......ccc.............",
        ".......ccc......ccc.............",
        ".......ccc......ccc.............",
        ".......eee......eee.............",
        ".......eee......eee.............",
        ".......www......www.............",
        ".......www......www.............",
        "................................",
        "................................",
        "................................",
    ),
    (
        "................................",
        "...........ssssssss.............",
        "..........shhhhhhhs.............",
        ".........ssshhhhhhsss...........",
        ".........sdsssssssds............",
        ".........sdsdskksds.............",
        ".........ssssssssss.............",
        "..........ssssssss..............",
        ".......ssssssssssssssss.........",
        "......ssssssssssssssssss........",
        ".....sssyssssssssssysss.........",
        ".....sssyyyssssssyyysss.........",
        ".....sssyyyssssssyyysss.........",
        ".....sssyyyssssssyyysss.........",
        ".....sssyyyssssssyyysss.........",
        "......ssyyyssssssyyyss..........",
        "....sss....ssssssss....sss......",
        "....sss....ssssssss....sss......",
        "....sss.....ssssss.....sss......",
        "....sss.....ssssss..bbaabba.....",
        ".....ss......ssss...bbaabba.....",
        ".......ccc......ccc.bbaabba.....",
        "........ccc....ccc..............",
        "........ccc....ccc..............",
        ".......ccc......ccc.............",
        ".......eee......eee.............",
        ".......eee......eee.............",
        ".......www......www.............",
        ".......www......www.............",
        "................................",
        "................................",
        "................................",
    ),
)

GYM_BRO_FLEX: Grid = (
    "................................",
    "...........ssssssss.............",
    "..........shhhhhhhs.............",
    ".........ssshhhhhhsss...........",
    ".........sdsssssssds............",
    ".........sdsdskksds.............",
    ".........ssssssssss.............",
    "..........ssssssss..............",
    ".......ssssssssssssssss.........",
    "......ssssssssssssssssss........",
    ".....sssyssssssssssysss.........",
    ".....sssyyyssssssyyysss.........",
    ".....sssyyyssssssyyysss.........",
    ".....sssyyyssssssyyysss.........",
    ".....sssyyyssssssyyysss.........",
    "......ssyyyssssssyyyss..........",
    "..sss......ssssssss......sss....",
    ".ssdss....ssssssssss....ssdss...",
    ".sssss....sss....sss....sssss...",
    ".sssss....sss....sss....sssss...",
    "..sss......ssss......sss........",
    ".......ccc......ccc.............",
    ".......ccc......ccc.............",
    ".......ccc......ccc.............",
    ".......ccc......ccc.............",
    ".......eee......eee.............",
    ".......eee......eee.............",
    ".......www......www.............",
    ".......www......www.............",
    "................................",
    "................................",
    "................................",
)

GYM_BRO_SLAM_SIMPLE: Grid = (
    "................................",
    "...........ssssssss.............",
    "..........shhhhhhhs.............",
    ".........ssshhhhhhsss...........",
    ".........sdsssssssds............",
    ".........sdsdskksds.............",
    ".........ssssssssss.............",
    "..........ssssssss..............",
    ".......ssssssssssssssss.........",
    "......ssssssssssssssssss........",
    ".....sssyssssssssssysss.........",
    ".....sssyyyssssssyyysss.........",
    ".....sssyyyssssssyyysss.........",
    ".....sssyyyssssssyyysss.........",
    ".....sssyyyssssssyyysss.........",
    "......ssyyyssssssyyyss..........",
    "....sss....ssssssss....sss......",
    "....sss....ssssssss....sss......",
    "....sss.....ssssss.....bbaabba..",
    "....sss.....ssssss.....bbaabba..",
    ".....ss......ssss......bbaabba..",
    ".......ccc......ccc.............",
    ".......ccc......ccc.............",
    ".......ccc......ccc.............",
    ".......ccc......ccc.............",
    ".......eee......eee.............",
    ".......eee......eee.............",
    ".......www......www.............",
    ".......www......www.............",
    "................................",
    "................................",
    "................................",
)


class GymBroView(MonsterView):
    SPRITES = {
        "gym_bro_walk": SpriteSpec(GYM_BRO_WALK, GYM_BRO_PALETTE, outline=True),
        "gym_bro_flex": SpriteSpec((GYM_BRO_FLEX,), GYM_BRO_PALETTE, outline=True),
        "gym_bro_slam": SpriteSpec((GYM_BRO_SLAM_SIMPLE,), GYM_BRO_PALETTE, outline=True),
    }
    ANCHOR = (16, 31)
    POOF_COLOR = (130, 200, 220)
