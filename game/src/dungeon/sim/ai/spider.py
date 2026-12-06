"""Spider brain: keeps distance, shoots web projectiles at the hero.

Analogous to the troll archer: keeps its distance, backs away when the hero
is closer than ~100 px, wanders/holds still when the hero is 100–200 px away.
When it can see the hero it raises a 0.5 s red warning, then fires one web
ball.  The web travels at 150 px/s, has radius 3 px, deals 1 damage,
disappears after 3 s or on wall contact, and is blocked by pillars.
Between shots it waits a random 2–3 s.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from dungeon.config import GameConfig, MonsterConfig
from dungeon.geometry import ZERO, Vec2
from dungeon.sim.ai.behaviours import intent_velocity_dir, steer, update_intent
from dungeon.sim.collision import segment_clear
from dungeon.sim.combat import hero_hurtbox
from dungeon.sim.events import AttackTelegraphStarted, Event
from dungeon.sim.state import AttackPhase, GameState, Monster, Projectile, Team
from dungeon.sim.timers import tick

DRAW = AttackPhase.WINDUP  # the spider's name for its wind-up


@dataclass(frozen=True)
class SpiderAttackConfig:
    close_dist: float = 100.0     # back away when hero < this far
    far_dist: float = 200.0       # wander/hold still when hero in [close_dist, far_dist]
    web_speed: float = 150.0      # pixels per second
    web_radius: float = 3.0       # projectile radius
    web_damage: int = 1
    web_lifetime: float = 3.0     # seconds before disappearing
    draw_time: float = 0.5        # warning / wind-up before firing
    aim_lock: float = 0.15        # final part of draw locks aim
    cooldown: tuple[float, float] = (2.0, 3.0)  # random wait between shots
    initial_cooldown: tuple[float, float] = (2.0, 3.0)  # at spawn
    bow_offset: tuple[float, float] = (0.0, -10.0)  # web origin relative to position
    max_range: float = 300.0      # stop shooting beyond this range


def spider_attack_config(mcfg: MonsterConfig) -> SpiderAttackConfig:
    """The spider attack config, checked."""
    if not isinstance(mcfg.attack, SpiderAttackConfig):
        raise TypeError(f"{mcfg.kind} needs a SpiderAttackConfig")
    return mcfg.attack


def bow_position(monster: Monster, attack: SpiderAttackConfig) -> Vec2:
    """Where webs are released from."""
    bx, by = attack.bow_offset
    return Vec2(monster.pos.x + bx, monster.pos.y + by)


def has_line_of_sight(state: GameState, monster: Monster, cfg: GameConfig) -> bool:
    """True if the bow -> hero hurtbox centre segment crosses no wall or pillar."""
    attack = spider_attack_config(cfg.monster(monster.kind))
    target = hero_hurtbox(state.hero, cfg).center
    return segment_clear(bow_position(monster, attack), target, state.room.statics)


def _fire_web(
    state: GameState, monster: Monster, a: SpiderAttackConfig, bow: Vec2, events: list[Event]
) -> None:
    pid = state.new_id()
    state.projectiles.append(
        Projectile(
            id=pid,
            kind="web",
            team=Team.MONSTER,
            pos=bow,
            vel=monster.facing * a.web_speed,
            radius=a.web_radius,
            damage=a.web_damage,
            lifetime=a.web_lifetime,
            origin=bow,
            source_id=monster.id,
            source_kind=monster.kind,
        )
    )
    events.append(ArrowFired(monster.id, pid, bow, monster.facing))


class SpiderBrain:
    """Stateless spider logic; keeps distance and shoots webs."""

    def on_spawn(self, monster: Monster, mcfg: MonsterConfig, rng: random.Random) -> None:
        lo, hi = spider_attack_config(mcfg).initial_cooldown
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
        a = spider_attack_config(mcfg)
        eps = cfg.sim.time_eps
        bow = bow_position(monster, a)
        target = hero_hurtbox(state.hero, cfg).center
        aim = (target - bow).normalized() if target else ZERO
        distance = monster.pos.distance_to(state.hero.pos)

        if monster.attack_phase is AttackPhase.MOVE:
            monster.attack_cooldown = tick(monster.attack_cooldown, dt, eps)

            # --- Movement bands based on hero distance ---
            if distance < a.close_dist:
                # Hero too close – retreat
                intent_kind = IntentKind.RETREAT
            elif distance < a.far_dist:
                # Hero at medium distance – wander or hold still
                intent_kind = random.choice([IntentKind.WANDER, IntentKind.STOP])
            else:
                # Hero far away – chase
                intent_kind = IntentKind.CHASE

            # Pick a new intent if needed
            update_intent(monster, mcfg, distance, state.rng, dt, eps)
            # For RETREAT and CHASE use the aim direction; for WANDER/STOP use default
            if intent_kind in (IntentKind.CHASE, IntentKind.RETREAT):
                direction, factor = intent_velocity_dir(
                    monster,
                    aim.normalized() if aim.length_sq() > 0 else Vec2(1, 0),
                    cfg,
                )
            else:
                direction, factor = intent_velocity_dir(monster, Vec2(1, 0), cfg)
            steer(state, monster, mcfg, cfg, direction, factor, dt)

            if aim.length_sq() > 0.0:
                monster.facing = aim
            return

        # --- Attack phases (DRAW -> FIRE -> COOLDOWN) ---
        monster.vel = ZERO

        if monster.attack_phase is DRAW:
            monster.attack_timer = tick(monster.attack_timer, dt, eps)
            if monster.attack_timer > a.aim_lock + eps and aim.length_sq() > 0.0:
                monster.facing = aim
            if monster.attack_timer <= 0.0:
                _fire_web(state, monster, a, bow, events)
                lo, hi = a.cooldown
                monster.attack_cooldown = state.rng.uniform(lo, hi)
                monster.attack_phase = AttackPhase.MOVE
            return

        # If we are not in MOVE and not in DRAW, the cooldown from MOVE should have
        # already transitioned us. If cooldown is still active, stay in MOVE.
        if monster.attack_cooldown > 0.0:
            return

    def after_move(
        self,
        state: GameState,
        monster: Monster,
        mcfg: MonsterConfig,
        cfg: GameConfig,
        events: list[Event],
    ) -> None:
        """No extra post-move logic needed beyond what think() does."""
        pass
