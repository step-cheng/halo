"""Wolf brain: chase with a jittery behaviour table, then MOVE -> WINDUP -> LUNGE -> RECOVER."""

from __future__ import annotations

import random

from dungeon.config import GameConfig, MonsterConfig, WolfAttackConfig
from dungeon.geometry import AABB, ZERO, Vec2
from dungeon.sim.ai.behaviours import intent_velocity_dir, steer, update_intent
from dungeon.sim.combat import melee_hit
from dungeon.sim.events import AttackTelegraphStarted, BiteLanded, Event
from dungeon.sim.state import AttackInstance, AttackPhase, GameState, Monster
from dungeon.sim.timers import tick

LUNGE = AttackPhase.ACTIVE  # the wolf's name for its active phase


def wolf_attack_config(mcfg: MonsterConfig) -> WolfAttackConfig:
    """The wolf attack config, checked."""
    if not isinstance(mcfg.attack, WolfAttackConfig):
        raise TypeError(f"{mcfg.kind} needs a WolfAttackConfig")
    return mcfg.attack


def bite_hitbox(monster: Monster, attack: WolfAttackConfig) -> AABB:
    """The bite AABB, in front of the mouth along the locked facing."""
    mx, my = attack.mouth_offset
    c = Vec2(monster.pos.x + mx, monster.pos.y + my) + monster.facing * attack.bite_reach
    return AABB.from_center(c.x, c.y, attack.bite.w, attack.bite.h)


class WolfBrain:
    """Stateless wolf logic; see the module docstring."""

    def on_spawn(self, monster: Monster, mcfg: MonsterConfig, rng: random.Random) -> None:
        monster.attack_cooldown = 0.0

    def think(
        self,
        state: GameState,
        monster: Monster,
        mcfg: MonsterConfig,
        cfg: GameConfig,
        dt: float,
        events: list[Event],
    ) -> None:
        a = wolf_attack_config(mcfg)
        eps = cfg.sim.time_eps
        offset = state.hero.pos - monster.pos
        distance = offset.length()
        to_hero = offset.normalized()
        phase = monster.attack_phase

        if phase is AttackPhase.MOVE:
            monster.attack_cooldown = tick(monster.attack_cooldown, dt, eps)
            if monster.attack_cooldown <= 0.0 and distance <= a.trigger_range:
                monster.attack_phase = AttackPhase.WINDUP
                monster.attack_timer = a.windup
                monster.intent.timer = 0.0
                monster.vel = ZERO
                if to_hero.length_sq() > 0.0:
                    monster.facing = to_hero
                events.append(AttackTelegraphStarted(monster.id, monster.kind, a.windup))
                return
            update_intent(monster, mcfg, distance, state.rng, dt, eps)
            direction, factor = intent_velocity_dir(monster, to_hero, cfg)
            steer(state, monster, mcfg, cfg, direction, factor, dt)
            moving = monster.vel.normalized()
            if moving.length_sq() > 0.0:
                monster.facing = moving
            return

        monster.attack_timer = tick(monster.attack_timer, dt, eps)
        if phase is AttackPhase.WINDUP:
            monster.vel = ZERO
            if monster.attack_timer > a.facing_lock + eps and to_hero.length_sq() > 0.0:
                monster.facing = to_hero
            if monster.attack_timer <= 0.0:
                monster.attack_phase = LUNGE
                monster.attack_timer = a.lunge_time
                monster.attack = AttackInstance(state.new_id())
                monster.vel = monster.facing * (a.lunge_distance / a.lunge_time)
        elif phase is LUNGE:
            if monster.attack_timer <= 0.0:
                monster.attack_phase = AttackPhase.RECOVER
                monster.attack_timer = a.recover
                monster.attack = None
                monster.vel = ZERO
            else:
                monster.vel = monster.facing * (a.lunge_distance / a.lunge_time)
        elif phase is AttackPhase.RECOVER:
            monster.vel = ZERO
            if monster.attack_timer <= 0.0:
                monster.attack_phase = AttackPhase.MOVE
                monster.attack_cooldown = a.cooldown

    def after_move(
        self,
        state: GameState,
        monster: Monster,
        mcfg: MonsterConfig,
        cfg: GameConfig,
        events: list[Event],
    ) -> None:
        if monster.attack_phase is not LUNGE or monster.attack is None:
            return
        a = wolf_attack_config(mcfg)
        hitbox = bite_hitbox(monster, a)
        if melee_hit(state, monster, monster.attack, hitbox, a.damage, cfg, events):
            events.append(BiteLanded(monster.id, hitbox.center))
