"""Visual-only effects driven by simulation events. Never touches simulation state.

All randomness here comes from the renderer's own RNG, so drawing can never
change the simulation.
"""

from __future__ import annotations

import math
import random
from collections.abc import Mapping
from dataclasses import dataclass, field

from dungeon.config import FeelConfig
from dungeon.geometry import ZERO, Vec2
from dungeon.sim.events import (
    Event,
    HeroHurt,
    MonsterDied,
    MonsterHurt,
    ProjectileHitWall,
    ShotFired,
)


@dataclass(slots=True)
class Particle:
    pos: Vec2
    vel: Vec2
    life: float
    max_life: float
    color: tuple[int, int, int]
    size: int


@dataclass
class Effects:
    """All transient visual state: shake, kick, flashes and particles."""

    rng: random.Random
    death_colors: Mapping[str, tuple[int, int, int]]  # monster kind -> death poof particle colour
    wall_hit_colors: Mapping[str, tuple[int, int, int]]  # projectile kind -> wall puff colour
    feel: FeelConfig = field(default_factory=FeelConfig)
    shake: float = 0.0
    kick: Vec2 = ZERO
    kick_timer: float = 0.0
    hurt_flash: float = 0.0
    muzzle_frames: int = 0
    muzzle_pos: Vec2 = ZERO
    monster_flash: dict[int, float] = field(default_factory=dict)
    particles: list[Particle] = field(default_factory=list)

    def reset(self) -> None:
        """Clear everything (new game)."""
        self.shake = 0.0
        self.kick = ZERO
        self.kick_timer = 0.0
        self.hurt_flash = 0.0
        self.muzzle_frames = 0
        self.monster_flash.clear()
        self.particles.clear()

    def consume(self, events: list[Event]) -> None:
        """React to one simulation step's events."""
        f = self.feel
        for e in events:
            if isinstance(e, ShotFired):
                self.muzzle_frames = f.muzzle_frames
                self.muzzle_pos = e.pos
                self.kick = -e.direction * f.kick_px
                self.kick_timer = f.kick_recover
                self._add_shake(f.shake_per_shot)
            elif isinstance(e, HeroHurt):
                self._add_shake(f.shake_on_hurt)
                self.hurt_flash = f.hurt_flash_time
            elif isinstance(e, MonsterHurt):
                self.monster_flash[e.monster_id] = f.monster_flash_time
                self._burst(e.pos + Vec2(0, -9), 3, (255, 236, 150), 75.0, 0.15)
            elif isinstance(e, MonsterDied):
                self.monster_flash.pop(e.monster_id, None)
                color = self.death_colors[e.kind]
                self._burst(e.pos + Vec2(0, -9), f.poof_particles, color, 90.0, 0.45)
            elif isinstance(e, ProjectileHitWall):
                self._burst(e.pos, f.puff_particles, self.wall_hit_colors[e.kind], 52.5, 0.2)

    def update(self, dt: float) -> None:
        """Advance effects by one render frame of ``dt`` seconds."""
        self.shake *= self.feel.shake_decay ** (dt * 60.0)
        if self.shake < 0.05:
            self.shake = 0.0
        self.kick_timer = max(0.0, self.kick_timer - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        if self.muzzle_frames > 0:
            self.muzzle_frames -= 1
        for mid in list(self.monster_flash):
            self.monster_flash[mid] -= dt
            if self.monster_flash[mid] <= 0.0:
                del self.monster_flash[mid]
        alive: list[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0.0:
                p.pos = p.pos + p.vel * dt
                p.vel = p.vel * 0.9
                alive.append(p)
        self.particles = alive

    def camera_offset(self) -> Vec2:
        """Current camera displacement from shake plus kick."""
        kick = ZERO
        if self.kick_timer > 0.0:
            kick = self.kick * (self.kick_timer / self.feel.kick_recover)
        if self.shake <= 0.0:
            return kick
        jitter = Vec2(self.rng.uniform(-1, 1), self.rng.uniform(-1, 1)) * self.shake
        return kick + jitter

    def _add_shake(self, amount: float) -> None:
        self.shake = min(self.feel.shake_cap, self.shake + amount)

    def _burst(
        self, pos: Vec2, n: int, color: tuple[int, int, int], speed: float, life: float
    ) -> None:
        for _ in range(n):
            angle = self.rng.uniform(0, 2 * math.pi)
            v = Vec2.from_angle(angle) * (speed * self.rng.uniform(0.4, 1.0))
            ttl = life * self.rng.uniform(0.6, 1.0)
            self.particles.append(Particle(pos, v, ttl, ttl, color, self.rng.choice((2, 2, 3))))
