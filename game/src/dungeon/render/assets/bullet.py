"""The hero's bullet: pixel art and its short glowing trail. No pygame."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dungeon.render.assets.base import DrawContext, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec
from dungeon.sim.state import Projectile

if TYPE_CHECKING:
    from dungeon.render.canvas import Canvas

BULLET_PALETTE: dict[str, RGBA] = {
    "y": (255, 222, 64, 255),
    "w": (255, 255, 236, 255),
}
BULLET: Grid = ("..y..", ".ywy.", "ywwwy", ".ywy.", "..y..")


class BulletView(ProjectileView):
    SPRITES = {"bullet": SpriteSpec((BULLET,), BULLET_PALETTE, outline=False)}
    PUFF_COLOR = (255, 230, 140)

    def draw(self, canvas: Canvas, p: Projectile, ctx: DrawContext) -> None:
        """Up to 4 fading trail pixels behind the bullet, then the bullet."""
        d = p.vel.normalized()
        trail_len = min(4.0, p.pos.distance_to(p.origin))
        for k in range(1, int(trail_len) + 1):
            shade = 200 - k * 40
            canvas.set_at(p.pos - d * (k + 2), (shade, shade * 4 // 5, 40))
        super().draw(canvas, p, ctx)
