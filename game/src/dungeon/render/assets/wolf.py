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
    "n": (40, 40, 48, 255),  # nose
}

_WOLF_TOP: Grid = (
    "..............................",
    "..............................",
    ".....................d..d.....",
    "....................dd.dd.....",
    "..l.................gggggg....",
    "..dd...............ggggegg....",
    "...dg..............gggggggg...",
    "....gllllllllllllllgggggggggn.",
    "....ggggggggggggggggggggllll..",
    "....ggggggggggggggggggglll....",
    "....gddgggggggggggglllgg......",
    "....gddggggggggggllgggg.......",
    "....dgggggggggggggggggd.......",
    ".....ddddddddddddddddd........",
)

_WOLF_LEGS_STRETCHED: Grid = (
    ".....ddd.........ddd..........",
    "....ddd...........ddd.........",
    "...ddd.............ddd........",
    "..ddd...............ddd.......",
    "..............................",
    "..............................",
    "..............................",
)

_WOLF_LEGS_GATHERED: Grid = (
    ".......ddd......ddd...........",
    ".......ddd......ddd...........",
    ".......ddd......ddd...........",
    "......dddd.....dddd...........",
    "..............................",
    "..............................",
    "..............................",
)

WOLF_RUN: tuple[Grid, ...] = ((*_WOLF_TOP, *_WOLF_LEGS_STRETCHED), (*_WOLF_TOP, *_WOLF_LEGS_GATHERED))

WOLF_CROUCH: Grid = (
    *("." * 30,) * 5,
    *_WOLF_TOP[2:],
    "....dddd.........dddd.........",
    *("." * 30,) * 3,
)

WOLF_BITE: Grid = (
    *_WOLF_TOP[:5],
    "..dd...............ggggeggg...",
    "...dg..............ggggggggg..",
    "....gllllllllllllllggggggnt.t.",
    "....ggggggggggggggggggg.......",
    "....gggggggggggggggggllllll...",
    "....gggggggggggggggggggt.t....",
    *_WOLF_TOP[11:],
    *_WOLF_LEGS_STRETCHED,
)

WOLF_BITE_ARC_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),  # arc
    "p": (200, 214, 230, 255),  # fading tips
}

WOLF_BITE_ARC: Grid = (  # pointing right
        "pp........",
        "ppp.......",
        ".ppp......",
        "..ppp.....",
        "..www.....",
        "...www....",
        "...www....",
        "....www...",
        "....www...",
        "....www...",
        ".....www..",
        ".....www..",
        ".....www..",
        ".....www..",
        "......www.",
        "......www.",
        "......www.",
        "......www.",
        "......www.",
        "......www.",
        "......www.",
        "......www.",
        "......www.",
        ".....www..",
        ".....www..",
        ".....www..",
        ".....www..",
        "....www...",
        "....www...",
        "....www...",
        "...www....",
        "...www....",
        "..www.....",
        "..ppp.....",
        ".ppp......",
        "ppp.......",
        "pp........",
)


class WolfView(MonsterView):
    SPRITES = {
        "wolf_run": SpriteSpec(WOLF_RUN, WOLF_PALETTE, outline=True),
        "wolf_crouch": SpriteSpec((WOLF_CROUCH,), WOLF_PALETTE, outline=True),
        "wolf_bite": SpriteSpec((WOLF_BITE,), WOLF_PALETTE, outline=True),
        "wolf_bite_arc": SpriteSpec((WOLF_BITE_ARC,), WOLF_BITE_ARC_PALETTE, outline=False),
    }
    ANCHOR = (15, 18)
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
        """While the bite is active, the bite arc just in front of it, turned to the facing."""
        if m.attack_phase is not AttackPhase.ACTIVE:
            return
        a = wolf_attack_config(ctx.cfg.monster(m.kind))
        mx, my = a.mouth_offset
        center = Vec2(m.pos.x + mx, m.pos.y + my) + m.facing * (a.bite_reach + 13.5)
        arc = self.frames["wolf_bite_arc"][0].normal
        canvas.blit_rotated(arc, center, math.atan2(m.facing.y, m.facing.x), buckets=32)

    def draw_debug(self, canvas: Canvas, m: Monster, ctx: DrawContext) -> None:
        if m.attack_phase is AttackPhase.ACTIVE:
            canvas.box(bite_hitbox(m, wolf_attack_config(ctx.cfg.monster(m.kind))), (255, 50, 50))
