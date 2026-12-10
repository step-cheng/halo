"""The troll's arrow: pixel art, drawn rotated along its flight. No pygame."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from dungeon.render.assets.base import DrawContext, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec
from dungeon.sim.state import Projectile

if TYPE_CHECKING:
    from dungeon.render.canvas import Canvas

ARROW_PALETTE: dict[str, RGBA] = {
    "b": (142, 96, 52, 255),
    "h": (176, 180, 190, 255),
    "f": (214, 208, 196, 255),
}
ARROW: Grid = (  # pointing right
    "f..........h..",
    "ff.........hh.",
    "fbbbbbbbbbbhhh",
    "ff.........hh.",
    "f..........h..",
)


class ArrowView(ProjectileView):
    SPRITES = {"arrow": SpriteSpec((ARROW,), ARROW_PALETTE, outline=False)}
    PUFF_COLOR = (180, 150, 110)

    def draw(self, canvas: Canvas, p: Projectile, ctx: DrawContext) -> None:
        """Rotated to the flight direction; ``p.pos`` is the head, 5.5 px ahead of the centre."""
        d = p.vel.normalized()
        sprite = self.frames["arrow"][0].normal
        canvas.blit_rotated(sprite, p.pos - d * 5.5, math.atan2(d.y, d.x), buckets=32)
