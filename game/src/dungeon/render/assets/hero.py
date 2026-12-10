"""The hero: pixel art, animation and where the gun is drawn. No pygame.

Changing the hero's look means editing the grids and palette here. If the hand moves, update
``HeroConfig.hand_offset`` in config.py: the simulation fires bullets from it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dungeon.render.assets.base import DrawContext, Frames, WeaponView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec, mirror, stamp
from dungeon.sim.gun import aim_direction, gun_pivot
from dungeon.sim.state import Hero

if TYPE_CHECKING:
    from dungeon.render.canvas import Canvas

HERO_PALETTE: dict[str, RGBA] = {
    "w": (226, 228, 222, 255),  # body
    "h": (244, 238, 222, 255),  # head
    "s": (150, 156, 170, 255),  # shading
    "k": (52, 56, 70, 255),  # eye
}

_HERO_TOP: Grid = (
    "........................",
    "........................",
    ".........ssssss.........",
    "........shhhhhhs........",
    ".......hhhhhhhhhh.......",
    ".......hhhhhhhkhh.......",
    ".......hhhhhhhkhh.......",
    ".......hhhhhhhhhh.......",
    "........hhhhhhhh........",
    ".........hhhhhh.........",
    "..........wwww..........",
    "........wwwwwwww........",
    ".......wwswwwwwww.......",
    "......ww.swwwww.ww......",
    ".....ww..swwwww..ww.....",
    ".....s...swwwww...s.....",
    ".........ssssss.........",
)

_IDLE_LEGS: Grid = (
    ".........ww..ww.........",
    ".........ww..ww.........",
    ".........ww..ww.........",
    "........www..www........",
    "........ww....ww........",
    ".......sww....wws.......",
    "........................",
)

HERO_IDLE: Grid = (*_HERO_TOP, *_IDLE_LEGS)

_STRIDE_LEGS: Grid = (
    ".........ww..ww.........",
    "........ww....ww........",
    "........ww....ww........",
    ".......ww......ww.......",
    ".......ww......ww.......",
    "......sww......wws......",
    "........................",
)

_PASS_LEGS: Grid = (
    "..........wwww..........",
    "..........ww.ww.........",
    "..........ww..ww........",
    ".........ww....ww.......",
    ".........ww.....w.......",
    "........sww....wws......",
    "........................",
)

# The legs alone are mirrored for the fourth frame: the head faces the way the hero does.
HERO_WALK: tuple[Grid, ...] = (
    (*_HERO_TOP, *_STRIDE_LEGS),
    (*_HERO_TOP, *_PASS_LEGS),
    (*_HERO_TOP, *_STRIDE_LEGS),
    (*_HERO_TOP, *mirror(_PASS_LEGS)),
)

_BALL: Grid = (
    "........................",
    "........................",
    "........................",
    "........................",
    "........................",
    ".........wwwwww.........",
    ".......wwwwwwwwww.......",
    "......wwwwwwwwwwww......",
    ".....wwwwwwwwwwwwww.....",
    "....wwwwwwwwwwwwwwww....",
    "....wwwwwwwwwwwwwwww....",
    "...wwwwwwwwwwwwwwwwww...",
    "...wwwwwwwwwwwwwwwwww...",
    "...wwwwwwwwwwwwwwwwww...",
    "...wwwwwwwwwwwwwwwwww...",
    "...wwwwwwwwwwwwwwwwww...",
    "...wwwwwwwwwwwwwwwwww...",
    "....wwwwwwwwwwwwwwww....",
    "....wwwwwwwwwwwwwwww....",
    ".....wwwwwwwwwwwwww.....",
    "......wwwwwwwwwwww......",
    ".......wwwwwwwwww.......",
    ".........wwwwww.........",
    "........................",
)

_FACE = ((0, 0), (1, 0), (0, 1), (1, 1))  # the head peeking out of the ball

HERO_ROLL: tuple[Grid, ...] = (
    stamp(_BALL, [(x, 14, "s") for x in range(3, 21)] + [(8 + dx, 9 + dy, "h") for dx, dy in _FACE]),
    stamp(_BALL, [(5 + i, 20 - i, "s") for i in range(13)] + [(15 + dx, 10 + dy, "h") for dx, dy in _FACE]),
    stamp(_BALL, [(11, y, "s") for y in range(6, 22)] + [(14 + dx, 16 + dy, "h") for dx, dy in _FACE]),
)


class HeroView:
    """Draws the hero and the gun it holds (the gun's look comes from its WeaponView)."""

    SPRITES = {
        "hero_idle": SpriteSpec((HERO_IDLE,), HERO_PALETTE, outline=True),
        "hero_walk": SpriteSpec(HERO_WALK, HERO_PALETTE, outline=True),
        "hero_roll": SpriteSpec(HERO_ROLL, HERO_PALETTE, outline=True),
    }
    ANCHOR = (12, 24)  # sprite pixel drawn at hero.pos (between the feet)

    def __init__(self, frames: Frames, weapon: WeaponView) -> None:
        self.frames = frames
        self.weapon = weapon

    def frame(self, hero: Hero, ctx: DrawContext) -> tuple[str, int]:
        """The sprite name and frame index to show now."""
        if hero.roll.active:
            progress = hero.roll.elapsed / ctx.cfg.roll.duration
            return "hero_roll", int(progress * len(HERO_ROLL) * 2) % len(HERO_ROLL)
        if hero.vel.length_sq() > 1.0:
            return "hero_walk", int(ctx.anim_time * 10) % len(HERO_WALK)
        return "hero_idle", 0

    def draw(self, canvas: Canvas, ctx: DrawContext) -> None:
        """The hero, flickering while invincible after a hit; no gun while rolling."""
        hero = ctx.state.hero
        if hero.hurt_timer > 0.0 and int(hero.hurt_timer * 20) % 2 == 0:
            return
        name, index = self.frame(hero, ctx)
        sprite = self.frames[name][index].pick(hero.facing < 0)
        if hero.roll.active:
            canvas.blit(sprite, hero.pos, self.ANCHOR)
            return
        aim = aim_direction(hero, ctx.cfg)
        hand = gun_pivot(hero, ctx.cfg)
        if aim.y < 0.0:  # aiming up: the gun is behind the body
            self.weapon.draw(canvas, hand, aim, ctx)
            canvas.blit(sprite, hero.pos, self.ANCHOR)
        else:
            canvas.blit(sprite, hero.pos, self.ANCHOR)
            self.weapon.draw(canvas, hand, aim, ctx)
