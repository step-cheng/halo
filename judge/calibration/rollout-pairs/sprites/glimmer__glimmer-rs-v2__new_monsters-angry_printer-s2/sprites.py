from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

PRINTER_PALETTE: dict[str, RGBA] = {
    "b": (210, 190, 150, 255),  # beige body
    "d": (170, 150, 120, 255),  # dark beige
    "r": (220, 40, 40, 255),  # red error light
    "k": (40, 40, 48, 255),  # black details
}

PAPER_PALETTE: dict[str, RGBA] = {
    "w": (250, 250, 245, 255),
    "g": (220, 220, 210, 255),
}

PRINTER_SPRITE: tuple[Grid, ...] = (
    (
        "......................",
        "......bbbbbbbbbb......",
        ".....bbbbbbbrbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        "......................",
        "......................",
    ),
    (
        "......................",
        "......bbbbbbbbbb......",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        ".....bbbbbbbbbbbb.....",
        "......................",
        "......................",
    ),
)

PAPER_SHEET: Grid = (
    "........",
    ".wwwwww.",
    ".w....w.",
    ".w....w.",
    ".w....w.",
    ".wwwwww.",
    "........",
)


class PrinterView(MonsterView):
    SPRITES = {
        "printer": SpriteSpec(PRINTER_SPRITE, PRINTER_PALETTE, outline=True),
    }
    ANCHOR = (11, 15)
    POOF_COLOR = (210, 190, 150)


class PaperSheetView(ProjectileView):
    SPRITES = {
        "paper_sheet": SpriteSpec((PAPER_SHEET,), PAPER_PALETTE, outline=False),
    }
    PUFF_COLOR = (240, 240, 240)
