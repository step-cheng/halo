"""The hero's gun: fire cooldown, magazine, reload, bullet spawning."""

from __future__ import annotations

import math

from dungeon.config import GameConfig
from dungeon.geometry import Vec2
from dungeon.input import InputState
from dungeon.sim.events import Event, ReloadFinished, ReloadStarted, ShotFired
from dungeon.sim.state import GameState, Hero, Projectile, Team
from dungeon.sim.timers import tick


def gun_pivot(hero: Hero, cfg: GameConfig) -> Vec2:
    """World position of the hand the gun pivots on."""
    hx, hy = cfg.hero.hand_offset
    return Vec2(hero.pos.x + hx, hero.pos.y + hy)


def aim_direction(hero: Hero, cfg: GameConfig) -> Vec2:
    """Unit vector from the gun pivot toward the aim point (facing if they coincide)."""
    d = (hero.aim - gun_pivot(hero, cfg)).normalized()
    if d.x == 0.0 and d.y == 0.0:
        return Vec2(float(hero.facing), 0.0)
    return d


def update_gun(
    state: GameState, inp: InputState, cfg: GameConfig, dt: float, events: list[Event]
) -> None:
    """Advance reload/cooldown timers, then handle reload and fire requests."""
    hero = state.hero
    gun = hero.gun
    eps = cfg.sim.time_eps
    gun.cooldown = tick(gun.cooldown, dt, eps)
    if gun.reloading:
        gun.reload_timer = tick(gun.reload_timer, dt, eps)
        if not gun.reloading:
            gun.ammo = cfg.gun.magazine
            events.append(ReloadFinished())

    if inp.reload_pressed and gun.ammo < cfg.gun.magazine and not gun.reloading:
        _start_reload(hero, cfg, events)

    if not inp.fire or hero.roll.active or gun.reloading or gun.cooldown > 0.0:
        return
    if gun.ammo <= 0:
        _start_reload(hero, cfg, events)
        return
    _fire(state, cfg, events)


def _start_reload(hero: Hero, cfg: GameConfig, events: list[Event]) -> None:
    hero.gun.reload_timer = cfg.gun.reload_time
    events.append(ReloadStarted())


def _fire(state: GameState, cfg: GameConfig, events: list[Event]) -> None:
    hero = state.hero
    g = cfg.gun
    direction = aim_direction(hero, cfg)
    if g.spread_deg > 0.0:
        direction = direction.rotated(math.radians(state.rng.uniform(-g.spread_deg, g.spread_deg)))
    pivot = gun_pivot(hero, cfg)
    muzzle = pivot + direction * cfg.hero.muzzle_offset
    pid = state.new_id()
    state.projectiles.append(
        Projectile(
            id=pid,
            kind="bullet",
            team=Team.HERO,
            pos=muzzle,
            vel=direction * g.bullet_speed,
            radius=g.bullet_radius,
            damage=g.bullet_damage,
            lifetime=g.bullet_lifetime,
            origin=pivot,
            source_id=hero.id,
            source_kind="hero",
        )
    )
    hero.gun.ammo -= 1
    hero.gun.cooldown = g.fire_cooldown
    events.append(ShotFired(pid, muzzle, direction))
