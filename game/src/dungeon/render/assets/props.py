"""Room dressing and UI art: the wall torch and the mouse crosshair. No pygame."""

from __future__ import annotations

from dungeon.render.pixels import RGBA, Grid, SpriteSpec

TORCH_PALETTE: dict[str, RGBA] = {
    "y": (255, 230, 120, 255),
    "o": (250, 150, 40, 255),
    "r": (200, 90, 30, 255),
    "b": (90, 60, 40, 255),
}
TORCH: tuple[Grid, ...] = (
    ("..y..", ".yoy.", ".ooo.", "..r..", ".bbb.", "..b..", "..b.."),
    (".y...", ".yo..", ".oor.", "..r..", ".bbb.", "..b..", "..b.."),
    ("...y.", "..oy.", ".roo.", "..r..", ".bbb.", "..b..", "..b.."),
)

CROSSHAIR_PALETTE: dict[str, RGBA] = {"w": (240, 240, 240, 255), "k": (20, 20, 24, 255)}
CROSSHAIR: Grid = (
    "..kwk..",
    "..kwk..",
    "kk...kk",
    "ww...ww",
    "kk...kk",
    "..kwk..",
    "..kwk..",
)

SPRITES = {
    "torch": SpriteSpec(TORCH, TORCH_PALETTE, outline=False),
    "crosshair": SpriteSpec((CROSSHAIR,), CROSSHAIR_PALETTE, outline=False),
}
