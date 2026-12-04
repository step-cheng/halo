"""The Bot protocol and perception helpers shared by the scripted bots.

Bots only read the GameState (and the static config); they never touch the
simulation RNG. Each bot that needs randomness owns its own ``random.Random``.
"""

from __future__ import annotations

from typing import Protocol

from dungeon.config import GameConfig
from dungeon.geometry import ZERO, Vec2
from dungeon.input import InputState
from dungeon.sim.collision import segment_clear
from dungeon.sim.combat import hero_hurtbox, monster_hurtbox
from dungeon.sim.gun import gun_pivot
from dungeon.sim.state import GameState, Monster


class Bot(Protocol):
    def act(self, state: GameState) -> InputState:
        """Choose the input for the next step."""


def hero_center(state: GameState, cfg: GameConfig) -> Vec2:
    """Centre of the hero's hurtbox."""
    return hero_hurtbox(state.hero, cfg).center


def monster_center(m: Monster, cfg: GameConfig) -> Vec2:
    """Centre of a monster's hurtbox."""
    return monster_hurtbox(m, cfg).center


def nearest(state: GameState, monsters: list[Monster]) -> Monster | None:
    """The monster closest to the hero (lowest id on ties), or None."""
    hero = state.hero.pos
    return min(monsters, key=lambda m: (m.pos.distance_to(hero), m.id), default=None)


def clear_shot(state: GameState, target: Vec2, cfg: GameConfig) -> bool:
    """True if a bullet from the gun pivot would reach ``target`` without hitting a pillar."""
    return segment_clear(gun_pivot(state.hero, cfg), target, state.room.pillars)


def wall_repulsion(state: GameState, margin: float) -> Vec2:
    """A push away from floor edges and pillars that grows inside ``margin`` px."""
    pos = state.hero.pos
    f = state.room.floor
    push = ZERO
    for dist, direction in (
        (pos.x - f.x0, Vec2(1, 0)),
        (f.x1 - pos.x, Vec2(-1, 0)),
        (pos.y - f.y0, Vec2(0, 1)),
        (f.y1 - pos.y, Vec2(0, -1)),
    ):
        if dist < margin:
            push = push + direction * (1.0 - dist / margin)
    for p in state.room.pillars:
        cx = min(max(pos.x, p.x0), p.x1)
        cy = min(max(pos.y, p.y0), p.y1)
        offset = pos - Vec2(cx, cy)
        d = offset.length()
        if 0.0 < d < margin:
            push = push + offset.normalized() * (1.0 - d / margin)
    return push
