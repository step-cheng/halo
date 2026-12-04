"""Simulation state: entity dataclasses and the GameState container.

Entities are mutable dataclasses updated in place by the systems in ``sim/``.
Every entity has a unique, monotonically increasing integer id; lists are kept in
id order so processing order never depends on hashing.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from enum import Enum

from dungeon.config import BoxDef, IntentKind
from dungeon.geometry import AABB, ZERO, Vec2

RIGHT = Vec2(1.0, 0.0)


class Phase(Enum):
    """Whether the simulation is still running."""

    PLAYING = "playing"
    VICTORY = "victory"
    GAME_OVER = "game_over"


class Team(Enum):
    HERO = "hero"
    MONSTER = "monster"


class AttackPhase(Enum):
    """Generic attack state shared by all monster brains.

    Brains give these their own names: the wolf's LUNGE is ACTIVE, the troll's DRAW
    is WINDUP. WINDUP is always the telegraph (the renderer pulses red during it).
    """

    MOVE = "move"
    WINDUP = "windup"
    ACTIVE = "active"
    RECOVER = "recover"


def box_at(pos: Vec2, box: BoxDef) -> AABB:
    """World-space AABB for a box definition relative to ``pos``."""
    return AABB.from_center(pos.x + box.ox, pos.y + box.oy, box.w, box.h)


@dataclass(slots=True)
class GunState:
    ammo: int
    cooldown: float = 0.0  # time until the next shot is allowed
    reload_timer: float = 0.0  # time left in the current reload; 0 = not reloading

    @property
    def reloading(self) -> bool:
        return self.reload_timer > 0.0


@dataclass(slots=True)
class RollState:
    timer: float = 0.0  # time left in the current roll; 0 = not rolling
    elapsed: float = 0.0  # time since the current roll started
    direction: Vec2 = ZERO
    cooldown: float = 0.0  # time until the next roll is allowed

    @property
    def active(self) -> bool:
        return self.timer > 0.0


@dataclass(slots=True)
class Hero:
    id: int
    pos: Vec2
    hp: int
    gun: GunState
    vel: Vec2 = ZERO
    aim: Vec2 = ZERO  # world-space aim point
    facing: int = 1  # +1 right, -1 left
    hurt_timer: float = 0.0  # post-hit invincibility left
    roll: RollState = field(default_factory=RollState)


@dataclass(slots=True)
class Intent:
    """The monster's current short-lived movement intent."""

    kind: IntentKind = IntentKind.STOP
    timer: float = 0.0  # time left; 0 = pick a new one
    band: int = -1  # index of the distance band it was picked from
    angle: float = 0.0  # jitter (CHASE/RETREAT) or absolute angle (WANDER), radians
    side: int = 1  # STRAFE side, +1 or -1


@dataclass(slots=True)
class AttackInstance:
    """A live attack. It damages each target id at most once."""

    id: int
    hit_ids: list[int] = field(default_factory=list)


@dataclass(slots=True)
class Monster:
    id: int
    kind: str
    pos: Vec2
    hp: int
    vel: Vec2 = ZERO
    facing: Vec2 = RIGHT  # unit vector; wolf bite direction / troll aim
    intent: Intent = field(default_factory=Intent)
    attack_phase: AttackPhase = AttackPhase.MOVE
    attack_timer: float = 0.0  # time left in the current attack phase
    attack_cooldown: float = 0.0  # time until an attack may start
    attack: AttackInstance | None = None  # live melee attack (wolf bite)
    knockback: Vec2 = ZERO  # initial knockback velocity
    knockback_timer: float = 0.0  # time left in the knockback decay


@dataclass(slots=True)
class Projectile:
    id: int
    kind: str  # "bullet" or "arrow"
    team: Team
    pos: Vec2  # hitbox centre (an arrow's head)
    vel: Vec2
    radius: float
    damage: int
    lifetime: float  # time left
    origin: Vec2  # where the first sweep starts (gun pivot / bow)
    source_id: int
    source_kind: str  # "hero" or the monster kind, for damage attribution
    age: float = 0.0
    hit_ids: list[int] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Room:
    """Static room geometry."""

    floor: AABB  # the walkable area
    walls: tuple[AABB, ...]
    pillars: tuple[AABB, ...]

    @property
    def statics(self) -> tuple[AABB, ...]:
        """Everything that blocks movement, projectiles and line of sight."""
        return self.walls + self.pillars


@dataclass(slots=True)
class GameState:
    seed: int
    rng: random.Random  # the only source of simulation randomness
    room: Room
    hero: Hero
    monsters: list[Monster]  # sorted by id
    projectiles: list[Projectile]  # sorted by id
    next_id: int
    time: float = 0.0
    tick: int = 0
    phase: Phase = Phase.PLAYING

    def new_id(self) -> int:
        """Allocate the next entity id."""
        nid = self.next_id
        self.next_id += 1
        return nid


def _fmt(v: object) -> str:
    if isinstance(v, float):
        return v.hex()
    if isinstance(v, Vec2):
        return f"({v.x.hex()},{v.y.hex()})"
    if isinstance(v, Enum):
        return str(v.value)
    if isinstance(v, list | tuple):
        return "[" + ",".join(_fmt(x) for x in v) + "]"
    if hasattr(v, "__slots__") and not isinstance(v, int | str | bool):
        return "{" + ",".join(f"{s}={_fmt(getattr(v, s))}" for s in v.__slots__) + "}"
    return repr(v)


def state_hash(state: GameState) -> str:
    """A bit-exact fingerprint of the simulation state, including the RNG state."""
    parts = [
        _fmt(state.time),
        str(state.tick),
        str(state.next_id),
        state.phase.value,
        _fmt(state.hero),
        _fmt(state.monsters),
        _fmt(state.projectiles),
        repr(state.rng.getstate()),
    ]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()
