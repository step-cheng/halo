from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SENTRY_PALETTE: dict[str, RGBA] = {
    "p": (100, 60, 130, 255),
    "l": (140, 90, 180, 255),
    "e": (200, 180, 255, 255),
    "m": (120, 120, 130, 255),
}

ARCANE_PALETTE: dict[str, RGBA] = {
    "p": (180, 100, 255, 255),
    "w": (255, 240, 255, 255),
}

_SENTRY_GRID: Grid = (
    "......................",
    "......................",
    ".....ppppppppppppp....",
    ".....plllllllllllp....",
    ".....plllllllllllp....",
    ".....plllllllllllp....",
    ".....plllllllllllp....",
    ".....plllleeellllp....",
    ".....plllleeellllp....",
    ".....plllleeellllp....",
    ".....plllllllllllp....",
    ".....plllllllllllp....",
    ".....plllllllllllp....",
    ".....plllllllllllp....",
    ".....ppppppppppppp....",
    ".......m...m...m......",
    ".......m...m...m......",
    ".......m...m...m......",
    ".......m...m...m......",
    ".......m...m...m......",
)

ARCANE_BOLT: Grid = (
    ".p.",
    "pwp",
    ".p.",
)


class SentryTurretView(MonsterView):
    SPRITES = {
        "sentry_turret": SpriteSpec((_SENTRY_GRID,), SENTRY_PALETTE, outline=True),
    }
    ANCHOR = (11, 18)
    POOF_COLOR = (180, 130, 210)


class ArcaneBoltView(ProjectileView):
    SPRITES = {
        "arcane_bolt": SpriteSpec((ARCANE_BOLT,), ARCANE_PALETTE, outline=False),
    }
    PUFF_COLOR = (180, 120, 255)
