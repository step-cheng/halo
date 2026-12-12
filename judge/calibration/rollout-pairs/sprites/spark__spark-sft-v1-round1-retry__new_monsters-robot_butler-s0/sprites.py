from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

ROBOT_BUTLER_PALETTE: dict[str, RGBA] = {
    "m": (168, 172, 180, 255),  # main metal
    "d": (110, 114, 126, 255),  # dark metal shadow
    "l": (210, 214, 222, 255),  # highlight
    "k": (42, 46, 58, 255),  # dark detail
    "e": (90, 200, 255, 255),  # eye glow (blue)
    "r": (212, 40, 60, 255),  # bow tie red
    "b": (32, 32, 38, 255),  # bow tie knot / eye pupil
    "s": (218, 220, 226, 255),  # silver tray bright
    "t": (180, 184, 192, 255),  # tray edge / shadow
    "w": (255, 255, 255, 255),  # tray highlight
    "y": (240, 200, 60, 255),  # chest button
}

ROBOT_BUTLER_WALK: tuple[Grid, ...] = (
    (
        "..........................",
        "..........................",
        "..........mmmmmm..........",
        ".........mlllllm..........",
        ".........mlllllm..........",
        "........mdmmmmm.dm........",
        "........mleebleem.........",
        "........mdebbedm..........",
        "........mdddddddm.........",
        "........mmrrrrrmm.........",
        "........mrbrrrbrm.........",
        ".......mmrrrrrrrmm........",
        ".......mlmddddmlmm........",
        "....sssssmlmmmlmsssss.....",
        "....stttsmlylymsmttts.....",
        "....swwssmsssssmsmswws....",
        ".......mmsssssmmm.........",
        ".......mdddddddmm.........",
        ".......mlllllllmm.........",
        ".......mlllllllmm.........",
        ".......mmlllllmmm.........",
        ".......mm.....mm..........",
        ".......mm.....mm..........",
        "......ddd.....ddd.........",
        "......ddd.....ddd.........",
        "......ddd.....ddd.........",
        "......mmm.....mmm.........",
        "..........................",
    ),
    (
        "..........................",
        "..........................",
        "..........mmmmmm..........",
        ".........mlllllm..........",
        ".........mlllllm..........",
        "........mdmmmmm.dm........",
        "........mleebleem.........",
        "........mdebbedm..........",
        "........mdddddddm.........",
        "........mmrrrrrmm.........",
        "........mrbrrrbrm.........",
        ".......mmrrrrrrrmm........",
        ".......mlmddddmlmm........",
        "....sssssmlmmmlmsssss.....",
        "....stttsmlylymsmttts.....",
        "....swwssmsssssmsmswws....",
        ".......mmsssssmmm.........",
        ".......mdddddddmm.........",
        ".......mlllllllmm.........",
        ".......mlllllllmm.........",
        ".......mmlllllmmm.........",
        "......mm.......mm.........",
        "......mm.......mm.........",
        ".....ddd.......ddd........",
        ".....ddd.......ddd........",
        ".....ddd.......ddd........",
        ".....mmm.......mmm........",
        "..........................",
    ),
)

ROBOT_BUTLER_IDLE: Grid = (
    "..........................",
    "..........................",
    "..........mmmmmm..........",
    ".........mlllllm..........",
    ".........mlllllm..........",
    "........mdmmmmm.dm........",
    "........mleebleem.........",
    "........mdebbedm..........",
    "........mdddddddm.........",
    "........mmrrrrrmm.........",
    "........mrbrrrbrm.........",
    ".......mmrrrrrrrmm........",
    ".......mlmddddmlmm........",
    "....sssssmlmmmlmsssss.....",
    "....stttsmlylymsmttts.....",
    "....swwssmsssssmsmswws....",
    ".......mmsssssmmm.........",
    ".......mdddddddmm.........",
    ".......mlllllllmm.........",
    ".......mlllllllmm.........",
    ".......mmlllllmmm.........",
    ".......mm.....mm..........",
    ".......mm.....mm..........",
    "......ddd.....ddd.........",
    "......ddd.....ddd.........",
    "......ddd.....ddd.........",
    "......mmm.....mmm.........",
    "..........................",
)


class RobotButlerView(MonsterView):
    SPRITES = {
        "robot_butler_walk": SpriteSpec(ROBOT_BUTLER_WALK, ROBOT_BUTLER_PALETTE, outline=True),
        "robot_butler_idle": SpriteSpec((ROBOT_BUTLER_IDLE,), ROBOT_BUTLER_PALETTE, outline=True),
    }
    ANCHOR = (13, 27)
    POOF_COLOR = (190, 190, 200)
