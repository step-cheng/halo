from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

BAGPIPER_PALETTE: dict[str, RGBA] = {
    "g": (84, 132, 72, 255),
    "d": (54, 92, 48, 255),
    "l": (124, 170, 100, 255),
    "k": (60, 120, 60, 255),
}

DRONE_PALETTE: dict[str, RGBA] = {
    "w": (240, 240, 255, 255),
    "l": (180, 200, 255, 255),
}

_BAGPIPER_BODY: Grid = (
    "....................",
    "........gggg........",
    ".......gggggg.......",
    "......gggggggg......",
    ".....gggggggggg.....",
    "....gggggggggggg....",
    "....gggggggggggg....",
    "....gggggggggggg....",
    "...gggggggggggggg...",
    "...gggggggggggggg...",
    "...gggggggggggggg...",
    "...gggggggggggggg...",
    "....gggggggggggg....",
    "....gggggggggggg....",
    ".....gggggggggg.....",
    "......gggggggg......",
    ".......gggggg.......",
    "........gggg........",
    "....................",
)

_DRONE_NOTE: Grid = (
    ".....",
    "..w..",
    ".wlw.",
    "..w..",
    ".....",
)


class BagpiperView(MonsterView):
    SPRITES = {
        "bagpiper_walk": SpriteSpec((_BAGPIPER_BODY,), BAGPIPER_PALETTE, outline=True),
    }
    ANCHOR = (10, 18)
    POOF_COLOR = (100, 180, 100)


class DroneNoteView(ProjectileView):
    SPRITES = {
        "drone_note": SpriteSpec((_DRONE_NOTE,), DRONE_PALETTE, outline=False),
    }
    PUFF_COLOR = (200, 220, 255)
