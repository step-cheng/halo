"""The pistol the hero holds: pixel art and grip. No pygame. Its numbers are PISTOL in config.py."""

from __future__ import annotations

from dungeon.render.assets.base import WeaponView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

PISTOL_PALETTE: dict[str, RGBA] = {
    "g": (120, 128, 146, 255),
    "d": (70, 74, 88, 255),
    "l": (180, 188, 204, 255),
}

PISTOL_ART: Grid = (  # pointing right
    "lllllllllllll.",
    "ggggggggggggdd",
    "gggggggggggg..",
    "gggd.d........",
    "ggd...........",
    "gd............",
)


class PistolView(WeaponView):
    SPRITES = {"pistol": SpriteSpec((PISTOL_ART,), PISTOL_PALETTE, outline=True)}
    GRIP = (1, 4)
