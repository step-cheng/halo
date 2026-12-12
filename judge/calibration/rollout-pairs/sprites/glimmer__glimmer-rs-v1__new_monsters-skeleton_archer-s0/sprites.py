from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SKELETON_ARCHER_PALETTE: dict[str, RGBA] = {
    "w": (245, 245, 245, 255),
    "d": (70, 70, 90, 255),
    "b": (130, 90, 50, 255),
}

BONE_ARROW_PALETTE: dict[str, RGBA] = {
    "s": (230, 230, 230, 255),
    "t": (250, 250, 250, 255),
}

_SKELETON_GRID: Grid = (
    "...............",
    "...............",
    ".......w.......",
    "......wdw......",
    "......w.w......",
    ".......w.......",
    "......b.w......",
    ".....b...w.....",
    "......b.w......",
    ".......w.......",
    ".......w.......",
    "......w.w......",
    ".......w.......",
    ".......w.......",
    ".......w.......",
    "......w.w......",
    ".......w.......",
    ".......w.......",
    ".......w.......",
    ".......w.......",
    "...............",
)

BONE_ARROW_GRID: Grid = (
    "t..........s..",
    "tt.........ss.",
    "tsssssssssssst",
    "tt.........ss.",
    "t..........s..",
)


class SkeletonArcherView(MonsterView):
    SPRITES = {
        "skeleton_archer": SpriteSpec((_SKELETON_GRID,), SKELETON_ARCHER_PALETTE, outline=True),
    }
    ANCHOR = (7, 10)
    POOF_COLOR = (240, 240, 240)


class BoneArrowView(ProjectileView):
    SPRITES = {
        "bone_arrow": SpriteSpec((BONE_ARROW_GRID,), BONE_ARROW_PALETTE, outline=False),
    }
    PUFF_COLOR = (210, 210, 210)
