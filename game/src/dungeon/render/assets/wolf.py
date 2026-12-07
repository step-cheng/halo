"""The wolf: pixel art, which frame to show, its bite arc and debug hitbox. No pygame.

The closest template for a new melee monster: copy this file and register the view in registry.py.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from dungeon.geometry import Vec2
from dungeon.render.assets.base import DrawContext, MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec
from dungeon.sim.ai.wolf import bite_hitbox, wolf_attack_config
from dungeon.sim.state import AttackPhase, Monster

if TYPE_CHECKING:
    from dungeon.render.canvas import Canvas

WOLF_PALETTE: dict[str, RGBA] = {
    "g": (128, 134, 146, 255),  # fur
    "d": (88, 92, 104, 255),  # darker fur
    "l": (170, 176, 186, 255),  # light fur
    "e": (238, 206, 90, 255),  # eye
    "t": (245, 245, 240, 255),  # teeth
}

_WOLF_TOP: Grid = (
    "....................",
    "..............d.d...",
    ".............ggggg..",
    "..d..........gggeg..",
    "...d.........gggggg.",
    "....gllllllllgggg...",
    "....ggggggggggggg...",
    "....dggggggggggd....",
    ".....dddddddddd.....",
)

WOLF_RUN: tuple[Grid, ...] = (
    (
        *_WOLF_TOP,
        "....dd......dd......",
        "...dd........dd.....",
        "..dd..........dd....",
        "....................",
        "....................",
    ),
    (
        *_WOLF_TOP,
        ".....dd....dd.......",
        ".....dd....dd.......",
        ".....dd....dd.......",
        "....................",
        "....................",
    ),
)

WOLF_CROUCH: Grid = (
    "....................",
    "....................",
    "....................",
    "..............d.d...",
    ".d...........ggggg..",
    "..dd.........gggeg..",
    "....gllllllllgggggg.",
    "....ggggggggggggg...",
    "....dggggggggggd....",
    ".....dddddddddd.....",
    "....ddd.....ddd.....",
    "....................",
    "....................",
    "....................",
)

WOLF_BITE: Grid = (
    "....................",
    "..............d.d...",
    ".............ggggg..",
    "..d..........gggegg.",
    "...d.........ggggggg",
    "....gllllllllggg.t.t",
    "....gggggggggggg....",
    "....dggggggggggggggg",
    ".....dddddddddd.t.t.",
    "...dd........dd.....",
    "..dd...........dd...",
    "....................",
    "....................",
    "....................",
)


class WolfView(MonsterView):
    SPRITES = {
        "wolf_run": SpriteSpec(WOLF_RUN, WOLF_PALETTE, outline=True),
        "wolf_crouch": SpriteSpec((WOLF_CROUCH,), WOLF_PALETTE, outline=True),
        "wolf_bite": SpriteSpec((WOLF_BITE,), WOLF_PALETTE, outline=True),
    }
    ANCHOR = (10, 12)
    POOF_COLOR = (190, 190, 200)

    def frame(self, m: Monster, ctx: DrawContext) -> tuple[str, int]:
        if m.attack_phase is AttackPhase.WINDUP:
            return "wolf_crouch", 0
        if m.attack_phase is AttackPhase.ACTIVE:
            return "wolf_bite", 0
        if m.attack_phase is AttackPhase.MOVE and m.vel.length_sq() > 25.0:
            return "wolf_run", int(ctx.anim_time * 9 + m.id) % len(WOLF_RUN)
        return "wolf_run", 1

    def draw_extras(self, canvas: Canvas, m: Monster, ctx: DrawContext) -> None:
        """A white arc at the mouth while the bite is active."""
        if m.attack_phase is not AttackPhase.ACTIVE:
            return
        a = wolf_attack_config(ctx.cfg.monster(m.kind))
        mx, my = a.mouth_offset
        center = Vec2(m.pos.x + mx, m.pos.y + my) + m.facing * (a.bite_reach - 2)
        angle = math.atan2(-m.facing.y, m.facing.x)  # pygame arcs use y-up angles
        canvas.arc((255, 255, 255), center, 14, angle - 1.0, angle + 1.0, 2)

    def draw_debug(self, canvas: Canvas, m: Monster, ctx: DrawContext) -> None:
        if m.attack_phase is AttackPhase.ACTIVE:
            canvas.box(bite_hitbox(m, wolf_attack_config(ctx.cfg.monster(m.kind))), (255, 50, 50))
