from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

FROG_PALETTE: dict[str, RGBA] = {
    "g": (70, 180, 90, 255),  # green body
    "d": (50, 130, 70, 255),  # darker spots / legs
    "y": (255, 245, 180, 255),  # pale yellow throat
    "e": (240, 240, 240, 255),  # eye white
    "p": (30, 30, 30, 255),  # pupil
    "l": (110, 220, 130, 255),  # light green highlight
}

FROG_HOP: tuple[Grid, ...] = (
    (
        "....................",
        "....................",
        "........d..d........",
        ".......dd..dd.......",
        "......g..e..e..g....",
        ".....g..e..e..g.....",
        ".....g...yy..g......",
        "....gg..yyy...gg....",
        "....g.gyyyyy.g.g....",
        ".....ggdddddgg......",
        "......ggggggg.......",
        "....d....d....d.....",
        "....d....d....d.....",
        "....d....d....d.....",
    ),
    (
        "....................",
        "....................",
        "........d..d........",
        ".......dd..dd.......",
        "......g..e..e..g....",
        ".....g..e..e..g.....",
        ".....g...yy..g......",
        "....gg..yyy...gg....",
        "....g.gyyyyy.g.g....",
        ".....ggdddddgg......",
        "......ggggggg.......",
        "......d....d........",
        "....d....d....d.....",
        "....d....d....d.....",
    ),
)


class FrogView(MonsterView):
    SPRITES = {
        "frog_hop": SpriteSpec(FROG_HOP, FROG_PALETTE, outline=True),
    }
    ANCHOR = (10, 12)
    POOF_COLOR = (120, 200, 140)
