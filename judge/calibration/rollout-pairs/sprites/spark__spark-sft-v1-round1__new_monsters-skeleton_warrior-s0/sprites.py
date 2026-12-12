from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SKELETON_WARRIOR_PALETTE: dict[str, RGBA] = {
    "H": (112, 124, 140, 255),  # helmet iron
    "h": (82, 90, 108, 255),  # helmet dent / shadow
    "L": (164, 174, 188, 255),  # helmet highlight
    "B": (232, 228, 214, 255),  # bone
    "b": (202, 200, 186, 255),  # bone shadow
    "K": (24, 24, 28, 255),  # eye socket / mouth
    "W": (148, 108, 52, 255),  # shield wood
    "w": (108, 80, 36, 255),  # shield dark wood / rim
    "R": (84, 62, 28, 255),  # shield rim dark
    "M": (138, 142, 154, 255),  # shield boss metal
    "S": (186, 192, 200, 255),  # sword steel
    "s": (128, 134, 144, 255),  # sword dark / chip
    "c": (92, 96, 108, 255),  # chip notch dark
    "d": (60, 66, 78, 255),  # outline helper? actually outline auto
}

SKELETON_WARRIOR_WALK: tuple[Grid, ...] = (
    (
        "........................",
        ".........LHHHHL.........",
        "........HHHHHHHH........",
        ".......HHHHhhHHHH.......",
        ".......HHBBBBBBHH.......",
        ".......HBBKBKBBHH.......",
        "........BBKKBKKB........",
        "........BBBBBBBB........",
        "........BbBBBBbB........",
        "........BbBBBBbB........",
        "......SSBbBBBBbBWWWW....",
        "......SSBbBBBBbBWWWW....",
        ".......SBbBBBBbBWWWW....",
        ".......SBbBBBBbBWWWW....",
        "........SbBBBBsBWWWW....",
        "........SBbBBbBWwWWw....",
        "........SBbBBbBWWWw.....",
        "........SBbBBbBWWW......",
        ".........BbBBbBWW.......",
        ".........BbBBbBWW.......",
        ".........BbbbBB.........",
        ".........B....B.........",
        ".........B....B.........",
        "........BB....BB........",
        "........B......B........",
        "........................",
    ),
    (
        "........................",
        ".........LHHHHL.........",
        "........HHHHHHHH........",
        ".......HHHHhhHHHH.......",
        ".......HHBBBBBBHH.......",
        ".......HBBKBKBBHH.......",
        "........BBKKBKKB........",
        "........BBBBBBBB........",
        "........BbBBBBbB........",
        "........BbBBBBbB........",
        "......SSBbBBBBbBWWWW....",
        "......SSBbBBBBbBWWWW....",
        ".......SBbBBBBbBWWWW....",
        ".......SBbBBBBbBWWWW....",
        "........SbBBBBsBWWWW....",
        "........SBbBBbBWwWWw....",
        "........SBbBBbBWWWw.....",
        "........SBbBBbBWWW......",
        ".........BbBBbBWW.......",
        ".........BbBBbBWW.......",
        ".........BbbbBB.........",
        ".........B....B.........",
        ".........B....B.........",
        "........BB....BB........",
        "........B......B........",
        "........................",
    ),
)

SKELETON_WARRIOR_IDLE: Grid = (
    "........................",
    ".........LHHHHL.........",
    "........HHHHHHHH........",
    ".......HHHHhhHHHH.......",
    ".......HHBBBBBBHH.......",
    ".......HBBKBKBBHH.......",
    "........BBKKBKKB........",
    "........BBBBBBBB........",
    "........BbBBBBbB........",
    "........BbBBBBbB........",
    "......SSBbBBBBbBWWWW....",
    "......SSBbBBBBbBWWWW....",
    ".......SBbBBBBbBWWWW....",
    ".......SBbBBBBbBWWWW....",
    "........SbBBBBsBWWWW....",
    "........SBbBBbBWwWWw....",
    "........SBbBBbBWWWw.....",
    "........SBbBBbBWWW......",
    ".........BbBBbBWW.......",
    ".........BbBBbBWW.......",
    ".........BbbbBB.........",
    ".........B....B.........",
    ".........B....B.........",
    "........BB....BB........",
    "........B......B........",
    "........................",
)

SKELETON_WARRIOR_RAISED: Grid = (
    "................SSS.....",
    ".........LHHHHL.SS......",
    "........HHHHHHHHSS......",
    ".......HHHHhhHHHHs......",
    ".......HHBBBBBBHHs......",
    ".......HBBKBKBBHH.......",
    "........BBKKBKKB........",
    "........BBBBBBBB........",
    "........BbBBBBbB........",
    "........BbBBBBbB........",
    "........BbBBBBbBWWWW....",
    "........BbBBBBbBWWWW....",
    "........BbBBBBbBWWWW....",
    "........BbBBBBbBWWWW....",
    "........BbBBBBbBWWWW....",
    "........BbBBbBWwWWw.....",
    "........BbBBbBWWWw......",
    "........BbBBbBWWW.......",
    ".........BbBBbBWW.......",
    ".........BbBBbBWW.......",
    ".........BbbbBB.........",
    ".........B....B.........",
    ".........B....B.........",
    "........BB....BB........",
    "........B......B........",
    "........................",
)

SKELETON_WARRIOR_SLASH: Grid = (
    "........................",
    ".........LHHHHL.........",
    "........HHHHHHHH........",
    ".......HHHHhhHHHH.......",
    ".......HHBBBBBBHH.......",
    ".......HBBKBKBBHH.......",
    "........BBKKBKKB........",
    "........BBBBBBBB........",
    "........BbBBBBbB........",
    "........BbBBBBbB........",
    "......SSBbBBBBbBWWWW....",
    ".....SSSBbBBBBbBWWWW....",
    "....SSS.BbBBBBbBWWWW....",
    "........BbBBBBbBWWWW....",
    "........BbBBBBbBWWWW....",
    "........BbBBbBWwWWw.....",
    "........BbBBbBWWWw......",
    "........BbBBbBWWW.......",
    ".........BbBBbBWW.......",
    ".........BbBBbBWW.......",
    ".........BbbbBB.........",
    ".........B....B.........",
    ".........B....B.........",
    "........BB....BB........",
    "........B......B........",
    "........................",
)


class SkeletonWarriorView(MonsterView):
    SPRITES = {
        "skeleton_warrior_walk": SpriteSpec(SKELETON_WARRIOR_WALK, SKELETON_WARRIOR_PALETTE, outline=True),
        "skeleton_warrior_idle": SpriteSpec((SKELETON_WARRIOR_IDLE,), SKELETON_WARRIOR_PALETTE, outline=True),
        "skeleton_warrior_raised": SpriteSpec((SKELETON_WARRIOR_RAISED,), SKELETON_WARRIOR_PALETTE, outline=True),
        "skeleton_warrior_slash": SpriteSpec((SKELETON_WARRIOR_SLASH,), SKELETON_WARRIOR_PALETTE, outline=True),
    }
    ANCHOR = (12, 25)
    POOF_COLOR = (200, 200, 190)
