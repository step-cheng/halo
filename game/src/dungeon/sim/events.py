"""Typed events emitted by World.step for the renderer, bots, metrics and (later) sound."""

from __future__ import annotations

from dataclasses import dataclass

from dungeon.geometry import Vec2


@dataclass(frozen=True, slots=True)
class Event:
    """Base class for all simulation events."""


@dataclass(frozen=True, slots=True)
class ShotFired(Event):
    projectile_id: int
    pos: Vec2  # muzzle
    direction: Vec2


@dataclass(frozen=True, slots=True)
class ReloadStarted(Event):
    pass


@dataclass(frozen=True, slots=True)
class ReloadFinished(Event):
    pass


@dataclass(frozen=True, slots=True)
class RollStarted(Event):
    direction: Vec2


@dataclass(frozen=True, slots=True)
class HeroHurt(Event):
    damage: int
    hp: int  # hp after the hit
    source_id: int
    source_kind: str  # monster kind that dealt the damage
    pos: Vec2


@dataclass(frozen=True, slots=True)
class MonsterHurt(Event):
    monster_id: int
    kind: str
    damage: int
    hp: int  # hp after the hit
    pos: Vec2
    direction: Vec2  # direction of the hit (knockback direction)


@dataclass(frozen=True, slots=True)
class MonsterDied(Event):
    monster_id: int
    kind: str
    pos: Vec2


@dataclass(frozen=True, slots=True)
class AttackTelegraphStarted(Event):
    monster_id: int
    kind: str
    duration: float


@dataclass(frozen=True, slots=True)
class ArrowFired(Event):
    monster_id: int
    projectile_id: int
    pos: Vec2
    direction: Vec2


@dataclass(frozen=True, slots=True)
class ProjectileFired(Event):
    """A monster fired a projectile (web, arrow, bullet)."""
    monster_id: int
    projectile_id: int
    pos: Vec2
    direction: Vec2


@dataclass(frozen=True, slots=True)
class BiteLanded(Event):
    monster_id: int
    pos: Vec2


@dataclass(frozen=True, slots=True)
class ProjectileHitWall(Event):
    """A projectile was destroyed by a wall or pillar (the renderer spawns a puff)."""
    projectile_id: int
    kind: str
    pos: Vec2


@dataclass(frozen=True, slots=True)
class Victory(Event):
    time: float


@dataclass(frozen=True, slots=True)
class GameOver(Event):
    time: float
