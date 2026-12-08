from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SNAKE_PALETTE: dict[str, RGBA] = {
    "r": (196, 34, 44, 255),  # red scales
    "d": (128, 18, 34, 255),  # dark scales
    "l": (232, 78, 66, 255),  # highlight
    "b": (236, 168, 112, 255),  # belly
    "e": (255, 224, 80, 255),  # eye
    "t": (255, 130, 170, 255),  # tongue
    "w": (246, 246, 250, 255),  # wing feathers
    "s": (184, 192, 214, 255),  # wing shade
}

SNAKE_SHADOW_PALETTE: dict[str, RGBA] = {
    "s": (0, 0, 0, 90),
}

FIREBALL_PALETTE: dict[str, RGBA] = {
    "r": (214, 48, 24, 255),  # outer flame
    "o": (248, 128, 28, 255),
    "y": (255, 206, 56, 255),
    "w": (255, 248, 208, 255),  # core
}

SNAKE_COIL: tuple[Grid, ...] = (
    (
        "........................",
        "..............rrrr......",
        ".............rllrrr.....",
        ".............rrrrerrr...",
        ".............rrrrrrrrtt.",
        "..............rrbbb.....",
        "...ww.........rrb.......",
        "...wwww......rrb........",
        "...swwwww....rrb........",
        "....sswwwwwwrrrb........",
        "......sssrrrrrrrrrr.....",
        ".....rrllllllllllllr....",
        "....rrdddddddddddddrr...",
        "...rrrllllllllllllrrr...",
        "..rrrrddddddddddddrrrr..",
        "..rrrrrrrrrrrrrrrrrrrr..",
        ".dd.dddddddddddddddddd..",
        "........................",
    ),
    (
        "........................",
        "........................",
        "..............rrrr......",
        ".............rllrrr.....",
        ".............rrrrerrr...",
        ".............rrrrrrrr...",
        "..............rrbbb.....",
        "...www.......rrb........",
        "...swwwww....rrb........",
        "....sswwwwwwrrrb........",
        "......sssrrrrrrrrrr.....",
        ".....rrrllllllllllrr....",
        "....rrdddddddddddddrr...",
        "...rrllllllllllllllrr...",
        "..rrrdddddddddddddrrrr..",
        "..rrrrrrrrrrrrrrrrrrrr..",
        "..dddddddddddddddddd.dd.",
        "........................",
    ),
)

SNAKE_FLY: tuple[Grid, ...] = (
    (
        "..................................",
        "..................................",
        ".ww............................ww.",
        ".wwww...........rrrr.........wwww.",
        ".swwwww........rllrrr......wwwwws.",
        "..wwwwwww......rrrrerr...wwwwwww..",
        "..swwwwwwww....rrrrrrrrwwwwwwwws..",
        "...swwwwwwwww...rrbbbwwwwwwwwws...",
        "....sswwwwwww..rrbb..wwwwwwwss....",
        "......sswwwww.rrbb...wwwwwss......",
        "........sssww.rrbb...wwsss........",
        "..............rrrbb...............",
        "...............rrrbb..............",
        "................rrrbb.............",
        ".................rrbb.............",
        ".................rrbb.............",
        "................rrbb..............",
        "...............rrbb...............",
        "..............rrr.................",
        "..............rr..................",
        "..............rr..dd..............",
        "...............rrrd...............",
        "................dd................",
        "..................................",
        "..................................",
        "..................................",
    ),
    (
        "..................................",
        "..................................",
        "..................................",
        "................rrrr..............",
        "...............rllrrr.............",
        "...............rrrrerr............",
        "...............rrrrrrrr...........",
        "................rrbbb.............",
        "......wwwwwww..rrbb..wwwwwww......",
        "....wwwwwwwww.rrbb...wwwwwwwww....",
        "...wwwwwwwwww.rrbb...wwwwwwwwww...",
        "..wwwwwsswsww.rrrbb..wwswsswwwww..",
        ".wwwss..s..ss..rrrbb.ss..s..sswww.",
        ".ws.............rrrbb..........sw.",
        ".................rrbb.............",
        ".................rrbb.............",
        "................rrbb..............",
        "...............rrbb...............",
        "..............rrr.................",
        "..............rr..................",
        "..............rr..dd..............",
        "...............rrrd...............",
        "................dd................",
        "..................................",
        "..................................",
        "..................................",
    ),
)

SNAKE_SPIT: Grid = (
    "..................................",
    "..................................",
    ".ww............................ww.",
    ".wwww...........rrrr.........wwww.",
    ".swwwww........rllrrr......wwwwws.",
    "..wwwwwww......rrrrerrr..wwwwwww..",
    "..swwwwwwww....rrrr....wwwwwwwws..",
    "...swwwwwwwww...rrrrrrrwwwwwwws...",
    "....sswwwwwww..rrbb..wwwwwwwss....",
    "......sswwwww.rrbb...wwwwwss......",
    "........sssww.rrbb...wwsss........",
    "..............rrrbb...............",
    "...............rrrbb..............",
    "................rrrbb.............",
    ".................rrbb.............",
    ".................rrbb.............",
    "................rrbb..............",
    "...............rrbb...............",
    "..............rrr.................",
    "..............rr..................",
    "..............rr..dd..............",
    "...............rrrd...............",
    "................dd................",
    "..................................",
    "..................................",
    "..................................",
)

SNAKE_SHADOW: Grid = (
    "....ssssssss....",
    ".ssssssssssssss.",
    "ssssssssssssssss",
    ".ssssssssssssss.",
    "....ssssssss....",
)

FIREBALL: tuple[Grid, ...] = (
    (
        ".....rr.......",
        "....rrrr......",
        "....roooorrr..",
        "...roooooorr..",
        ".rrooyyyyoor..",
        "rrooyywwyyoo..",
        "rrooywwwwyoor.",
        ".rooywwwwyoorr",
        "..ooyywwyyoorr",
        "..rooyyyyoorr.",
        "..rroooooor...",
        "..rrroooor....",
        "......rrrr....",
        ".......rr.....",
    ),
    (
        ".......rr.....",
        "......rrrr....",
        "..rrroooor....",
        "..rroooooor...",
        "..rooyyyyoorr.",
        "..ooyywwyyoorr",
        ".rooywwwwyoorr",
        "rrooywwwwyoor.",
        "rrooyywwyyoo..",
        ".rrooyyyyoor..",
        "...roooooorr..",
        "....roooorrr..",
        "....rrrr......",
        ".....rr.......",
    ),
)


class SnakeView(MonsterView):
    SPRITES = {
        "snake_coil": SpriteSpec(SNAKE_COIL, SNAKE_PALETTE, outline=True),
        "snake_fly": SpriteSpec(SNAKE_FLY, SNAKE_PALETTE, outline=True),
        "snake_spit": SpriteSpec((SNAKE_SPIT,), SNAKE_PALETTE, outline=True),
        "snake_shadow": SpriteSpec((SNAKE_SHADOW,), SNAKE_SHADOW_PALETTE, outline=False),
    }
    ANCHOR = (12, 16)
    POOF_COLOR = (226, 90, 90)


class FireballView(ProjectileView):
    SPRITES = {
        "fireball": SpriteSpec(FIREBALL, FIREBALL_PALETTE, outline=True),
    }
    PUFF_COLOR = (250, 140, 40)
