from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SKELETON_PALETTE: dict[str, RGBA] = {
    "b": (245, 245, 245, 255),
    "d": (210, 210, 210, 255),
    "h": (90, 70, 50, 255),
    "s": (180, 180, 190, 255),
}

BONE_ARROW_PALETTE: dict[str, RGBA] = {
    "b": (245, 245, 240, 255),
    "t": (220, 220, 210, 255),
    "f": (250, 250, 250, 255),
}

SKELETON_WALK: tuple[Grid, ...] = (
    (
        "..........b........b........",
        "...b................b.......",
        "..b..d..d..d..d..b..........",
        ".b......d..d......b.........",
        "b....h..h..h..h....b........",
        ".b....h..h..h..h....b.......",
        "..b..b..........b..b........",
        "...b................b.......",
        "....b..............b........",
    ),
    (
        "..........b........b........",
        "...b................b.......",
        "..b..d..d..d..d..b..........",
        ".b......d..d......b.........",
        "b....h..h..h..h....b........",
        ".b....h..h..h..h....b.......",
        "..b..b..........b..b........",
        "...b................b.......",
        "....b..............b........",
    ),
)

_DRAW: Grid = (
    "..........b........b........",
    "...b................b.......",
    "..b..d..d..d..d..b..........",
    ".b......d..d......b.........",
    "b....h..s..s..s..b........b.",
    ".b....h..s..s..s..b......b..",
    "..b..b..........b..b....b...",
    "...b................b.b.....",
    "....b..............b........",
)

BONE_ARROW: Grid = (
    "f..........b..",
    "ff.........bb.",
    "fbbbbbbbbbbbbb",
    "ff.........bb.",
    "f..........b..",
)


class SkeletonArcherView(MonsterView):
    SPRITES = {
        "skeleton_archer_walk": SpriteSpec(SKELETON_WALK, SKELETON_PALETTE, outline=True),
        "skeleton_archer_draw": SpriteSpec((_DRAW,), SKELETON_PALETTE, outline=True),
    }
    ANCHOR = (12, 21)
    POOF_COLOR = (240, 240, 240)


class BoneArrowView(ProjectileView):
    SPRITES = {
        "bone_arrow": SpriteSpec((BONE_ARROW,), BONE_ARROW_PALETTE, outline=False),
    }
    PUFF_COLOR = (230, 230, 220)
