from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SENTRY_PALETTE: dict[str, RGBA] = {
    "p": (128, 80, 180, 255),
    "e": (220, 255, 200, 255),
}

ARCANE_PALETTE: dict[str, RGBA] = {
    "p": (180, 100, 255, 255),
    "b": (120, 50, 200, 255),
}

_SENTRY_GRID: Grid = (
    "...................",
    "...................",
    "...................",
    "....ppppppppppp....",
    "....ppppppppppp....",
    "....ppppppppppp....",
    "....ppppppppppp....",
    "....pppppeppppp....",
    "....ppppppppppp....",
    "....ppppppppppp....",
    "....ppppppppppp....",
    "....ppppppppppp....",
    "......p..p..p......",
    ".....pp..p..pp.....",
    ".....pp..p..pp.....",
    ".....pp..p..pp.....",
    ".....pp..p..pp.....",
    ".....pp..p..pp.....",
    "...................",
    "...................",
    "...................",
    "...................",
    "...................",
)

ARCANE_BOLT: Grid = (
    "..p..",
    ".ppp.",
    "pbpbp",
    ".ppp.",
    "..p..",
)


class SentryTurretView(MonsterView):
    SPRITES = {
        "sentry_turret": SpriteSpec((_SENTRY_GRID,), SENTRY_PALETTE, outline=True),
    }
    ANCHOR = (9, 20)
    POOF_COLOR = (180, 120, 220)


class ArcaneBoltView(ProjectileView):
    SPRITES = {
        "arcane_bolt": SpriteSpec((ARCANE_BOLT,), ARCANE_PALETTE, outline=False),
    }
    PUFF_COLOR = (200, 150, 255)
