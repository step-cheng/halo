import pytest

from dungeon.geometry import Vec2
from dungeon.input import InputState
from dungeon.sim.combat import hero_invincible
from dungeon.sim.events import HeroHurt, RollStarted, ShotFired
from dungeon.sim.state import Projectile, Team
from helpers import DEFAULT_CONFIG, DT, add_monster, count, empty_state, run

CFG = DEFAULT_CONFIG
ROLL_RIGHT = InputState(move=Vec2(1, 0), aim=Vec2(300, 200), roll_pressed=True)
HOLD_RIGHT = InputState(move=Vec2(1, 0), aim=Vec2(300, 200))


def steps(seconds: float) -> int:
    return round(seconds / DT)


def test_roll_duration_and_distance() -> None:
    world, state = empty_state(hero_pos=Vec2(60, 200))
    start_x = state.hero.pos.x
    run(world, state, ROLL_RIGHT, 1)
    run(world, state, HOLD_RIGHT, steps(CFG.roll.duration) - 1)
    assert state.hero.roll.active
    rolled = state.hero.pos.x - start_x
    expected = CFG.roll.duration * CFG.hero.speed * CFG.roll.speed_mult
    assert rolled == pytest.approx(expected, abs=0.5)
    run(world, state, InputState(aim=Vec2(300, 200)), 1)
    assert not state.hero.roll.active


def test_roll_toward_aim_without_movement() -> None:
    world, state = empty_state(hero_pos=Vec2(160, 200))
    events = run(world, state, InputState(aim=Vec2(160, 100), roll_pressed=True), 1)
    roll = next(e for e in events if isinstance(e, RollStarted))
    assert roll.direction.y == pytest.approx(-1)


def test_iframe_window() -> None:
    world, state = empty_state(hero_pos=Vec2(60, 200))
    run(world, state, ROLL_RIGHT, 1)
    invincible_steps = 1
    while hero_invincible(state.hero, CFG):
        world.step(state, HOLD_RIGHT)
        invincible_steps += 1
    # invincible during the steps that start with less than 0.25 s elapsed
    assert invincible_steps - 1 == steps(CFG.roll.iframes)
    assert state.hero.roll.active  # roll outlasts the i-frames


def test_roll_cooldown_counts_from_end() -> None:
    world, state = empty_state(hero_pos=Vec2(40, 200))
    events = run(world, state, ROLL_RIGHT, steps(CFG.roll.duration) + steps(CFG.roll.cooldown))
    assert count(events, RollStarted) == 1
    events = run(world, state, ROLL_RIGHT, 1)
    assert count(events, RollStarted) == 1


def test_no_firing_while_rolling() -> None:
    world, state = empty_state(hero_pos=Vec2(60, 200))
    run(world, state, ROLL_RIGHT, 1)
    events = run(world, state, InputState(move=Vec2(1, 0), aim=Vec2(300, 200), fire=True), 5)
    assert count(events, ShotFired) == 0


def test_arrow_passes_through_during_iframes() -> None:
    world, state = empty_state(hero_pos=Vec2(160, 200))
    troll = add_monster(state, CFG, "troll", Vec2(160, 40))
    troll.attack_cooldown = 1e9
    hero = state.hero
    # an arrow about to cross the hero's hurtbox, moving straight down
    arrow = Projectile(
        id=state.new_id(),
        kind="arrow",
        team=Team.MONSTER,
        pos=Vec2(160, 185),
        vel=Vec2(0, 220),
        radius=2,
        damage=1,
        lifetime=3.0,
        origin=Vec2(160, 185),
        source_id=troll.id,
        source_kind="troll",
        age=0.5,
    )
    state.projectiles.append(arrow)
    hero.roll.timer = CFG.roll.duration
    hero.roll.elapsed = 0.0
    hero.roll.direction = Vec2(0, 0)  # roll in place, to stay in the arrow's path
    events = run(world, state, InputState(aim=Vec2(300, 200)), 6)
    assert count(events, HeroHurt) == 0
    assert hero.hp == CFG.hero.hp
    assert arrow in state.projectiles
    assert arrow.pos.y > hero.pos.y  # it went through and is still flying
