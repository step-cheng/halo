from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

DISCO_VAMPIRE_PALETTE: dict[str, RGBA] = {
    "w": (245, 245, 255, 255),  # white disco suit
    "W": (255, 255, 255, 255),  # bright white fangs / highlight
    "b": (18, 18, 28, 255),  # black pompadour
    "d": (210, 210, 225, 255),  # suit shading / collar edge
    "s": (252, 230, 208, 255),  # pale skin
    "r": (220, 30, 30, 255),  # red eyes / lips
    "k": (50, 50, 60, 255),  # dark outline helper / nose
    "g": (180, 180, 190, 255),  # grey shading for suit folds
}

DISCO_VAMPIRE_RUN: tuple[Grid, ...] = (
    (
        "................................",
        "................................",
        "............bbbbbb..............",
        "...........bbbbbbbb.............",
        "..........bbbbbbbbbb............",
        "..........bbbbbbbbbb............",
        "..........bbssssssbb............",
        "..........bsssrrsssbb...........",
        "..........bssskksssb............",
        "..........bssskksssb............",
        "..........bssswwsssb............",
        "..........bbssssssbb............",
        ".........wwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwdwwwwdwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwww..wwwwww...........",
        "........wwww....wwww............",
        "........wwww....wwww............",
        "........wwww....wwww............",
        ".......wwwww....wwwww...........",
        ".......bbbbb....bbbbb...........",
        "................................",
        "................................",
    ),
    (
        "................................",
        "................................",
        "............bbbbbb..............",
        "...........bbbbbbbb.............",
        "..........bbbbbbbbbb............",
        "..........bbbbbbbbbb............",
        "..........bbssssssbb............",
        "..........bsssrrsssbb...........",
        "..........bssskksssb............",
        "..........bssskksssb............",
        "..........bssswwsssb............",
        "..........bbssssssbb............",
        ".........wwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwdwwwwdwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwwwwwwwwwww...........",
        ".......wwwwww..wwwwww...........",
        "........wwww....wwww............",
        "........wwww....wwww............",
        "........wwww....wwww............",
        ".......wwwww....wwwww...........",
        ".......bbbbb....bbbbb...........",
        "................................",
        "................................",
    ),
)

_WINDUP: Grid = (
    "................................",
    "................................",
    "............bbbbbb..............",
    "...........bbbbbbbb.............",
    "..........bbbbbbbbbb............",
    "..........bbbbbbbbbb............",
    "..........bbssssssbb............",
    "..........bsssrsssb.............",
    "..........bssskksssb............",
    "..........bssskksssb............",
    "..........bsssrrsssb............",
    "..........bbssssssbb............",
    ".........wwwwwwwwwwww...........",
    "........wwwwwwwwwwwwww..........",
    ".......wwwwwwwwwwwwwwww.........",
    ".......wwwdwwwwdwwwww...........",
    ".......wwwwwwwwwwwwww...........",
    "......wwwwwgwwwwgwwwww..........",
    "......wwwwwwwwwwwwwwww..........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwwww..wwwwww...........",
    "........wwww....wwww............",
    "........wwww....wwww............",
    "........wwww....wwww............",
    ".......wwwww....wwwww...........",
    ".......bbbbb....bbbbb...........",
    "................................",
    "................................",
)

_BITE: Grid = (
    "................................",
    "................................",
    "............bbbbbb..............",
    "...........bbbbbbbb.............",
    "..........bbbbbbbbbb............",
    "..........bbbbbbbbbb............",
    "..........bbssssssbb............",
    "..........bsssrrsssbb...........",
    "..........bsskWkWksb............",
    "..........bssWWWWssb............",
    "..........bssskksssb............",
    "..........bbssssssbb............",
    ".........wwwwwwwwwwww...........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwdwwwwdwwwww...........",
    "......wwwwwwwwwwwwwwwww.........",
    ".....wwwwwwwwwwwwwwwwwww........",
    ".....wwwwwwwwwwwwwwwwwww........",
    "......wwwwwwwwwwwwwwwww.........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwwwwwwwwwwww...........",
    ".......wwwwww..wwwwww...........",
    "........wwww....wwww............",
    "........wwww....wwww............",
    "........wwww....wwww............",
    ".......wwwww....wwwww...........",
    ".......bbbbb....bbbbb...........",
    "................................",
    "................................",
)


class DiscoVampireView(MonsterView):
    SPRITES = {
        "disco_vampire_run": SpriteSpec(DISCO_VAMPIRE_RUN, DISCO_VAMPIRE_PALETTE, outline=True),
        "disco_vampire_windup": SpriteSpec((_WINDUP,), DISCO_VAMPIRE_PALETTE, outline=True),
        "disco_vampire_bite": SpriteSpec((_BITE,), DISCO_VAMPIRE_PALETTE, outline=True),
    }
    ANCHOR = (16, 32)
    POOF_COLOR = (220, 210, 240)
