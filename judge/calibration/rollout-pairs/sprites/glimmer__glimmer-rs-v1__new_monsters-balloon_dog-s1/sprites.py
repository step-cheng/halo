from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

BALLOON_PALETTE: dict[str, RGBA] = {
    "b": (255, 120, 160, 255),  # balloon pink
    "h": (255, 220, 230, 255),  # shiny highlight
    "t": (200, 80, 120, 255),  # twisted neck
}

BALLOON_DOG_WALK: tuple[Grid, ...] = (
    (
        "................",
        "....bbbb........",
        "...bhhbbb.......",
        "...bb..bb.......",
        "...bb..bb.......",
        "....bb..bb......",
        ".....tt.........",
        ".....tt.........",
        ".....bb.........",
        "....bbbb........",
        "...bbbbbb.......",
        "....bbbb........",
        "................",
    ),
    (
        "................",
        "....bbbb........",
        "...bhhbbb.......",
        "...bb..bb.......",
        "...bb..bb.......",
        "....bb..bb......",
        ".....tt.........",
        "......tt........",
        ".....bb.........",
        "....bbbb........",
        "...bbbbbb.......",
        "....bbbb........",
        "................",
    ),
)


class BalloonDogView(MonsterView):
    SPRITES = {
        "balloon_dog_walk": SpriteSpec(BALLOON_DOG_WALK, BALLOON_PALETTE, outline=True),
    }
    ANCHOR = (8, 10)
    POOF_COLOR = (255, 180, 200)
