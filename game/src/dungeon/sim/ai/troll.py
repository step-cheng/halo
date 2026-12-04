"""Troll brain: keep distance with a banded behaviour table, then MOVE -> DRAW -> MOVE."""

from __future__ import annotations

import random

from dungeon.config import GameConfig, MonsterConfig, TrollAttackConfig
from dungeon.geometry import ZERO, Vec2
from dungeon.sim.ai.behaviours import intent_velocity_dir, steer, update_intent
from dungeon.sim.collision import segment_clear
from dungeon.sim.combat import hero_hurtbox
from dungeon.sim.events import ArrowFired, AttackTelegraphStarted, Event
from dungeon.sim.state import AttackPhase, GameState, Monster, Projectile, Team
from dungeon.sim.timers import tick

DRAW = AttackPhase.WINDUP  # the troll's name for its wind-up


def troll_attack_config(mcfg: MonsterConfig) -> TrollAttackConfig:
    """The troll attack config, checked."""
    if not isinstance(mcfg.attack, TrollAttackConfig):
        raise TypeError(f"{mcfg.kind} needs a TrollAttackConfig")
    return mcfg.attack


def bow_position(monster: Monster, attack: TrollAttackConfig) -> Vec2:
    """Where arrows are released from."""
    bx, by = attack.bow_offset
    return Vec2(monster.pos.x + bx, monster.pos.y + by)


def has_line_of_sight(state: GameState, monster: Monster, cfg: GameConfig) -> bool:
    """True if the bow -> hero hurtbox centre segment crosses no wall or pillar."""
    attack = troll_attack_config(cfg.monster(monster.kind))
    target = hero_hurtbox(state.hero, cfg).center
    return segment_clear(bow_position(monster, attack), target, state.room.statics)


class TrollBrain:
    """Stateless troll logic; see the module docstring."""

    def on_spawn(self, monster: Monster, mcfg: MonsterConfig, rng: random.Random) -> None:
        lo, hi = troll_attack_config(mcfg).initial_cooldown
        monster.attack_cooldown = rng.uniform(lo, hi)

    def think(
        self,
        state: GameState,
        monster: Monster,
        mcfg: MonsterConfig,
        cfg: GameConfig,
        dt: float,
        events: list[Event],
    ) -> None:
        a = troll_attack_config(mcfg)
        eps = cfg.sim.time_eps
        bow = bow_position(monster, a)
        target = hero_hurtbox(state.hero, cfg).center
        aim = (target - bow).normalized()

        if monster.attack_phase is AttackPhase.MOVE:
            monster.attack_cooldown = tick(monster.attack_cooldown, dt, eps)
            if (
                monster.attack_cooldown <= 0.0
                and bow.distance_to(target) <= a.max_range
                and segment_clear(bow, target, state.room.statics)
            ):
                monster.attack_phase = DRAW
                monster.attack_timer = a.draw_time
                monster.intent.timer = 0.0
                monster.vel = ZERO
                if aim.length_sq() > 0.0:
                    monster.facing = aim
                events.append(AttackTelegraphStarted(monster.id, monster.kind, a.draw_time))
                return
            offset = state.hero.pos - monster.pos
            update_intent(monster, mcfg, offset.length(), state.rng, dt, eps)
            direction, factor = intent_velocity_dir(monster, offset.normalized(), cfg)
            steer(state, monster, mcfg, cfg, direction, factor, dt)
            if aim.length_sq() > 0.0:
                monster.facing = aim
            return

        # DRAW
        monster.vel = ZERO
        monster.attack_timer = tick(monster.attack_timer, dt, eps)
        if monster.attack_timer > a.aim_lock + eps and aim.length_sq() > 0.0:
            monster.facing = aim
        if monster.attack_timer <= 0.0:
            _fire_arrow(state, monster, a, bow, events)
            lo, hi = a.cooldown
            monster.attack_cooldown = state.rng.uniform(lo, hi)
            monster.attack_phase = AttackPhase.MOVE

    def after_move(
        self,
        state: GameState,
        monster: Monster,
        mcfg: MonsterConfig,
        cfg: GameConfig,
        events: list[Event],
    ) -> None:
        """Trolls have no melee hitbox."""


def _fire_arrow(
    state: GameState, monster: Monster, a: TrollAttackConfig, bow: Vec2, events: list[Event]
) -> None:
    pid = state.new_id()
    state.projectiles.append(
        Projectile(
            id=pid,
            kind="arrow",
            team=Team.MONSTER,
            pos=bow,
            vel=monster.facing * a.arrow_speed,
            radius=a.arrow_radius,
            damage=a.arrow_damage,
            lifetime=a.arrow_lifetime,
            origin=bow,
            source_id=monster.id,
            source_kind=monster.kind,
        )
    )
    events.append(ArrowFired(monster.id, pid, bow, monster.facing))
