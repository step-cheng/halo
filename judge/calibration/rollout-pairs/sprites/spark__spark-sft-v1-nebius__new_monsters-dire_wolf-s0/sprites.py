from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

DIRE_WOLF_PALETTE: dict[str, RGBA] = {
    "b": (36, 38, 46, 255),  # black fur
    "d": (20, 22, 28, 255),  # darker fur / legs
    "f": (88, 84, 76, 255),  # thick ruff
    "e": (210, 36, 36, 255),  # red eyes
    "s": (186, 96, 96, 255),  # scarred muzzle
    "t": (245, 245, 240, 255),  # teeth
    "n": (20, 20, 22, 255),  # nose
}

DIRE_WOLF_BITE_ARC_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),
    "p": (200, 214, 230, 255),
}

DIRE_WOLF_RUN: tuple[Grid, ...] = (
    (
        "..................................",
        "..................................",
        ".......................b...b......",
        "......................bb...bb.....",
        "...f..................bbbbbbb.....",
        "...ff................bbbbbebb.....",
        "....ffb..............bbbbbbbbb....",
        "....fbbbbbbbbbbbbbbbbbbbbbbbbbn...",
        "....bbbbbbbbbbbbbbbbbbbbbbsst.....",
        "....bbbbbbbbbbbbbbbbbbbbbss.......",
        "....bbdbbbbbbbbbbbbbbssbbb........",
        "....bbdbbbbbbbbbbbbssbbb..........",
        "....bbbbbbbbbbbbbbbbbbbbbd........",
        ".....ddddddddddddddddddddd........",
        "....bbbb.........bbbb.............",
        "...bbbb...........bbbb............",
        "..bbbb.............bbbb...........",
        ".bbbb...............bbbb..........",
        "..................................",
        "..................................",
        "..................................",
        "..................................",
        "..................................",
    ),
    (
        "..................................",
        "..................................",
        ".......................b...b......",
        "......................bb...bb.....",
        "...f..................bbbbbbb.....",
        "...ff................bbbbbebb.....",
        "....ffb..............bbbbbbbbb....",
        "....fbbbbbbbbbbbbbbbbbbbbbbbbbn...",
        "....bbbbbbbbbbbbbbbbbbbbbbsst.....",
        "....bbbbbbbbbbbbbbbbbbbbbss.......",
        "....bbdbbbbbbbbbbbbbbssbbb........",
        "....bbdbbbbbbbbbbbbssbbb..........",
        "....bbbbbbbbbbbbbbbbbbbbbd........",
        ".....ddddddddddddddddddddd........",
        ".......bbbb......bbbb.............",
        ".......bbbb......bbbb.............",
        ".......bbbb......bbbb.............",
        "......bbbbb.....bbbbb.............",
        "..................................",
        "..................................",
        "..................................",
        "..................................",
        "..................................",
    ),
)

DIRE_WOLF_CROUCH: Grid = (
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    ".......................b...b......",
    "......................bb...bb.....",
    "...f..................bbbbbbb.....",
    "...ff................bbbbbebb.....",
    "....ffb..............bbbbbbbbb....",
    "....fbbbbbbbbbbbbbbbbbbbbbbbbbn...",
    "....bbbbbbbbbbbbbbbbbbbbbbsst.....",
    "....bbbbbbbbbbbbbbbbbbbbbss.......",
    "....bbdbbbbbbbbbbbbbbssbbb........",
    "....bbdbbbbbbbbbbbbssbbb..........",
    "....bbbbbbbbbbbbbbbbbbbbbd........",
    ".....ddddddddddddddddddddd........",
    "....bbbb.........bbbb.............",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
)

DIRE_WOLF_BITE: Grid = (
    "..................................",
    "..................................",
    ".......................b...b......",
    "......................bb...bb.....",
    "...f..................bbbbbbb.....",
    "...ff................bbbbbebbb....",
    "....ffb..............bbbbbbbbb....",
    "....fbbbbbbbbbbbbbbbbbbbbbbnbtb...",
    "....bbbbbbbbbbbbbbbbbbbbbbb.......",
    "....bbbbbbbbbbbbbbbbbbbbbtttttt...",
    "....bbbbbbbbbbbbbbbbbbbbbttnb.....",
    "....bbdbbbbbbbbbbbbssbbb..........",
    "....bbbbbbbbbbbbbbbbbbbbbd........",
    ".....ddddddddddddddddddddd........",
    "....bbbb.........bbbb.............",
    "...bbbb...........bbbb............",
    "..bbbb.............bbbb...........",
    ".bbbb...............bbbb..........",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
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
    ANCHOR = (17, 18)
    POOF_COLOR = (60, 60, 70)
