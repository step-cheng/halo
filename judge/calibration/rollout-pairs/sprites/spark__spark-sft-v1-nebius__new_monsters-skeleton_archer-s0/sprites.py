from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SKELETON_ARCHER_PALETTE: dict[str, RGBA] = {
    "w": (238, 236, 230, 255),  # bone white
    "b": (200, 198, 184, 255),  # bone shadow
    "d": (170, 168, 152, 255),  # darker shadow
    "h": (58, 58, 68, 255),  # hood dark
    "l": (78, 78, 88, 255),  # hood highlight
    "k": (22, 22, 26, 255),  # eye socket black
    "y": (110, 88, 52, 255),  # bow wood
    "s": (210, 210, 200, 255),  # bow string
    "a": (232, 228, 210, 255),  # arrow shaft pale
    "t": (245, 243, 232, 255),  # bone tip
}

BONE_ARROW_PALETTE: dict[str, RGBA] = {
    "b": (232, 232, 220, 255),  # shaft pale
    "h": (248, 248, 240, 255),  # bone tip
    "f": (210, 200, 180, 255),  # fletching
}

SKELETON_ARCHER_WALK: tuple[Grid, ...] = (
    (
        "......................",
        "......................",
        ".......hhhhhhhh.......",
        "......h.hhhhhh.h......",
        "......hwwkwwkwwh......",
        "......hwwkwwkwwh......",
        "......hwwwwwwwwh......",
        "......hhhhhhhhhh..y...",
        ".......hw.bb.wh..sy...",
        ".....ww.wwbbww.wwsy...",
        ".....ww.w.bb.w.wwsy...",
        ".....ww.wwbbww.wwsy...",
        ".....ww.w.bb.w.wwsy...",
        ".....ww.wwbbww.wwsy...",
        "........w.bb.w...sy...",
        "........w.bb.w...sy...",
        "..........bb.....sy...",
        "........ww..ww....y...",
        "........ww..ww........",
        "........ww..ww........",
        "........ww..ww........",
        "........ww..ww........",
        ".......www..www.......",
        "......................",
    ),
    (
        "......................",
        "......................",
        ".......hhhhhhhh.......",
        "......h.hhhhhh.h......",
        "......hwwkwwkwwh......",
        "......hwwkwwkwwh......",
        "......hwwwwwwwwh......",
        "......hhhhhhhhhh..y...",
        ".......hw.bb.wh..sy...",
        ".....ww.wwbbww.wwsy...",
        ".....ww.w.bb.w.wwsy...",
        ".....ww.wwbbww.wwsy...",
        ".....ww.w.bb.w.wwsy...",
        ".....ww.wwbbww.wwsy...",
        "........w.bb.w...sy...",
        "........w.bb.w...sy...",
        "..........bb.....sy...",
        ".......ww...ww....y...",
        ".......ww...ww........",
        ".......ww...ww........",
        "........ww.ww.........",
        "........ww.ww.........",
        "........ww.ww.........",
        "......................",
    ),
)

_SKELETON_RAISED: Grid = (
    "......................",
    "......................",
    ".......hhhhhhhh.......",
    "......h.hhhhhh.h......",
    "......hwwkwwkwwh......",
    "......hwwkwwkwwh......",
    "......hwwwwwwwwh......",
    "......hhhhhhhhhh..y...",
    ".....ww.hwbb.wh.wwsy..",
    ".....ww.wwbbww.wwsy...",
    ".....ww.w.bb.w.wwsy...",
    ".....ww.wwbbww.wwsy...",
    ".....ww.w.bb.w.wwsy...",
    ".....ww.wwbbww.wwsy...",
    "........w.bb.w...sy...",
    "........w.bb.w...sy...",
    "..........bb.....sy...",
    "........ww..ww....y...",
    "........ww..ww........",
    "........ww..ww........",
    "........ww..ww........",
    "........ww..ww........",
    ".......www..www.......",
    "......................",
)

_SKELETON_DRAWN: Grid = (
    "......................",
    "......................",
    ".......hhhhhhhh.......",
    "......h.hhhhhh.h......",
    "......hwwkwwkwwh......",
    "......hwwkwwkwwh......",
    "......hwwwwwwwwh......",
    "......hhhhhhhhhh..y...",
    ".....ww.hwbb.wh.wwsy..",
    ".....ww.wwbbww.wwsy...",
    ".....ww.w.bb.w.wwsy...",
    ".....ww.w.bb.waasyt...",
    ".....ww.wwbbww.wwsy...",
    ".....ww.wwbbww.wwsy...",
    "........w.bb.w...sy...",
    "........w.bb.w...sy...",
    "..........bb.....sy...",
    "........ww..ww....y...",
    "........ww..ww........",
    "........ww..ww........",
    "........ww..ww........",
    "........ww..ww........",
    ".......www..www.......",
    "......................",
)

BONE_ARROW: Grid = (
    "....f.......h.",
    "bbbbbbbbbbbbhh",
    "....f.......h.",
)


class SkeletonArcherView(MonsterView):
    SPRITES = {
        "skeleton_archer_walk": SpriteSpec(SKELETON_ARCHER_WALK, SKELETON_ARCHER_PALETTE, outline=True),
        "skeleton_archer_raised": SpriteSpec((_SKELETON_RAISED,), SKELETON_ARCHER_PALETTE, outline=True),
        "skeleton_archer_drawn": SpriteSpec((_SKELETON_DRAWN,), SKELETON_ARCHER_PALETTE, outline=True),
    }
    ANCHOR = (11, 23)
    POOF_COLOR = (210, 210, 200)


class BoneArrowView(ProjectileView):
    SPRITES = {
        "bone_arrow": SpriteSpec((BONE_ARROW,), BONE_ARROW_PALETTE, outline=False),
    }
    PUFF_COLOR = (210, 210, 200)
