"""Property tests: run bots for many seeds and check invariants after every step."""

import math

import pytest

from dungeon.bots.base import Bot
from dungeon.bots.random_bot import RandomBot
from dungeon.bots.skilled_bot import SkilledBot
from dungeon.config import DEFAULT_CONFIG
from dungeon.env import DungeonEnv
from dungeon.geometry import circle_vs_aabb, overlap_depth
from dungeon.sim.state import GameState, box_at

CFG = DEFAULT_CONFIG
EPS = CFG.sim.overlap_eps
SEEDS = range(8)
STEPS = 2500


def check_invariants(state: GameState) -> None:
    hero = state.hero
    bodies = [(hero.id, box_at(hero.pos, CFG.hero.body))]
    bodies += [(m.id, box_at(m.pos, CFG.monster(m.kind).body)) for m in state.monsters]
    floor = state.room.floor

    for i, (ida, a) in enumerate(bodies):
        assert floor.contains_box(a, EPS), f"body {ida} outside the floor: {a}"
        for p in state.room.pillars:
            assert overlap_depth(a, p) <= EPS, f"body {ida} inside a pillar"
        for idb, b in bodies[i + 1 :]:
            assert overlap_depth(a, b) <= EPS, f"bodies {ida} and {idb} overlap: {a} {b}"

    positions = [hero.pos, hero.vel] + [v for m in state.monsters for v in (m.pos, m.vel, m.facing)]
    positions += [v for p in state.projectiles for v in (p.pos, p.vel)]
    assert all(v.is_finite() for v in positions), "NaN or infinite vector"

    assert 0 <= hero.hp <= CFG.hero.hp
    assert 0 <= hero.gun.ammo <= CFG.gun.magazine
    assert 0.0 <= hero.gun.cooldown <= CFG.gun.fire_cooldown
    assert 0.0 <= hero.gun.reload_timer <= CFG.gun.reload_time
    assert 0.0 <= hero.hurt_timer <= CFG.hero.hurt_iframes
    assert 0.0 <= hero.roll.timer <= CFG.roll.duration
    assert 0.0 <= hero.roll.cooldown <= CFG.roll.cooldown
    for m in state.monsters:
        mcfg = CFG.monster(m.kind)
        assert 0 < m.hp <= mcfg.hp
        assert m.attack_timer >= 0.0 and m.attack_cooldown >= 0.0
        assert 0.0 <= m.knockback_timer <= CFG.hit_reaction.knockback_time
        assert math.isclose(m.facing.length(), 1.0, abs_tol=1e-6)
        assert m.vel.length() <= max(mcfg.speed, 360.0) + 1e-6

    ids = [hero.id] + [m.id for m in state.monsters] + [p.id for p in state.projectiles]
    assert len(ids) == len(set(ids)), "duplicate entity id"
    assert [m.id for m in state.monsters] == sorted(m.id for m in state.monsters)

    for p in state.projectiles:
        assert p.lifetime > 0.0
        for s in state.room.statics:
            assert not circle_vs_aabb(p.pos, p.radius - 1e-6, s), f"projectile {p.id} inside a wall"
        assert floor.contains_point(p.pos), f"projectile {p.id} left the room"


@pytest.mark.parametrize("bot_cls", [RandomBot, SkilledBot])
@pytest.mark.parametrize("seed", SEEDS)
def test_invariants_hold_every_step(bot_cls: type[Bot], seed: int) -> None:
    env = DungeonEnv(CFG, max_steps=STEPS)
    state = env.reset(seed)
    bot = bot_cls(CFG, seed)  # type: ignore[call-arg]
    check_invariants(state)
    while True:
        result = env.step(bot.act(state))
        check_invariants(state)
        if result.done:
            break
