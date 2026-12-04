from dungeon.geometry import Vec2
from dungeon.input import InputState
from dungeon.sim.ai.troll import DRAW, bow_position, has_line_of_sight
from dungeon.sim.events import ArrowFired, AttackTelegraphStarted, HeroHurt
from dungeon.sim.room import build_room
from dungeon.sim.state import GameState, Monster
from dungeon.sim.world import World
from helpers import DEFAULT_CONFIG, DT, add_monster, count, empty_state, run

CFG = DEFAULT_CONFIG
A = CFG.monster("troll").attack
ROOM = build_room(CFG)


def steps(seconds: float) -> int:
    return round(seconds / DT)


def test_pillar_blocks_line_of_sight() -> None:
    pillar = ROOM.pillars[0]
    cy = pillar.center.y + 12  # bow is 12 px above the feet; line up bow and hurtbox centre
    world, state = empty_state(hero_pos=Vec2(pillar.x1 + 40, cy + 6))
    troll = add_monster(state, CFG, "troll", Vec2(pillar.x0 - 40, cy))
    troll.attack_cooldown = 0.0
    assert not has_line_of_sight(state, troll, CFG)
    events = run(world, state, InputState(aim=Vec2(0, 0)), 1)
    assert count(events, AttackTelegraphStarted) == 0
    assert troll.attack_phase is not DRAW


def _drawing_troll(hero_pos: Vec2, troll_pos: Vec2) -> tuple[World, GameState, Monster]:
    world, state = empty_state(hero_pos=hero_pos)
    troll = add_monster(state, CFG, "troll", troll_pos)
    troll.attack_cooldown = 0.0
    events = world.step(state, InputState(aim=Vec2(0, 0)))
    assert count(events, AttackTelegraphStarted) == 1
    assert troll.attack_phase is DRAW
    return world, state, troll


def test_aim_locks_for_final_part_of_draw() -> None:
    world, state, troll = _drawing_troll(Vec2(160, 260), Vec2(160, 100))
    aims = [troll.facing]
    for i in range(steps(A.draw_time) - 1):
        state.hero.pos = Vec2(100 + 4 * i, 260)
        world.step(state, InputState(aim=Vec2(0, 0)))
        aims.append(troll.facing)
    locked = steps(A.aim_lock)
    assert all(a == aims[-locked] for a in aims[-locked:])
    assert aims[-locked - 1] != aims[-locked - 2]


def test_arrow_hits_stationary_hero_from_160px() -> None:
    hero_pos = Vec2(160, 270)
    troll_pos = Vec2(160, hero_pos.y - 160)
    world, state, troll = _drawing_troll(hero_pos, troll_pos)
    assert bow_position(troll, A).distance_to(hero_pos) >= 140
    events = run(world, state, InputState(aim=Vec2(0, 0)), steps(A.draw_time + 1.0))
    assert count(events, ArrowFired) >= 1
    assert count(events, HeroHurt) == 1


def test_arrow_misses_hero_moving_perpendicular() -> None:
    hero_pos = Vec2(40, 270)  # a lane with no pillar between troll and hero
    troll_pos = Vec2(40, hero_pos.y - 160)
    world, state, _troll = _drawing_troll(hero_pos, troll_pos)
    idle = InputState(aim=Vec2(0, 0))
    run(world, state, idle, steps(A.draw_time - A.aim_lock) - 1)
    # from the moment the aim locks, run sideways at full speed
    run_right = InputState(move=Vec2(1, 0), aim=Vec2(0, 0))
    events = run(world, state, run_right, steps(A.aim_lock + 1.2))
    assert count(events, ArrowFired) == 1
    assert count(events, HeroHurt) == 0


def test_initial_cooldowns_differ() -> None:
    state = World(CFG).reset(123)
    cooldowns = [m.attack_cooldown for m in state.monsters if m.kind == "troll"]
    assert len(cooldowns) == 3
    assert len(set(cooldowns)) == 3
    lo, hi = A.initial_cooldown
    assert all(lo <= c <= hi for c in cooldowns)
