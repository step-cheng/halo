"""The troll: pixel art (body, bow poses), which frame to show and its debug aim lines. No pygame.

The closest template for a new ranged monster: copy this file and register the view in registry.py.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dungeon.render.assets.base import DrawContext, MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec, stamp
from dungeon.sim.ai.troll import bow_position, troll_attack_config
from dungeon.sim.combat import hero_hurtbox
from dungeon.sim.state import AttackPhase, Monster

if TYPE_CHECKING:
    from dungeon.render.canvas import Canvas

TROLL_PALETTE: dict[str, RGBA] = {
    "g": (84, 132, 72, 255),  # skin
    "d": (54, 92, 48, 255),  # dark skin
    "l": (124, 170, 100, 255),  # highlight
    "e": (240, 222, 120, 255),  # eye
    "c": (104, 72, 46, 255),  # loincloth
    "b": (138, 92, 44, 255),  # bow wood
    "s": (214, 208, 190, 255),  # bow string
    "a": (160, 160, 168, 255),  # arrow head
}

_TROLL_HEAD: Grid = (
    "........................",
    "........................",
    "..........gggg..........",
    ".........gggggg.........",
    "........gglggegg........",
    "........gggggggg........",
    ".........gddddg.........",
    "..........gggg..........",
)

_TROLL_BODY: Grid = (
    ".......lllllllll........",
    "......gggggggggggg......",
    ".....gggggggggggggg.....",
    ".....gggggggggggggg.....",
    "....ggg.ggggggggg.gg....",
    "....gg..ggggggggg..gg...",
    "....gg..ggggggggg..gg...",
    "....dd..ccccccccc..dd...",
    ".........ccccccc........",
)

_TROLL_ARMS_UP: Grid = (
    ".......lllllllll........",
    "......gggggggggggggggg..",
    ".....gggggggggggggggg...",
    ".....gggggggggggggg.....",
    "....ggg.ggggggggg.......",
    "....gg..ggggggggg.......",
    "....gg..ggggggggg.......",
    "....dd..ccccccccc.......",
    ".........ccccccc........",
)

_TROLL_LEGS_A: Grid = (
    "........ggg...ggg.......",
    "........ggg...ggg.......",
    ".......ggg.....ggg......",
    ".......dd.......dd......",
    "........................",
    "........................",
    "........................",
)

_TROLL_LEGS_B: Grid = (
    ".........ggg.ggg........",
    ".........ggg.ggg........",
    ".........ggg.ggg........",
    ".........dd...dd........",
    "........................",
    "........................",
    "........................",
)


def _bow_at_side(top: int) -> list[tuple[int, int, str]]:
    """A vertical bow held low on the right side, starting at row ``top``."""
    marks = [(20, top, "b"), (21, top + 1, "b")]
    marks += [(21, y, "b") for y in range(top + 2, top + 8)]
    marks += [(20, top + 9, "b"), (21, top + 8, "b")]
    marks += [(20, y, "s") for y in range(top + 1, top + 9)]
    return marks


def _bow_raised() -> list[tuple[int, int, str]]:
    marks = [(21, 4, "b"), (22, 5, "b")]
    marks += [(22, y, "b") for y in range(6, 12)]
    marks += [(21, 13, "b"), (22, 12, "b")]
    marks += [(21, y, "s") for y in range(5, 13)]
    return marks


def _bow_drawn() -> list[tuple[int, int, str]]:
    marks = [(21, 4, "b"), (22, 5, "b")]
    marks += [(22, y, "b") for y in range(6, 12)]
    marks += [(21, 13, "b"), (22, 12, "b")]
    marks += [(20, 5, "s"), (19, 6, "s"), (18, 7, "s"), (17, 8, "s")]
    marks += [(18, 9, "s"), (19, 10, "s"), (20, 11, "s"), (21, 12, "s")]
    marks += [(x, 8, "c") for x in range(17, 23)] + [(23, 8, "a")]
    return marks


TROLL_WALK: tuple[Grid, ...] = (
    stamp((*_TROLL_HEAD, *_TROLL_BODY, *_TROLL_LEGS_A), _bow_at_side(10)),
    stamp((*_TROLL_HEAD, *_TROLL_BODY, *_TROLL_LEGS_B), _bow_at_side(10)),
)
TROLL_BOW_RAISED: Grid = stamp((*_TROLL_HEAD, *_TROLL_ARMS_UP, *_TROLL_LEGS_A), _bow_raised())
TROLL_BOW_DRAWN: Grid = stamp((*_TROLL_HEAD, *_TROLL_ARMS_UP, *_TROLL_LEGS_A), _bow_drawn())


class TrollView(MonsterView):
    SPRITES = {
        "troll_walk": SpriteSpec(TROLL_WALK, TROLL_PALETTE, outline=True),
        "troll_raised": SpriteSpec((TROLL_BOW_RAISED,), TROLL_PALETTE, outline=True),
        "troll_drawn": SpriteSpec((TROLL_BOW_DRAWN,), TROLL_PALETTE, outline=True),
    }
    ANCHOR = (12, 21)
    POOF_COLOR = (150, 190, 130)

    def frame(self, m: Monster, ctx: DrawContext) -> tuple[str, int]:
        if m.attack_phase is AttackPhase.WINDUP:  # bow raised, then drawn for the second half
            draw_time = troll_attack_config(ctx.cfg.monster(m.kind)).draw_time
            return ("troll_raised" if m.attack_timer > draw_time / 2 else "troll_drawn"), 0
        if m.vel.length_sq() > 25.0:
            return "troll_walk", int(ctx.anim_time * 6 + m.id) % len(TROLL_WALK)
        return "troll_walk", 0

    def draw_debug(self, canvas: Canvas, m: Monster, ctx: DrawContext) -> None:
        """While drawing the bow: the locked aim line, and a dimmer line to the hero."""
        if m.attack_phase is not AttackPhase.WINDUP:
            return
        a = troll_attack_config(ctx.cfg.monster(m.kind))
        bow = bow_position(m, a)
        canvas.line((255, 230, 60), bow, bow + m.facing * a.max_range)
        canvas.line((150, 140, 40), bow, hero_hurtbox(ctx.state.hero, ctx.cfg).center)
