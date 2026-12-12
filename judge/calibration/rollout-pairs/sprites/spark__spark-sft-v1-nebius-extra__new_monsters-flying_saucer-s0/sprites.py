from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

FLYING_SAUCER_PALETTE: dict[str, RGBA] = {
    "s": (192, 196, 208, 255),  # silver
    "l": (222, 226, 232, 255),  # light silver
    "d": (150, 154, 166, 255),  # dark silver
    "g": (50, 200, 90, 255),  # green dome
    "h": (110, 240, 140, 255),  # highlight green
    "r": (255, 60, 60, 255),  # red light
    "y": (255, 230, 50, 255),  # yellow light
    "b": (80, 150, 255, 255),  # blue light
}

ALIEN_ORB_PALETTE: dict[str, RGBA] = {
    "g": (50, 220, 80, 255),  # green outer
    "l": (140, 255, 150, 255),  # light green
    "w": (255, 255, 255, 255),  # white core highlight
    "d": (30, 160, 60, 255),  # dark green
}

FLYING_SAUCER_IDLE: tuple[Grid, ...] = (
    (
        "....................................",
        "....................................",
        "....................................",
        "....................................",
        "..................h.................",
        "..............hghghghgh.............",
        "............hghghghghghgh...........",
        "...........ggggggggggggggg..........",
        "...........ggggggggggggggg..........",
        ".......rlsgggggggggggggggggslr......",
        "......sllllggggggggggggggglllls.....",
        ".....slslslggggggggggggggglslsls....",
        "....ssdssdssgggggggggggggssdssdss...",
        "....sdssdssdssdssdssdssdssdssdssd...",
        "...rdssdssdssdssdssdssdssdssdssdsr..",
        "....ssdssdssdssdssdssdssdssdssdss...",
        "....sdssdssdssdssdssdssdssdssdssd...",
        ".....ssdssdssdssdssdssdssdssdssd....",
        "......dssdssdssdssdssdssdssdssd.....",
        ".......rdssdssdssdssdssdssdssr......",
        "...........ssdssdssdssdssd..........",
        "..................r.................",
        "....................................",
        "....................................",
    ),
    (
        "....................................",
        "....................................",
        "....................................",
        "....................................",
        "..................h.................",
        "..............hghghghgh.............",
        "............hghghghghghgh...........",
        "...........ggggggggggggggg..........",
        "...........ggggggggggggggg..........",
        ".......ylsgggggggggggggggggsly......",
        "......sllllggggggggggggggglllls.....",
        ".....slslslggggggggggggggglslsls....",
        "....ssdssdssgggggggggggggssdssdss...",
        "....sdssdssdssdssdssdssdssdssdssd...",
        "...ydssdssdssdssdssdssdssdssdssdsy..",
        "....ssdssdssdssdssdssdssdssdssdss...",
        "....sdssdssdssdssdssdssdssdssdssd...",
        ".....ssdssdssdssdssdssdssdssdssd....",
        "......dssdssdssdssdssdssdssdssd.....",
        ".......ydssdssdssdssdssdssdssy......",
        "...........ssdssdssdssdssd..........",
        "..................y.................",
        "....................................",
        "....................................",
    ),
    (
        "....................................",
        "....................................",
        "....................................",
        "....................................",
        "..................h.................",
        "..............hghghghgh.............",
        "............hghghghghghgh...........",
        "...........ggggggggggggggg..........",
        "...........ggggggggggggggg..........",
        ".......blsgggggggggggggggggslb......",
        "......sllllggggggggggggggglllls.....",
        ".....slslslggggggggggggggglslsls....",
        "....ssdssdssgggggggggggggssdssdss...",
        "....sdssdssdssdssdssdssdssdssdssd...",
        "...bdssdssdssdssdssdssdssdssdssdsb..",
        "....ssdssdssdssdssdssdssdssdssdss...",
        "....sdssdssdssdssdssdssdssdssdssd...",
        ".....ssdssdssdssdssdssdssdssdssd....",
        "......dssdssdssdssdssdssdssdssd.....",
        ".......bdssdssdssdssdssdssdssb......",
        "...........ssdssdssdssdssd..........",
        "..................b.................",
        "....................................",
        "....................................",
    ),
)

ALIEN_ORB: Grid = (
    "..ggg..",
    ".ggggg.",
    ".ggwgg.",
    "ggwwwgg",
    ".ggwgg.",
    ".ggggg.",
    "..ggg..",
)


class FlyingSaucerView(MonsterView):
    SPRITES = {
        "flying_saucer": SpriteSpec(FLYING_SAUCER_IDLE, FLYING_SAUCER_PALETTE, outline=True),
    }
    ANCHOR = (18, 22)
    POOF_COLOR = (180, 190, 200)


class AlienOrbView(ProjectileView):
    SPRITES = {
        "alien_orb": SpriteSpec((ALIEN_ORB,), ALIEN_ORB_PALETTE, outline=True),
    }
    PUFF_COLOR = (80, 220, 100)
