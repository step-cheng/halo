from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

GYM_BRO_PALETTE: dict[str, RGBA] = {
    "s": (222, 180, 140, 255),  # skin
    "d": (180, 140, 110, 255),  # dark skin shadow
    "l": (242, 210, 180, 255),  # light highlight
    "t": (50, 180, 190, 255),  # tiny tank top teal
    "p": (90, 90, 105, 255),  # sweatpants grey
    "h": (220, 45, 45, 255),  # headband red
    "e": (30, 30, 50, 255),  # eye
    "i": (135, 135, 145, 255),  # dumbbell iron
    "b": (45, 45, 50, 255),  # dumbbell handle / outline
    "w": (230, 230, 235, 255),  # shoes
}

GYM_BRO_WALK: tuple[Grid, ...] = (
    (
        "..........................",
        "........slllllllls........",
        "........hhhhhhhhhh........",
        "........hhhhhhhhhh........",
        "........ssessssess........",
        "........ssssddssss........",
        "........ssssssssss........",
        ".......tttttttttttt.......",
        "....slsttttttttttttsls....",
        "....slsttttttttttttsls....",
        "....sssttttttttttttsss....",
        "....sssttttttttttttsssiii.",
        "....sssttttttttttttsbbiii.",
        "....sssttttttttttttsbbiii.",
        ".......tttttttttttt...iii.",
        ".......tttttttttttt.......",
        ".......tttttttttttt.......",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........wwww..wwww........",
        "........wwww..wwww........",
        "..........................",
        "..........................",
    ),
    (
        "..........................",
        "........slllllllls........",
        "........hhhhhhhhhh........",
        "........hhhhhhhhhh........",
        "........ssessssess........",
        "........ssssddssss........",
        "........ssssssssss........",
        ".......tttttttttttt.......",
        "....slsttttttttttttsls....",
        "....slsttttttttttttsls....",
        "....sssttttttttttttsss....",
        "....sssttttttttttttsssiii.",
        "....sssttttttttttttsbbiii.",
        "....sssttttttttttttsbbiii.",
        ".......tttttttttttt...iii.",
        ".......tttttttttttt.......",
        ".......tttttttttttt.......",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        "........pppppppppp........",
        ".......wwww....wwww.......",
        "........wwww..wwww........",
        "..........................",
        "..........................",
    ),
)

GYM_BRO_FLEX: Grid = (
    "..........................",
    "........slllllllls........",
    "........hhhhhhhhhh....iii.",
    "....ss..hhhhhhhhhh..bbiii.",
    "....ss..ssessssess..bbiii.",
    "..sssss.ssssddssss.sssiii.",
    "..sllss.ssssssssss.sllss..",
    "..sllssttttttttttttsllss..",
    "..sssssttttttttttttsssss..",
    ".......tttttttttttt.......",
    ".......tttttttttttt.......",
    ".......tttttttttttt.......",
    ".......tttttttttttt.......",
    ".......tttttttttttt.......",
    ".......tttttttttttt.......",
    ".......tttttttttttt.......",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........wwww..wwww........",
    "........wwww..wwww........",
    "..........................",
    "..........................",
    "..........................",
)

GYM_BRO_SLAM: Grid = (
    "..........................",
    "........slllllllls........",
    "........hhhhhhhhhh........",
    "........hhhhhhhhhh........",
    "........ssessssess........",
    "........ssssddssss........",
    "........ssssssssss........",
    ".......tttttttttttt.......",
    "....ssstttttttttttt.......",
    "....ssstttttttttttt...iiii",
    "....ssstttttttttttt...iiii",
    "....sssttttttttttttsssiiii",
    "....sssttttttttttttslliiii",
    "....sssttttttttttttsssiiii",
    ".......tttttttttttt...iiii",
    ".......tttttttttttt...iiii",
    ".......tttttttttttt...iiii",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........pppppppppp........",
    "........wwww..wwww........",
    "........wwww..wwww........",
    "..........................",
    "..........................",
    "..........................",
)


class GymBroView(MonsterView):
    SPRITES = {
        "gym_bro_walk": SpriteSpec(GYM_BRO_WALK, GYM_BRO_PALETTE, outline=True),
        "gym_bro_flex": SpriteSpec((GYM_BRO_FLEX,), GYM_BRO_PALETTE, outline=True),
        "gym_bro_slam": SpriteSpec((GYM_BRO_SLAM,), GYM_BRO_PALETTE, outline=True),
    }
    ANCHOR = (13, 30)
    POOF_COLOR = (200, 180, 150)
