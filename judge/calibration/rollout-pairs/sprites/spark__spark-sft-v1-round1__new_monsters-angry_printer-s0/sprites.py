from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

PRINTER_PALETTE: dict[str, RGBA] = {
    "b": (198, 184, 152, 255),  # beige main
    "B": (160, 144, 118, 255),  # dark beige shadow
    "L": (225, 215, 190, 255),  # light highlight
    "d": (60, 60, 64, 255),  # dark grey slot
    "g": (120, 120, 124, 255),  # grey lines
    "w": (245, 245, 240, 255),  # paper white
    "r": (230, 40, 40, 255),  # red error light
}

PAPER_SHEET_PALETTE: dict[str, RGBA] = {
    "w": (245, 245, 240, 255),  # paper white
    "g": (120, 120, 124, 255),  # grey lines
    "b": (200, 200, 190, 255),  # shadow / edge
}

_PRINTER_BODY: Grid = (
    "............................",
    "............................",
    "............................",
    "........wwwwwwwwwwww........",
    "...bbbbbwwgwgwgwgwgwbbbbb...",
    "...bbLLLLLLLLLLLLLLLLLLbb...",
    "...bbLLLLLLLLLLLLLLLLLrrb...",
    "...bbLLLLLLLLLLLLLLLLLrrb...",
    "...bbbbbbbbbbbbbbbbbbbbbb...",
    "...bbddbbbbbbbbbbbbbbbbbb...",
    "...BBBBBBBBBBBBBBBBBBBBBB...",
    "...bbbbbbbbbbbbbbbbbbbbbb...",
    "...bbbdggggggggggggggdbbb...",
    "...bbbdggwwwwwwwwwwggdbbb...",
    "...bbbbbbwwwgwwgwwwbbbbbb...",
    "...bbbbbbwwwgwwgwwwbbbbbb...",
    "...bbbbbbwwwwwwwwwwbbbbbb...",
    "............................",
    "............................",
    "............................",
)

_PRINTER_BODY_OFF: Grid = (
    "............................",
    "............................",
    "............................",
    "........wwwwwwwwwwww........",
    "...bbbbbwwgwgwgwgwgwbbbbb...",
    "...bbLLLLLLLLLLLLLLLLLLbb...",
    "...bbLLLLLLLLLLLLLLLLLLbb...",
    "...bbLLLLLLLLLLLLLLLLLLbb...",
    "...bbbbbbbbbbbbbbbbbbbbbb...",
    "...bbddbbbbbbbbbbbbbbbbbb...",
    "...BBBBBBBBBBBBBBBBBBBBBB...",
    "...bbbbbbbbbbbbbbbbbbbbbb...",
    "...bbbdggggggggggggggdbbb...",
    "...bbbdggwwwwwwwwwwggdbbb...",
    "...bbbbbbwwwgwwgwwwbbbbbb...",
    "...bbbbbbwwwgwwgwwwbbbbbb...",
    "...bbbbbbwwwwwwwwwwbbbbbb...",
    "............................",
    "............................",
    "............................",
)

PAPER_SHEET: Grid = (
    "..........",
    ".wwwwwwww.",
    ".wwwwwwww.",
    ".wggggggw.",
    ".wwwwwwww.",
    ".wggggggw.",
    ".wwwwwwww.",
    ".wggggggw.",
    ".wwwwwwww.",
    ".wggggggw.",
    ".wwwwwwww.",
    "..........",
)


class AngryPrinterView(MonsterView):
    SPRITES = {
        "angry_printer": SpriteSpec((_PRINTER_BODY,), PRINTER_PALETTE, outline=True),
        "angry_printer_off": SpriteSpec((_PRINTER_BODY_OFF,), PRINTER_PALETTE, outline=True),
    }
    ANCHOR = (14, 17)
    POOF_COLOR = (200, 190, 170)


class PaperSheetView(ProjectileView):
    SPRITES = {
        "paper_sheet": SpriteSpec((PAPER_SHEET,), PAPER_SHEET_PALETTE, outline=True),
    }
    PUFF_COLOR = (220, 220, 210)
