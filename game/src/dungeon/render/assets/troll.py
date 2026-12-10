"""The troll: pixel art (body, bow poses), which frame to show and its debug aim lines. No pygame.

The closest template for a new ranged monster: copy this file and register the view in registry.py.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dungeon.render.assets.base import DrawContext, MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec, overlay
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
    "t": (232, 226, 200, 255),  # tusk
}

_TROLL_HEAD: Grid = (
    "....................................",
    "....................................",
    "....................................",
    "..............gggggg................",
    "............gggggggggg..............",
    "...........gglggggggggg.............",
    "..........gglgggggggggg.............",
    "..........ggdddgggdddgg.............",
    "..........ggegdgggdgegg.............",
    "..........ggggggddggggg.............",
    "..........gtgggggggggtg.............",
    "...........gtdddddddtg..............",
    "............gggggggggg..............",
)

_TROLL_BODY: Grid = (
    ".........llllllllllllllll...........",
    "........gggggggggggggggggg..........",
    ".......ggggggdddggdddgggggg.........",
    "......gggggggggggggggggggggg........",
    "......gggg.gggllllllggg.gggg........",
    "......gggg.gggllldllggg.gggg........",
    ".....dggg..gggggggggggg..gggd.......",
    ".....dggg..gggggggggggg..gggd.......",
    ".....dggg..gggggggggggg..gggd.......",
    ".....dddd..cccccccccccc..dddd.......",
    ".....dddd...cccccccccc...dddd.......",
    "............cccccccccc..............",
)

_TROLL_ARMS_UP: Grid = (
    ".........llllllllllllllll...........",
    "........ggggggggggggggggggggggggg...",
    ".......ggggggdddggdddgggggggggggg...",
    "......gggggggggggggggggggggg........",
    "......gggg.gggllllllggg.............",
    "......gggg.gggllldllggg.............",
    ".....dggg..gggggggggggg.............",
    ".....dggg..gggggggggggg.............",
    ".....dggg..gggggggggggg.............",
    ".....dddd..cccccccccccc.............",
    ".....dddd...cccccccccc..............",
    "............cccccccccc..............",
)

_TROLL_LEGS_A: Grid = (
    "...........ggggg..ggggg.............",
    "...........gggg....gggg.............",
    "..........gggg......gggg............",
    "..........gggg......gggg............",
    ".........dddd........dddd...........",
    ".........dddd........dddd...........",
    *("." * 36,) * 5,
)

_TROLL_LEGS_B: Grid = (
    "...........ggggg..ggggg.............",
    "............gggg..gggg..............",
    "............gggg..gggg..............",
    "............gggg..gggg..............",
    "...........ddddd..ddddd.............",
    "...........ddddd..ddddd.............",
    *("." * 36,) * 5,
)

_BOW: Grid = ("b..", "sb.", *("s.b",) * 11, "sb.", "b..")  # upright, string on the left

_BOW_DRAWN: Grid = (  # string pulled back, arrow nocked
    ".......b..",
    "......sb..",
    ".....s..b.",
    "....s...b.",
    "...s....b.",
    "..s.....b.",
    ".s......b.",
    "ccccccccca",
    ".s......b.",
    "..s.....b.",
    "...s....b.",
    "....s...b.",
    ".....s..b.",
    "......sb..",
    ".......b..",
)

TROLL_WALK: tuple[Grid, ...] = (  # bow held low at the side
    overlay((*_TROLL_HEAD, *_TROLL_BODY, *_TROLL_LEGS_A), _BOW, 29, 14),
    overlay((*_TROLL_HEAD, *_TROLL_BODY, *_TROLL_LEGS_B), _BOW, 29, 14),
)
TROLL_BOW_RAISED: Grid = overlay((*_TROLL_HEAD, *_TROLL_ARMS_UP, *_TROLL_LEGS_A), _BOW, 32, 8)
TROLL_BOW_DRAWN: Grid = overlay((*_TROLL_HEAD, *_TROLL_ARMS_UP, *_TROLL_LEGS_A), _BOW_DRAWN, 25, 8)


class TrollView(MonsterView):
    SPRITES = {
        "troll_walk": SpriteSpec(TROLL_WALK, TROLL_PALETTE, outline=True),
        "troll_raised": SpriteSpec((TROLL_BOW_RAISED,), TROLL_PALETTE, outline=True),
        "troll_drawn": SpriteSpec((TROLL_BOW_DRAWN,), TROLL_PALETTE, outline=True),
    }
    ANCHOR = (18, 31)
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
