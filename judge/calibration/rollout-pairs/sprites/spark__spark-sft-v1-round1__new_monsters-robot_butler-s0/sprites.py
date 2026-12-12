from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

ROBOT_BUTLER_PALETTE: dict[str, RGBA] = {
    "b": (192, 192, 200, 255),  # body silver
    "d": (140, 140, 150, 255),  # dark shading
    "l": (232, 232, 240, 255),  # light highlight
    "r": (200, 30, 30, 255),  # bow tie red
    "k": (40, 40, 50, 255),  # dark detail / outline accent
    "e": (80, 180, 220, 255),  # eye blue
    "t": (220, 220, 230, 255),  # tray silver
    "w": (255, 255, 255, 255),  # eye highlight
}

ROBOT_BUTLER_IDLE: Grid = (
    "..............................",
    "..............................",
    "...........bbbbbbbb...........",
    "..........bbbbbbbbbb..........",
    "..........bbbeeeebbb..........",
    "..........bbbeeeebbb..........",
    "..........bbbbbbbbbb..........",
    "...........bbbbbbbb...........",
    "............rrrrrr............",
    "...........rrrrrrrr...........",
    "..........bbbbbbbbbb..........",
    ".........bbbbbbbbbbbb.........",
    "........bbbbbbbbbbbbbb........",
    "........bbbbttttttbbbb........",
    ".......bbbbbttttttbbbbb.......",
    ".......bbbbbbbbbbbbbbbb.......",
    ".......bbbbbbbbbbbbbbbb.......",
    "......bbbbbbbbbbbbbbbbbb......",
    "......bbbbbbbbbbbbbbbbbb......",
    "......bbbb......bbbbbbb.......",
    "......bbbb......bbbbbbb.......",
    ".......bbb......bbb...........",
    ".......bbb......bbb...........",
    ".......bbb......bbb...........",
    "..............................",
    "..............................",
    "..............................",
    "..............................",
)

ROBOT_BUTLER_WALK: tuple[Grid, ...] = (
    (
        "..............................",
        "..............................",
        "...........bbbbbbbb...........",
        "..........bbbbbbbbbb..........",
        "..........bbbeeeebbb..........",
        "..........bbbeeeebbb..........",
        "..........bbbbbbbbbb..........",
        "...........bbbbbbbb...........",
        "............rrrrrr............",
        "...........rrrrrrrr...........",
        "..........bbbbbbbbbb..........",
        ".........bbbbbbbbbbbb.........",
        "........bbbbbbbbbbbbbb........",
        "........bbbbttttttbbbb........",
        ".......bbbbbttttttbbbbb.......",
        ".......bbbbbbbbbbbbbbbb.......",
        ".......bbbbbbbbbbbbbbbb.......",
        "......bbbbbbbbbbbbbbbbbb......",
        "......bbbbbbbbbbbbbbbbbb......",
        "......bbbb......bbbbbbb.......",
        "......bbbb......bbbbbbb.......",
        ".......bbb......bbb...........",
        ".......bbb......bbb...........",
        ".......bbb......bbb...........",
        "..............................",
        "..............................",
        "..............................",
        "..............................",
    ),
    (
        "..............................",
        "..............................",
        "...........bbbbbbbb...........",
        "..........bbbbbbbbbb..........",
        "..........bbbeeeebbb..........",
        "..........bbbeeeebbb..........",
        "..........bbbbbbbbbb..........",
        "...........bbbbbbbb...........",
        "............rrrrrr............",
        "...........rrrrrrrr...........",
        "..........bbbbbbbbbb..........",
        ".........bbbbbbbbbbbb.........",
        "........bbbbbbbbbbbbbb........",
        "........bbbbttttttbbbb........",
        ".......bbbbbttttttbbbbb.......",
        ".......bbbbbbbbbbbbbbbb.......",
        ".......bbbbbbbbbbbbbbbb.......",
        "......bbbbbbbbbbbbbbbbbb......",
        "......bbbbbbbbbbbbbbbbbb......",
        ".......bbb....bbbbbb..........",
        ".......bbb....bbbbbb..........",
        "........bbb..bbb..............",
        "........bbb..bbb..............",
        "........bbb..bbb..............",
        "..............................",
        "..............................",
        "..............................",
        "..............................",
    ),
)


class RobotButlerView(MonsterView):
    SPRITES = {
        "robot_butler_idle": SpriteSpec((ROBOT_BUTLER_IDLE,), ROBOT_BUTLER_PALETTE, outline=True),
        "robot_butler_walk": SpriteSpec(ROBOT_BUTLER_WALK, ROBOT_BUTLER_PALETTE, outline=True),
    }
    ANCHOR = (15, 24)
    POOF_COLOR = (180, 180, 190)
