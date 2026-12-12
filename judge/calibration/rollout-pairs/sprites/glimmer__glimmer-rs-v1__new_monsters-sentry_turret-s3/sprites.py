from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SENTRY_PALETTE: dict[str, RGBA] = {
    "p": (130, 60, 180, 255),  # purple metal
    "d": (90, 40, 130, 255),  # dark purple
    "l": (170, 110, 220, 255),  # light purple
    "e": (255, 220, 80, 255),  # glowing eye
    "t": (110, 110, 120, 255),  # tripod metal
}

ARCANE_PALETTE: dict[str, RGBA] = {
    "p": (180, 80, 255, 255),
    "l": (220, 140, 255, 255),
    "w": (255, 255, 255, 255),
}

_SENTRY_TURRET: Grid = (
    "..................",
    ".......ppppp......",
    "......ppppppp.....",
    ".....p...e...p....",
    "....p...lll...p...",
    "....p..lllll..p...",
    ".....p..lll..p....",
    "......p...p...p...",
    ".......t...t......",
    "........t.t.......",
    ".........t........",
    "..................",
    "..................",
    "..................",
    "..................",
    "..................",
    "..................",
    "..................",
)

ARCANE_BOLT: Grid = (
    "..p..",
    ".plp.",
    "plwp.",
    ".plp.",
    "..p..",
)


class SentryTurretView(MonsterView):
    SPRITES = {
        "sentry_turret": SpriteSpec((_SENTRY_TURRET,), SENTRY_PALETTE, outline=True),
    }
    ANCHOR = (9, 9)
    POOF_COLOR = (180, 120, 220)


class ArcaneBoltView(ProjectileView):
    SPRITES = {
        "arcane_bolt": SpriteSpec((ARCANE_BOLT,), ARCANE_PALETTE, outline=False),
    }
    PUFF_COLOR = (200, 120, 255)
