from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

DIRE_WOLF_PALETTE: dict[str, RGBA] = {
    "g": (30, 30, 32, 255),  # fur black
    "d": (15, 15, 18, 255),  # darker fur
    "l": (70, 70, 78, 255),  # ruff light
    "e": (210, 40, 40, 255),  # red eyes
    "t": (245, 245, 240, 255),  # teeth
    "n": (60, 20, 20, 255),  # scarred nose/muzzle
    "s": (120, 30, 30, 255),  # scar
}

DIRE_WOLF_BITE_ARC_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),
    "p": (200, 214, 230, 255),
}

DIRE_WOLF_RUN: tuple[Grid, ...] = (
    (
        "..............................",
        "..............................",
        ".....................d..d.....",
        "....................dd.dd.....",
        "..l.................gggggg....",
        "..dd...............ggggegg....",
        "...dg..............gggggggg...",
        "....gllllllllllllllgggggggggn.",
        "....ggggggggggggggggggggllll..",
        "....ggggggggggggggggggglll....",
        "....gddgggggggggggglllgg......",
        "....gddggggggggggllgggg.......",
        "....dgggggggggggggggggd.......",
        ".....ddddddddddddddddd........",
        ".....ddd.........ddd..........",
        "....ddd...........ddd.........",
        "...ddd.............ddd........",
        "..ddd...............ddd.......",
        "..............................",
        "..............................",
        "..............................",
    ),
    (
        "..............................",
        "..............................",
        ".....................d..d.....",
        "....................dd.dd.....",
        "..l.................gggggg....",
        "..dd...............ggggegg....",
        "...dg..............gggggggg...",
        "....gllllllllllllllgggggggggn.",
        "....ggggggggggggggggggggllll..",
        "....ggggggggggggggggggglll....",
        "....gddgggggggggggglllgg......",
        "....gddggggggggggllgggg.......",
        "....dgggggggggggggggggd.......",
        ".....ddddddddddddddddd........",
        ".......ddd......ddd...........",
        ".......ddd......ddd...........",
        ".......ddd......ddd...........",
        "......dddd.....dddd...........",
        "..............................",
        "..............................",
        "..............................",
    ),
)

DIRE_WOLF_CROUCH: Grid = (
    "..............................",
    "..............................",
    "..............................",
    "..............................",
    "..............................",
    ".....................d..d.....",
    "....................dd.dd.....",
    "..l.................gggggg....",
    "..dd...............ggggegg....",
    "...dg..............gggggggg...",
    "....gllllllllllllllgggggggggn.",
    "....ggggggggggggggggggggllll..",
    "....ggggggggggggggggggglll....",
    "....gddgggggggggggglllgg......",
    "....gddggggggggggllgggg.......",
    "....dgggggggggggggggggd.......",
    ".....ddddddddddddddddd........",
    "....dddd.........dddd.........",
    "..............................",
    "..............................",
    "..............................",
)

DIRE_WOLF_BITE: Grid = (
    "..............................",
    "..............................",
    ".....................d..d.....",
    "....................dd.dd.....",
    "..l.................gggggg....",
    "..dd...............ggggeggg...",
    "...dg..............ggggggggg..",
    "....gllllllllllllllggggggnt.t.",
    "....ggggggggggggggggggg.......",
    "....gggggggggggggggggllllll...",
    "....gggggggggggggggggggt.t....",
    "....gddggggggggggllgggg.......",
    "....dgggggggggggggggggd.......",
    ".....ddddddddddddddddd........",
    ".....ddd.........ddd..........",
    "....ddd...........ddd.........",
    "...ddd.............ddd........",
    "..ddd...............ddd.......",
    "..............................",
    "..............................",
    "..............................",
)

DIRE_WOLF_BITE_ARC: Grid = (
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


class DireWolfView(MonsterView):
    SPRITES = {
        "dire_wolf_run": SpriteSpec(DIRE_WOLF_RUN, DIRE_WOLF_PALETTE, outline=True),
        "dire_wolf_crouch": SpriteSpec((DIRE_WOLF_CROUCH,), DIRE_WOLF_PALETTE, outline=True),
        "dire_wolf_bite": SpriteSpec((DIRE_WOLF_BITE,), DIRE_WOLF_PALETTE, outline=True),
        "dire_wolf_bite_arc": SpriteSpec((DIRE_WOLF_BITE_ARC,), DIRE_WOLF_BITE_ARC_PALETTE, outline=False),
    }
    ANCHOR = (17, 20)
    POOF_COLOR = (190, 190, 200)
