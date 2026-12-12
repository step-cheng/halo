from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SKELETON_WARRIOR_PALETTE: dict[str, RGBA] = {
    "b": (232, 228, 210, 255),  # bone light
    "c": (210, 205, 185, 255),  # bone mid
    "k": (170, 165, 145, 255),  # bone dark / shadow
    "h": (142, 150, 158, 255),  # helmet iron
    "d": (112, 120, 130, 255),  # helmet dark
    "e": (172, 180, 188, 255),  # helmet highlight
    "q": (90, 100, 110, 255),  # dent shadow
    "w": (166, 124, 68, 255),  # shield wood light
    "u": (138, 102, 54, 255),  # shield wood mid
    "o": (110, 84, 44, 255),  # shield wood dark / rim
    "s": (202, 212, 222, 255),  # sword steel bright
    "t": (160, 170, 182, 255),  # sword steel dark / chipped
    "y": (60, 60, 70, 255),  # eye socket / helmet dent dark
    "f": (190, 180, 165, 255),  # feet bone alternate
}

SKELETON_SLASH_ARC_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),
    "p": (210, 220, 230, 255),
}

SKELETON_WARRIOR_WALK: tuple[Grid, ...] = (
    (
        "......................",
        ".......hhhhhh.........",
        "......hheeeehh........",
        "......hhy..yhh........",
        "......hhhqqhhh........",
        ".......hhhhhh.........",
        ".......bbbbbb.........",
        ".......bbyybb.........",
        "......bbb..bbb........",
        "......bcc..ccbooo.....",
        ".....sbck..kcowwwo....",
        ".....sbcc..ccowwwo....",
        ".....s.bbbbbbowwwo....",
        ".....s.b....bowwwo....",
        ".....t.b....bowwwo....",
        ".....s.b....b.ooo.....",
        ".....sbb....bb........",
        ".....sbb....bb........",
        ".....dff....ff........",
        ".....h................",
        "......................",
        "......................",
    ),
    (
        "......................",
        ".......hhhhhh.........",
        "......hheeeehh........",
        "......hhy..yhh........",
        "......hhhqqhhh........",
        ".......hhhhhh.........",
        ".......bbbbbb.........",
        ".......bbyybb.........",
        "......bbb..bbb........",
        "......bcc..ccbooo.....",
        ".....sbck..kcowwwo....",
        ".....sbcc..ccowwwo....",
        ".....s.bbbbbbowwwo....",
        ".....s.b....bowwwo....",
        ".....t.b....bowwwo....",
        ".....sbb....bbooo.....",
        ".....sbb....bb........",
        ".....s.b....b.........",
        ".....dff....ff........",
        ".....h................",
        "......................",
        "......................",
    ),
)

SKELETON_WARRIOR_WINDUP: Grid = (
    "......................",
    ".......hhhshh.........",
    "......hheesehh........",
    "......hhy.syhh........",
    "......hhhqshhh........",
    ".......hhhthh.........",
    ".......bbbsbb.........",
    ".......bbysbb.........",
    "......bbb.sbbb........",
    ".....bbcc.hccbb.......",
    ".....bbck.dkcbbooo....",
    "......bcc..ccbowwwo...",
    ".......bbbbbb.owwwo...",
    ".......b....b.owwwo...",
    ".......b....b.owwwo...",
    ".......b....b.owwwo...",
    "......bb....bb.ooo....",
    "......bb....bb........",
    "......ff....ff........",
    "......................",
    "......................",
    "......................",
)

SKELETON_WARRIOR_SLASH: Grid = (
    "......................",
    ".......hhhhhh.........",
    "......hheeeehh........",
    "......hhy..yhh........",
    "......hhhqqhhh........",
    ".......hhhhhh.........",
    ".......bbbbbb.........",
    ".......bbyybb.........",
    "......bbb..bbb........",
    "......bcc..ccbooo.....",
    "......bck..kcowwwo....",
    "......bcc..ssssstsss..",
    ".......bbbbbhhhhwo....",
    ".......b....bowwwo....",
    ".......b....bowwwo....",
    ".......b....b.ooo.....",
    "......bb....bb........",
    "......bb....bb........",
    "......ff....ff........",
    "......................",
    "......................",
    "......................",
)

SKELETON_SLASH_ARC: Grid = (
    "....www....",
    "..ww...ww..",
    ".ww.....ww.",
    ".w.......w.",
    "p.........p",
)


class SkeletonWarriorView(MonsterView):
    SPRITES = {
        "skeleton_warrior_walk": SpriteSpec(SKELETON_WARRIOR_WALK, SKELETON_WARRIOR_PALETTE, outline=True),
        "skeleton_warrior_windup": SpriteSpec((SKELETON_WARRIOR_WINDUP,), SKELETON_WARRIOR_PALETTE, outline=True),
        "skeleton_warrior_slash": SpriteSpec((SKELETON_WARRIOR_SLASH,), SKELETON_WARRIOR_PALETTE, outline=True),
        "skeleton_warrior_slash_arc": SpriteSpec((SKELETON_SLASH_ARC,), SKELETON_SLASH_ARC_PALETTE, outline=False),
    }
    ANCHOR = (11, 21)
    POOF_COLOR = (200, 200, 190)
