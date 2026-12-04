"""Hero movement, facing and the dodge roll."""

from __future__ import annotations

from dungeon.config import GameConfig
from dungeon.geometry import Vec2
from dungeon.input import InputState
from dungeon.sim.events import Event, RollStarted
from dungeon.sim.gun import update_gun
from dungeon.sim.state import GameState, Hero
from dungeon.sim.timers import tick


def update_hero(
    state: GameState, inp: InputState, cfg: GameConfig, dt: float, events: list[Event]
) -> None:
    """Tick hero timers, start rolls, run the gun, and set the hero's velocity."""
    hero = state.hero
    eps = cfg.sim.time_eps
    hero.aim = inp.aim
    hero.facing = 1 if inp.aim.x >= hero.pos.x else -1
    hero.hurt_timer = tick(hero.hurt_timer, dt, eps)
    _tick_roll(hero, cfg, dt)

    move = inp.move.normalized()
    if inp.roll_pressed and not hero.roll.active and hero.roll.cooldown <= 0.0:
        _start_roll(hero, move, cfg, events)

    update_gun(state, inp, cfg, dt, events)

    if hero.roll.active:
        hero.vel = hero.roll.direction * (cfg.hero.speed * cfg.roll.speed_mult)
    else:
        hero.vel = move * cfg.hero.speed


def _tick_roll(hero: Hero, cfg: GameConfig, dt: float) -> None:
    roll = hero.roll
    eps = cfg.sim.time_eps
    if roll.active:
        roll.elapsed += dt
        roll.timer = tick(roll.timer, dt, eps)
        if not roll.active:
            roll.cooldown = cfg.roll.cooldown
    else:
        roll.cooldown = tick(roll.cooldown, dt, eps)


def _start_roll(hero: Hero, move: Vec2, cfg: GameConfig, events: list[Event]) -> None:
    direction = move
    if direction.x == 0.0 and direction.y == 0.0:
        direction = (hero.aim - hero.pos).normalized()
    if direction.x == 0.0 and direction.y == 0.0:
        direction = Vec2(float(hero.facing), 0.0)
    hero.roll.direction = direction
    hero.roll.timer = cfg.roll.duration
    hero.roll.elapsed = 0.0
    events.append(RollStarted(direction))
