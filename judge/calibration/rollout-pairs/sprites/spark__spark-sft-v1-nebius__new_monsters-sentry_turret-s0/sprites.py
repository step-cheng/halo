from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SENTRY_TURRET_PALETTE: dict[str, RGBA] = {
    "p": (138, 78, 168, 255),  # base purple
    "d": (88, 52, 118, 255),  # dark purple shade
    "l": (188, 130, 218, 255),  # light highlight
    "m": (118, 118, 130, 255),  # metal dark grey trim
    "s": (170, 170, 180, 255),  # metal light highlight
    "y": (255, 240, 90, 255),  # eye glow yellow
    "w": (255, 255, 220, 255),  # eye centre white
    "t": (70, 70, 80, 255),  # tripod leg dark grey
}

ARCANE_BOLT_PALETTE: dict[str, RGBA] = {
    "p": (155, 80, 210, 255),  # outer purple
    "l": (190, 130, 240, 255),  # lighter purple glow
    "w": (255, 255, 255, 255),  # white centre
}

SENTRY_TURRET: Grid = (
    "..................",
    "..................",
    "......pppppp......",
    "....pppppppppp....",
    "....pppppppppp....",
    "....ppplpppppp....",
    "....pppywwyppp....",
    "....pppywwyppp....",
    "....pppppppppp....",
    "....pmm....mmp....",
    "...pmm......mmp...",
    "...m..........m...",
    "..t..m......m..t..",
    "..t.t........t.t..",
    ".t...t......t...t.",
    "..t...t....t...t..",
)

ARCANE_BOLT: Grid = (
    "..p..",
    ".plp.",
    "plwwp",
    ".plp.",
    "..p..",
)


class SentryTurretView(MonsterView):
    SPRITES = {
        "sentry_turret": SpriteSpec((SENTRY_TURRET,), SENTRY_TURRET_PALETTE, outline=True),
    }
    ANCHOR = (9, 16)
    POOF_COLOR = (160, 110, 220)


class ArcaneBoltView(ProjectileView):
    SPRITES = {
        "arcane_bolt": SpriteSpec((ARCANE_BOLT,), ARCANE_BOLT_PALETTE, outline=False),
    }
    PUFF_COLOR = (160, 110, 220)
