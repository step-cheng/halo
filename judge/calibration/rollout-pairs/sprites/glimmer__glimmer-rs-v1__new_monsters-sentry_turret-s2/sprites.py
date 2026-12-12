from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

TURRET_PALETTE: dict[str, RGBA] = {
    "p": (130, 80, 180, 255),  # purple metal
    "d": (90, 50, 130, 255),  # dark metal
    "l": (180, 140, 220, 255),  # highlight
    "e": (255, 220, 100, 255),  # glowing eye
}

ARCANE_PALETTE: dict[str, RGBA] = {
    "p": (180, 80, 255, 255),
    "b": (120, 40, 200, 255),
}

_TURRET: Grid = (
    "...............",
    "...............",
    "...............",
    "...............",
    "....ppppppp....",
    "....ppppppp....",
    "....ppppppp....",
    "....pppeppp....",
    "....ppppppp....",
    "....ppppppp....",
    "....ppppppp....",
    ".......p.......",
    "......p.p......",
    ".....p...p.....",
    "....p.....p....",
)

ARCANE_BOLT: Grid = (
    ".....",
    "..p..",
    ".ppp.",
    "..p..",
    ".....",
)


class SentryTurretView(MonsterView):
    SPRITES = {
        "sentry_turret": SpriteSpec((_TURRET,), TURRET_PALETTE, outline=True),
    }
    ANCHOR = (7, 14)
    POOF_COLOR = (180, 100, 200)


class ArcaneBoltView(ProjectileView):
    SPRITES = {
        "arcane_bolt": SpriteSpec((ARCANE_BOLT,), ARCANE_PALETTE, outline=False),
    }
    PUFF_COLOR = (200, 120, 255)
