from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

GRAVEDIGGER_PALETTE: dict[str, RGBA] = {
    "c": (40, 40, 50, 255),  # dark coat
    "d": (25, 25, 30, 255),  # darker coat
    "l": (80, 80, 90, 255),  # light coat
    "h": (20, 20, 20, 255),  # hat brim
    "e": (220, 200, 160, 255),  # face
    "n": (200, 170, 60, 255),  # lantern
    "s": (110, 90, 70, 255),  # shovel
    "f": (60, 60, 70, 255),  # pants
}

GRAVEDIGGER_WALK: tuple[Grid, ...] = (
    (
        "............",
        "....hhhh....",
        "...hhhhhh...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccn...",
        "..hccccss...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "............",
    ),
    (
        "............",
        "....hhhh....",
        "...hhhhhh...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccn...",
        "..hccccss...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "..hcccccc...",
        "............",
    ),
)

GRAVEDIGGER_GRID: Grid = (
    "............",
    "....hhhh....",
    "...hhhhhh...",
    "..hcccccc...",
    "..hcccccc...",
    "..hcccccc...",
    "..hcccccc...",
    "..hcccccn...",
    "..hccccss...",
    "..hcccccc...",
    "..hcccccc...",
    "..hcccccc...",
    "..hcccccc...",
    "..hcccccc...",
    "..hcccccc...",
    "............",
)


class GravediggerView(MonsterView):
    SPRITES = {
        "gravedigger_walk": SpriteSpec(GRAVEDIGGER_WALK, GRAVEDIGGER_PALETTE, outline=True),
        "gravedigger_windup": SpriteSpec((GRAVEDIGGER_GRID,), GRAVEDIGGER_PALETTE, outline=True),
        "gravedigger_attack": SpriteSpec((GRAVEDIGGER_GRID,), GRAVEDIGGER_PALETTE, outline=True),
    }
    ANCHOR = (6, 14)
    POOF_COLOR = (60, 60, 70)
