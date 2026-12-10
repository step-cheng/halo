"""Room dressing and UI art: the wall torch and the mouse crosshair. No pygame."""

from __future__ import annotations

from dungeon.render.pixels import RGBA, Grid, SpriteSpec

TORCH_PALETTE: dict[str, RGBA] = {
    "y": (255, 230, 120, 255),
    "o": (250, 150, 40, 255),
    "r": (200, 90, 30, 255),
    "b": (90, 60, 40, 255),
}
_TORCH_BRACKET: Grid = ("..bbbb..", ".bbbbbb.", "...bb...", "...bb...", "...bb...")
TORCH: tuple[Grid, ...] = (
    ("...y....", "...yy...", "..yoy...", "..oooy..", "..ooor..", "...rr...", *_TORCH_BRACKET),
    ("..y.....", "..yy....", ".yoy....", ".oooy...", "..oorr..", "...rr...", *_TORCH_BRACKET),
    ("....y...", "...yy...", "...yoy..", "..yooo..", "..rooo..", "...rr...", *_TORCH_BRACKET),
)

CROSSHAIR_PALETTE: dict[str, RGBA] = {"w": (240, 240, 240, 255), "k": (20, 20, 24, 255)}
_CROSSHAIR_ARM: Grid = ("....kwk....",) * 3
CROSSHAIR: Grid = (
    *_CROSSHAIR_ARM,
    "...........",
    "kkk.....kkk",
    "www.....www",
    "kkk.....kkk",
    "...........",
    *_CROSSHAIR_ARM,
)

SPRITES = {
    "torch": SpriteSpec(TORCH, TORCH_PALETTE, outline=False),
    "crosshair": SpriteSpec((CROSSHAIR,), CROSSHAIR_PALETTE, outline=False),
}
