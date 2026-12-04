from dataclasses import replace

import pytest

from dungeon.config import BoxDef
from dungeon.geometry import AABB, Vec2, aabb_overlap
from dungeon.input import InputState
from dungeon.sim.collision import Body, move_and_slide, relax_bodies, sweep_circle
from dungeon.sim.events import MonsterHurt, ProjectileHitWall
from dungeon.sim.room import build_room
from dungeon.sim.state import box_at
from helpers import DEFAULT_CONFIG, add_monster, empty_state, frozen_monsters_config, run

CFG = DEFAULT_CONFIG
ROOM = build_room(CFG)


def test_slides_along_wall() -> None:
    body = CFG.hero.body
    # hero touching the left wall (floor starts at x=16), moving diagonally up-left
    start = Vec2(16 + body.w / 2, 200)
    end = move_and_slide(start, Vec2(-3, -3), body, ROOM.statics)
    assert end.x == pytest.approx(start.x)
    assert end.y == pytest.approx(197)


def test_pillar_blocks_movement() -> None:
    world, state = empty_state()
    pillar = ROOM.pillars[0]
    body = CFG.hero.body
    state.hero.pos = Vec2(pillar.x0 - body.w / 2 - 10, pillar.center.y)
    run(world, state, InputState(move=Vec2(1, 0), aim=Vec2(300, 0)), 60)
    hero_box = box_at(state.hero.pos, body)
    assert hero_box.x1 == pytest.approx(pillar.x0)
    assert not aabb_overlap(hero_box, pillar)


def test_hero_is_never_pushed_by_monsters() -> None:
    cfg = frozen_monsters_config()
    world, state = empty_state(cfg, hero_pos=Vec2(160, 200))
    wolf = add_monster(state, cfg, "wolf", Vec2(163, 201))  # overlapping the hero
    wolf.attack_cooldown = 1e9
    world.step(state, InputState(aim=Vec2(160, 0)))
    assert state.hero.pos == Vec2(160, 200)
    assert not aabb_overlap(
        box_at(state.hero.pos, CFG.hero.body), box_at(wolf.pos, cfg.monster("wolf").body)
    )


def test_monster_monster_split_50_50() -> None:
    box = BoxDef(10, 10)
    a = Body(1, Vec2(100, 100), box, pushable=True)
    b = Body(2, Vec2(106, 100), box, pushable=True)  # overlap 4 px in x
    relax_bodies([a, b], ROOM, passes=3)
    assert a.pos.x == pytest.approx(98)
    assert b.pos.x == pytest.approx(108)
    assert a.pos.y == b.pos.y == 100


def test_relaxation_respects_walls() -> None:
    hero_box = CFG.hero.body
    wolf_box = CFG.monster("wolf").body
    # wolf pinned between the hero and the left wall: it must escape vertically
    hero = Body(0, Vec2(16 + wolf_box.w + 3, 200), hero_box, pushable=False)
    wolf = Body(1, Vec2(16 + wolf_box.w / 2, 200), wolf_box, pushable=True)
    relax_bodies([hero, wolf], ROOM, passes=3)
    assert not aabb_overlap(hero.box, wolf.box)
    assert ROOM.floor.contains_box(wolf.box, 1e-9)


def test_fast_projectile_cannot_tunnel() -> None:
    thin_target = AABB(200, 90, 201, 110)
    wall = AABB(300, 0, 301, 200)
    hit = sweep_circle(Vec2(0, 100), Vec2(10_000, 100), 2, [wall], [(7, thin_target)])
    assert hit is not None and hit.target_id == 7
    hit = sweep_circle(Vec2(250, 100), Vec2(10_000, 100), 2, [wall], [])
    assert hit is not None and hit.target_id is None


def test_very_fast_bullet_hits_target_in_world() -> None:
    cfg = frozen_monsters_config(replace(CFG, gun=replace(CFG.gun, bullet_speed=50_000.0)))
    world, state = empty_state(cfg, hero_pos=Vec2(160, 280))
    wolf = add_monster(state, cfg, "wolf", Vec2(160, 150))
    wolf.attack_cooldown = 1e9
    events = run(world, state, InputState(aim=Vec2(160, 145), fire=True), 1)
    assert any(isinstance(e, MonsterHurt) and e.monster_id == wolf.id for e in events)


def test_bullet_destroyed_by_wall() -> None:
    world, state = empty_state(hero_pos=Vec2(160, 280))
    events = run(world, state, InputState(aim=Vec2(160, 400), fire=True), 1)
    events += run(world, state, InputState(aim=Vec2(160, 400)), 10)
    assert any(isinstance(e, ProjectileHitWall) for e in events)
    assert state.projectiles == []
