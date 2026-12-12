from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

ANGRY_MAILMAN_PALETTE: dict[str, RGBA] = {
    "b": (60, 90, 165, 255),  # blue uniform
    "B": (35, 45, 110, 255),  # dark brim
    "s": (235, 210, 180, 255),  # skin
    "k": (200, 170, 140, 255),  # skin shadow / eyes
    "c": (35, 45, 90, 255),  # cap
    "y": (240, 220, 80, 255),  # button
    "m": (140, 100, 60, 255),  # satchel brown
    "M": (100, 70, 40, 255),  # strap dark brown
    "w": (240, 240, 240, 255),  # white collar / envelope
    "g": (60, 60, 70, 255),  # shoes grey
    "r": (220, 40, 40, 255),  # red stamp on envelope in hand
}

LETTER_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),  # envelope white
    "r": (220, 40, 40, 255),  # red stamp
    "g": (180, 180, 180, 255),  # grey crease lines
}

ANGRY_MAILMAN_WALK: tuple[Grid, ...] = (
    (
        ".........ccccc............",
        "........ccccccc...........",
        ".......ccccccccc..........",
        ".......ccccccccc..........",
        "........BBBBBBBBB.........",
        ".........sssssss..........",
        ".........sskksss..........",
        "..........sssss...........",
        ".......bMbwwwbwwwM........",
        ".....bbbbMbbwwwbMbbb......",
        ".....bbbbbMbybbMbbbb......",
        ".....bbbbbbMbbbbbbMMMMM...",
        ".....bbbbbbbMbbbbbmmmmm...",
        ".....bbbbbbbbbbbbbmmmmm...",
        ".....bbbbbbbybbbbbmmmmm...",
        ".......bbbbbbbbbbbmmmmm...",
        "........bbbbb.bbbbmmmmm...",
        "........bbbbb.bbbbmmmmm...",
        "........bbbbb.bbbb........",
        "........bbbbb.bbbb........",
        "........bbbbb.bbbb........",
        "........bbbbb.bbbb........",
        "........bbbbb.bbbb........",
        "........bbbbb.bbbb........",
        ".......ggggg..ggggg.......",
        "......gggggg.gggggg.......",
        "..........................",
        "..........................",
    ),
    (
        ".........ccccc............",
        "........ccccccc...........",
        ".......ccccccccc..........",
        ".......ccccccccc..........",
        "........BBBBBBBBB.........",
        ".........sssssss..........",
        ".........sskksss..........",
        "..........sssss...........",
        ".......bMbwwwbwwwM........",
        "....bb.bbMbbwwwbMbbb......",
        "....bb.bbbMbybbMbbbb......",
        "....bb.bbbbMbbbbbbMMMMM...",
        "....bb.bbbbbMbbbbbmmmmm...",
        "....bb.bbbbbbbbbbbmmmmm...",
        "....bb.bbbbbybbbbbmmmmm...",
        ".......bbbbbbbbbbbmmmmm...",
        "........bbbbb.bbbbmmmmm...",
        "........bbbbb.bbbbmmmmm...",
        "........bbbbb.bbbb........",
        "........bbbbb.bbbb........",
        "........bbbbb.bbbb........",
        "........bbbbb.bbbb........",
        "........bbbbb.bbbb........",
        "........bbbbb.bbbb........",
        "........ggggg..ggggg......",
        ".......gggggg.gggggg......",
        "..........................",
        "..........................",
    ),
)

ANGRY_MAILMAN_WINDUP: Grid = (
    ".........ccccc............",
    "........ccccccc...........",
    ".......ccccccccc..........",
    "..wwwwwwwwcccccc..........",
    "..wrrwwrrwBBBBBBB.........",
    "..wwwwwwwwssssss..........",
    "....bbb..sskksss..........",
    "....bbb...sssss...........",
    "....bbbbMbwwwbwwwM........",
    "....bbbbbMbbwwwbMbbb......",
    ".......bbbMbybbMbbbb......",
    ".......bbbbMbbbbbbMMMMM...",
    ".......bbbbbMbbbbbmmmmm...",
    ".......bbbbbbbbbbbmmmmm...",
    ".......bbbbbybbbbbmmmmm...",
    ".......bbbbbbbbbbbmmmmm...",
    "........bbbbb.bbbbmmmmm...",
    "........bbbbb.bbbbmmmmm...",
    "........bbbbb.bbbb........",
    "........bbbbb.bbbb........",
    "........bbbbb.bbbb........",
    "........bbbbb.bbbb........",
    "........bbbbb.bbbb........",
    "........bbbbb.bbbb........",
    ".......ggggg..ggggg.......",
    "......gggggg.gggggg.......",
    "..........................",
    "..........................",
)

LETTER: Grid = (
    "wwwwwwwwwwww",
    "wwwwwwwwrrww",
    "wwwwwwwwrrww",
    "wgwwwwwwwwgw",
    "wwggwwwwggww",
    "wwwgggggwwww",
    "wwwwwwwwwwww",
)


class AngryMailmanView(MonsterView):
    SPRITES = {
        "angry_mailman_walk": SpriteSpec(ANGRY_MAILMAN_WALK, ANGRY_MAILMAN_PALETTE, outline=True),
        "angry_mailman_windup": SpriteSpec((ANGRY_MAILMAN_WINDUP,), ANGRY_MAILMAN_PALETTE, outline=True),
    }
    ANCHOR = (13, 26)
    POOF_COLOR = (110, 130, 180)


class LetterView(ProjectileView):
    SPRITES = {
        "letter": SpriteSpec((LETTER,), LETTER_PALETTE, outline=True),
    }
    PUFF_COLOR = (220, 220, 230)
