from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

MAGMA_SLIME_PALETTE: dict[str, RGBA] = {
    "c": (70, 60, 55, 255),  # dark cracked crust
    "o": (220, 120, 40, 255),  # glowing orange cracks
    "y": (250, 240, 90, 255),  # bright yellow core
    "e": (255, 255, 240, 255),  # white-hot eyes
}

_MAGMA_SLIME_MOVE_FRAMES: tuple[Grid, ...] = (
    (
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "......cccccccccccc......",
        "......cccccccccccc......",
        "......ccoeooooeocc......",
        "......ccoooooooocc......",
        "......ccooyyyyoocc......",
        "......ccooyyyyoocc......",
        "......ccooyyyyoocc......",
        "......ccooyyyyoocc......",
        "......ccoooooooocc......",
        "......ccoooooooocc......",
        "......cccccccccccc......",
        "......cccccccccccc......",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
    ),
    (
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "......cccccccccccc......",
        "......cccccccccccc......",
        "......ccoeooooeocc......",
        "......ccoooooooocc......",
        "......ccooyyyyoocc......",
        "......ccooyyyyoocc......",
        "......ccooyyyyoocc......",
        "......ccooyyyyoocc......",
        "......ccoooooooocc......",
        "......ccoooooooocc......",
        "......cccccccccccc......",
        "......cccccccccccc......",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
    ),
)

_BASE_GRID: Grid = (
    "........................",
    "........................",
    "........................",
    "........................",
    "........................",
    "........................",
    "......cccccccccccc......",
    "......cccccccccccc......",
    "......ccoeooooeocc......",
    "......ccoooooooocc......",
    "......ccooyyyyoocc......",
    "......ccooyyyyoocc......",
    "......ccooyyyyoocc......",
    "......ccooyyyyoocc......",
    "......ccoooooooocc......",
    "......ccoooooooocc......",
    "......cccccccccccc......",
    "......cccccccccccc......",
    "........................",
    "........................",
    "........................",
    "........................",
    "........................",
    "........................",
)


class MagmaSlimeView(MonsterView):
    SPRITES = {
        "magma_slime_move": SpriteSpec(_MAGMA_SLIME_MOVE_FRAMES, MAGMA_SLIME_PALETTE, outline=True),
        "magma_slime_windup": SpriteSpec((_BASE_GRID,), MAGMA_SLIME_PALETTE, outline=True),
        "magma_slime_erupt": SpriteSpec((_BASE_GRID,), MAGMA_SLIME_PALETTE, outline=True),
    }
    ANCHOR = (12, 12)
    POOF_COLOR = (230, 140, 70)
