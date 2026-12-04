"""Damage, invincibility, knockback, melee hitboxes and projectile flight."""

from __future__ import annotations

from dungeon.config import GameConfig
from dungeon.geometry import AABB, Vec2, aabb_overlap
from dungeon.sim.collision import sweep_circle
from dungeon.sim.events import (
    Event,
    HeroHurt,
    MonsterDied,
    MonsterHurt,
    ProjectileHitWall,
)
from dungeon.sim.state import (
    AttackInstance,
    GameState,
    Hero,
    Monster,
    Projectile,
    Team,
    box_at,
)
from dungeon.sim.timers import tick


def hero_hurtbox(hero: Hero, cfg: GameConfig) -> AABB:
    """The hero's hurtbox in world space."""
    return box_at(hero.pos, cfg.hero.hurt)


def monster_hurtbox(monster: Monster, cfg: GameConfig) -> AABB:
    """A monster's hurtbox in world space."""
    return box_at(monster.pos, cfg.monster(monster.kind).hurt)


def hero_invincible(hero: Hero, cfg: GameConfig) -> bool:
    """True during post-hit i-frames or the i-frame window at the start of a roll."""
    if hero.hurt_timer > 0.0:
        return True
    return hero.roll.active and hero.roll.elapsed < cfg.roll.iframes - cfg.sim.time_eps


def damage_hero(
    state: GameState, amount: int, source: Monster, cfg: GameConfig, events: list[Event]
) -> bool:
    """Apply damage to the hero unless invincible. Returns True if damage was dealt."""
    hero = state.hero
    if hero.hp <= 0 or hero_invincible(hero, cfg):
        return False
    hero.hp = max(0, hero.hp - amount)
    hero.hurt_timer = cfg.hero.hurt_iframes
    events.append(HeroHurt(amount, hero.hp, source.id, source.kind, hero.pos))
    return True


def damage_monster(
    monster: Monster, amount: int, direction: Vec2, cfg: GameConfig, events: list[Event]
) -> None:
    """Apply damage and knockback to a monster; emits MonsterDied at 0 HP."""
    if monster.hp <= 0:
        return
    monster.hp = max(0, monster.hp - amount)
    d = direction.normalized()
    monster.knockback = d * cfg.hit_reaction.knockback_speed
    monster.knockback_timer = cfg.hit_reaction.knockback_time
    events.append(MonsterHurt(monster.id, monster.kind, amount, monster.hp, monster.pos, d))
    if monster.hp == 0:
        events.append(MonsterDied(monster.id, monster.kind, monster.pos))


def knockback_velocity(monster: Monster, cfg: GameConfig) -> Vec2:
    """Current knockback velocity, decaying linearly to zero."""
    if monster.knockback_timer <= 0.0:
        return Vec2(0.0, 0.0)
    return monster.knockback * (monster.knockback_timer / cfg.hit_reaction.knockback_time)


def melee_hit(
    state: GameState,
    attacker: Monster,
    attack: AttackInstance,
    hitbox: AABB,
    damage: int,
    cfg: GameConfig,
    events: list[Event],
) -> bool:
    """Resolve a monster's melee hitbox against the hero. Returns True on a damaging hit.

    Each attack instance damages the hero at most once; an invincible hero is
    simply not hit (and can still be hit later by the same instance).
    """
    hero = state.hero
    if hero.id in attack.hit_ids:
        return False
    if not aabb_overlap(hitbox, hero_hurtbox(hero, cfg)):
        return False
    if not damage_hero(state, damage, attacker, cfg, events):
        return False
    attack.hit_ids.append(hero.id)
    return True


def update_projectiles(state: GameState, cfg: GameConfig, dt: float, events: list[Event]) -> None:
    """Move every projectile with a swept test and resolve hits, in id order."""
    statics = state.room.statics
    survivors: list[Projectile] = []
    monsters_by_id = {m.id: m for m in state.monsters}
    for p in state.projectiles:
        start = p.origin if p.age == 0.0 else p.pos
        end = p.pos + p.vel * dt
        targets = _targets_for(p, state, cfg)
        hit = sweep_circle(start, end, p.radius, statics, targets)
        if hit is not None and hit.target_id is None:
            contact = start + (end - start) * hit.t
            events.append(ProjectileHitWall(p.id, p.kind, contact))
            continue
        if hit is not None and hit.target_id is not None:
            p.hit_ids.append(hit.target_id)
            if p.team is Team.HERO:
                damage_monster(monsters_by_id[hit.target_id], p.damage, p.vel, cfg, events)
            else:
                source = _source_monster(p, state, monsters_by_id)
                damage_hero(state, p.damage, source, cfg, events)
            continue
        p.pos = end
        p.age += dt
        p.lifetime = tick(p.lifetime, dt, cfg.sim.time_eps)
        if p.lifetime > 0.0:
            survivors.append(p)
    state.projectiles = survivors


def _targets_for(p: Projectile, state: GameState, cfg: GameConfig) -> list[tuple[int, AABB]]:
    if p.team is Team.HERO:
        return [
            (m.id, monster_hurtbox(m, cfg))
            for m in state.monsters
            if m.hp > 0 and m.id not in p.hit_ids
        ]
    hero = state.hero
    if hero.hp <= 0 or hero.id in p.hit_ids or hero_invincible(hero, cfg):
        return []  # an invincible hero lets enemy projectiles pass through
    return [(hero.id, hero_hurtbox(hero, cfg))]


def _source_monster(p: Projectile, state: GameState, by_id: dict[int, Monster]) -> Monster:
    """The monster that fired ``p``; a placeholder if it has since died."""
    source = by_id.get(p.source_id)
    if source is not None:
        return source
    return Monster(id=p.source_id, kind=p.source_kind, pos=p.origin, hp=0)
