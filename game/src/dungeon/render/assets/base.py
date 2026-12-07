"""Base classes for how things look: monsters, projectiles and the hero's gun. No pygame.

Each module in this package holds one asset's pixel art and its view class; ``registry.py`` maps
kinds to views. Views draw through a ``Canvas`` (``render/canvas.py``), which applies the camera
offset and keeps these modules free of pygame.
"""

from __future__ import annotations

import math
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar

from dungeon.config import GameConfig
from dungeon.geometry import Vec2
from dungeon.render.pixels import SpriteSpec
from dungeon.sim.state import AttackPhase, GameState, Monster, Projectile

if TYPE_CHECKING:
    from dungeon.render.canvas import Canvas
    from dungeon.render.surfaces import FrameVariants

Color = tuple[int, int, int]
Frames = Mapping[str, tuple["FrameVariants", ...]]  # built SPRITES: name -> one entry per frame


@dataclass(frozen=True)
class DrawContext:
    """What a view may read while drawing one frame."""

    cfg: GameConfig
    state: GameState
    anim_time: float  # render-only seconds, for animation cycles
    flashing: Collection[int]  # ids of monsters showing the white hit flash


class MonsterView:
    """How one monster kind looks. Subclasses set the class attributes and implement ``frame``."""

    SPRITES: ClassVar[dict[str, SpriteSpec]]  # every sprite this monster uses, by name
    ANCHOR: ClassVar[tuple[int, int]]  # sprite pixel drawn at monster.pos (between the feet)
    POOF_COLOR: ClassVar[Color]  # particles when it dies

    def __init__(self, frames: Frames) -> None:
        self.frames = frames

    def frame(self, m: Monster, ctx: DrawContext) -> tuple[str, int]:
        """The sprite name and frame index to show now."""
        raise NotImplementedError

    def draw(self, canvas: Canvas, m: Monster, ctx: DrawContext) -> None:
        """The current frame, flipped when facing left, white while hit, pulsing red in WINDUP."""
        name, index = self.frame(m, ctx)
        flip = m.facing.x < 0.0
        white = m.id in ctx.flashing
        red = m.attack_phase is AttackPhase.WINDUP and int(ctx.state.time * 20) % 2 == 0
        canvas.blit(self.frames[name][index].pick(flip, white, red), m.pos, self.ANCHOR)
        self.draw_extras(canvas, m, ctx)

    def draw_extras(self, canvas: Canvas, m: Monster, ctx: DrawContext) -> None:
        """Anything drawn over the sprite, such as the wolf's bite arc. Default: nothing."""

    def draw_debug(self, canvas: Canvas, m: Monster, ctx: DrawContext) -> None:
        """Attack shapes for the debug overlay (H key). Default: nothing."""


class ProjectileView:
    """How one projectile kind looks. The default draws its sprite centred on the projectile."""

    SPRITES: ClassVar[dict[str, SpriteSpec]]  # usually one sprite
    PUFF_COLOR: ClassVar[Color]  # particles when it hits a wall

    def __init__(self, frames: Frames) -> None:
        self.frames = frames

    def draw(self, canvas: Canvas, p: Projectile, ctx: DrawContext) -> None:
        """The first sprite in SPRITES, centred on ``p.pos``."""
        canvas.blit_centered(self.frames[next(iter(self.SPRITES))][0].normal, p.pos)


class WeaponView:
    """How the hero's gun looks. Subclasses set the class attributes; most need no methods."""

    SPRITES: ClassVar[dict[str, SpriteSpec]]  # one sprite, drawn pointing right
    GRIP: ClassVar[tuple[int, int]]  # sprite pixel held in the hand; the gun rotates about it

    def __init__(self, frames: Frames) -> None:
        self.frames = frames

    def draw(self, canvas: Canvas, hand: Vec2, aim: Vec2, ctx: DrawContext) -> None:
        """The first sprite in SPRITES, rotated about its grip toward ``aim``, never upside down."""
        sprite = self.frames[next(iter(self.SPRITES))][0].normal
        angle = math.atan2(aim.y, aim.x)
        canvas.blit_rotated(sprite, hand, angle, buckets=64, pivot=self.GRIP, upright=True)
