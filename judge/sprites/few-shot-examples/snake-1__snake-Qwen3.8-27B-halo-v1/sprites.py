from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SNAKE_PALETTE: dict[str, RGBA] = {
    "r": (190, 48, 44, 255),  # red body
    "d": (122, 28, 30, 255),  # dark red shadow
    "e": (250, 232, 120, 255),  # eye
    "w": (242, 240, 232, 255),  # wing white
    "s": (198, 194, 182, 255),  # wing shading
    "t": (244, 132, 52, 255),  # tongue
    "f": (255, 186, 64, 255),  # fireball at the mouth
}

FIREBALL_PALETTE: dict[str, RGBA] = {
    "o": (244, 120, 40, 255),
    "y": (255, 208, 80, 255),
    "w": (255, 246, 210, 255),
}

SNAKE_COIL: Grid = (
    "....................",
    "....................",
    "....................",
    "....................",
    ".............ww.....",
    ".....www......ww....",
    "....ws.wwr..........",
    "....wwwrrrrrr.rr....",
    "....rrr.....rrrert..",
    "...rrr...d...rrrt...",
    "...rr..ddddd..rr....",
    "...r..ddrr.dd..r....",
    "..rr.dd.rr..dd.rr...",
    "..rr..dd...dd..r....",
    ".r.rr..ddddd..rr....",
    ".rrrrr...d...rrr....",
    "....rrr.....rrr.....",
    "......rrrrrrr.......",
    ".........r..........",
    "....................",
)

SNAKE_FLY: Grid = (
    "....................",
    "....................",
    "....................",
    "....ww........ww....",
    "...wwww......wwww...",
    "..wswww......wwwsw..",
    "..wwsww......wwsww..",
    "...www........www...",
    "....www.......www...",
    "....................",
    "..............rr....",
    "............rrrrert.",
    "..........rrrrrrr...",
    ".......rrrrr........",
    ".......ddd..........",
    "......rrrr..........",
    "....rr..............",
    "...r................",
    "....................",
    "....................",
)

SNAKE_SPIT: Grid = (
    "....................",
    "....................",
    "....................",
    "....ww........ww....",
    "...wwww......wwww...",
    "..wswww......wwwsw..",
    "..wwsww......wwsww..",
    "...www........www...",
    "....www.......www...",
    "....................",
    "..............rr..f.",
    "............rrrrerff",
    "..........rrrrrrr..f",
    ".......rrrrr........",
    ".......ddd..........",
    "......rrrr..........",
    "....rr..............",
    "...r................",
    "....................",
    "....................",
)

FIREBALL: Grid = (
    "...ooo...",
    "..oyyyo..",
    ".oyywyyo.",
    ".oywwyyo.",
    "oywwwwwyo",
    ".oywwyyo.",
    ".oyywyyo.",
    "..oyyyo..",
    "...ooo...",
)


class SnakeView(MonsterView):
    SPRITES = {
        "snake_coil": SpriteSpec((SNAKE_COIL,), SNAKE_PALETTE, outline=True),
        "snake_fly": SpriteSpec((SNAKE_FLY,), SNAKE_PALETTE, outline=True),
        "snake_spit": SpriteSpec((SNAKE_SPIT,), SNAKE_PALETTE, outline=True),
    }
    ANCHOR = (12, 21)
    POOF_COLOR = (220, 90, 60)


class FireballView(ProjectileView):
    SPRITES = {
        "fireball": SpriteSpec((FIREBALL,), FIREBALL_PALETTE, outline=False),
    }
    PUFF_COLOR = (255, 150, 60)
