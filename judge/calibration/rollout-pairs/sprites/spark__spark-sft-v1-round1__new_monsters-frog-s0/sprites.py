from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

FROG_PALETTE: dict[str, RGBA] = {
    "g": (84, 162, 78, 255),  # main green
    "d": (48, 105, 46, 255),  # darker spots / shading
    "l": (138, 208, 124, 255),  # highlight on back
    "y": (244, 236, 150, 255),  # pale yellow throat / belly
    "e": (255, 255, 240, 255),  # eye white
    "k": (28, 32, 28, 255),  # pupil / nostril
    "w": (255, 255, 255, 255),  # eye shine
}

FROG_BODY: Grid = (
    "....................",
    ".......eee..........",
    "......eweke.........",
    "......eekeeg........",
    ".....gggggggg.......",
    "....gglggggggggg....",
    "...ggggdggggggggk...",
    "..ggggggggggggggg...",
    "..gyyyyggggdggyg....",
    "..gyyyyggggggdg.....",
    "...gggggggggggg.....",
    "...ggggddgggg.......",
    "....gg...ggg.gg.....",
    "...gg....gg..gg.....",
    "....................",
)

FROG_HOP: tuple[Grid, ...] = (
    (
        "....................",
        ".......eee..........",
        "......eweke.........",
        "......eekeeg........",
        ".....gggggggg.......",
        "....gglggggggggg....",
        "...ggggdggggggggk...",
        "..ggggggggggggggg...",
        "..gyyyyggggdggyg....",
        "..gyyyyggggggdg.....",
        "...gggggggggggg.....",
        "....gggdggg.........",
        "...ggg...gggggg.....",
        "..gg.....gg..gg.....",
        "....................",
    ),
    (
        "....................",
        ".......eee..........",
        "......eweke.........",
        "......eekeeg........",
        ".....gggggggg.......",
        "....gglggggggggg....",
        "...ggggdggggggggk...",
        "..ggggggggggggggg...",
        "..gyyyyggggdggyg....",
        "..gyyyyggggggdg.....",
        "...gggggggggggg.....",
        "...ggggddgggg.......",
        "....gg...ggg.gg.....",
        "...gg....gg..gg.....",
        "....................",
    ),
)


class FrogView(MonsterView):
    SPRITES = {
        "frog_idle": SpriteSpec((FROG_BODY,), FROG_PALETTE, outline=True),
        "frog_hop": SpriteSpec(FROG_HOP, FROG_PALETTE, outline=True),
    }
    ANCHOR = (10, 13)
    POOF_COLOR = (150, 210, 140)
